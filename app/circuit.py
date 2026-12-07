"""Circuit data model: nodes, wires, evaluation, presets and (de)serialisation."""
import itertools
import json
from . import gates
from . import expression as ex

GATE_W, GATE_H = 96, 64
IN_W, IN_H = 64, 36
OUT_W, OUT_H = 46, 46
FORMAT_VERSION = 1


def wire_points(p1, p2, n=24):
    """Smooth S-shaped polyline between an output and an input port."""
    x1, y1 = p1
    x2, y2 = p2
    dx = max(40.0, abs(x2 - x1) * 0.5)
    c1 = (x1 + dx, y1)
    c2 = (x2 - dx, y2)
    pts = []
    for i in range(n + 1):
        t = i / n
        a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
        pts.append((a * x1 + b * c1[0] + c * c2[0] + d * x2,
                    a * y1 + b * c1[1] + c * c2[1] + d * y2))
    return pts


class Node:
    def __init__(self, nid, kind, x, y, label="", value=0):
        self.id = nid
        self.kind = kind          # "INPUT", "OUTPUT" or a gate name
        self.x = x
        self.y = y
        self.label = label
        self.value = value        # only meaningful for INPUT

    # --- geometry
    @property
    def arity(self):
        if self.kind == "INPUT":
            return 0
        if self.kind == "OUTPUT":
            return 1
        return gates.GATES[self.kind]["arity"]

    def size(self):
        if self.kind == "INPUT":
            return IN_W, IN_H
        if self.kind == "OUTPUT":
            return OUT_W, OUT_H
        return GATE_W, GATE_H

    def bbox(self):
        w, h = self.size()
        return self.x, self.y, self.x + w, self.y + h

    def input_positions(self):
        if self.kind == "INPUT":
            return []
        if self.kind == "OUTPUT":
            return [(self.x, self.y + OUT_H / 2)]
        return gates.gate_geometry(self.kind, self.x, self.y, GATE_W, GATE_H)["inputs"]

    def output_position(self):
        if self.kind == "INPUT":
            return (self.x + IN_W, self.y + IN_H / 2)
        if self.kind == "OUTPUT":
            return None
        return (self.x + GATE_W, self.y + GATE_H / 2)


class Wire:
    def __init__(self, src, dst, port):
        self.src = src
        self.dst = dst
        self.port = port


class Circuit:
    def __init__(self):
        self.nodes = {}
        self.wires = []
        self._next = 1
        self.cycle = False

    # --- editing
    def _auto_label(self, kind):
        used = {n.label for n in self.nodes.values() if n.kind == kind}
        if kind == "INPUT":
            for ch in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
                if ch not in used:
                    return ch
            i = 1
            while "X%d" % i in used:
                i += 1
            return "X%d" % i
        if kind == "OUTPUT":
            i = 1
            while "Y%d" % i in used:
                i += 1
            return "Y%d" % i
        return ""

    def add_node(self, kind, x, y, label=None, value=0):
        nid = self._next
        self._next += 1
        if label is None:
            label = self._auto_label(kind)
        self.nodes[nid] = Node(nid, kind, x, y, label, value)
        return nid

    def remove_node(self, nid):
        self.nodes.pop(nid, None)
        self.wires = [w for w in self.wires if w.src != nid and w.dst != nid]

    def wire_to(self, dst, port):
        for w in self.wires:
            if w.dst == dst and w.port == port:
                return w
        return None

    def add_wire(self, src, dst, port):
        """Returns (ok, message)."""
        if src == dst:
            return False, "A component cannot connect to itself"
        s, d = self.nodes.get(src), self.nodes.get(dst)
        if s is None or d is None:
            return False, "Invalid connection"
        if s.kind == "OUTPUT":
            return False, "An output LED has no output pin"
        if d.kind == "INPUT":
            return False, "An input switch has no input pin"
        if port >= d.arity:
            return False, "That gate has no such input"
        old = self.wire_to(dst, port)
        if old:
            self.wires.remove(old)
        self.wires.append(Wire(src, dst, port))
        return True, "Connected"

    def remove_wire(self, wire):
        if wire in self.wires:
            self.wires.remove(wire)

    def clear(self):
        self.nodes.clear()
        self.wires.clear()
        self._next = 1

    def reset_inputs(self):
        for n in self.nodes.values():
            if n.kind == "INPUT":
                n.value = 0

    # --- evaluation
    def sources(self, nid):
        node = self.nodes[nid]
        out = [None] * node.arity
        for w in self.wires:
            if w.dst == nid and w.port < len(out):
                out[w.port] = w.src
        return out

    def evaluate(self):
        vals = {}
        self.cycle = False
        visiting = set()

        def get(nid):
            if nid in vals:
                return vals[nid]
            if nid in visiting:
                self.cycle = True
                return 0
            n = self.nodes[nid]
            if n.kind == "INPUT":
                v = 1 if n.value else 0
            else:
                visiting.add(nid)
                ins = [get(s) if s is not None else 0 for s in self.sources(nid)]
                visiting.discard(nid)
                v = ins[0] if n.kind == "OUTPUT" else gates.evaluate(n.kind, *ins)
            vals[nid] = v
            return v

        for nid in list(self.nodes):
            get(nid)
        return vals

    @staticmethod
    def _key(n):
        return n.id

    def inputs(self):
        """Switchable inputs (constant 0 / 1 sources are excluded)."""
        return sorted([n for n in self.nodes.values()
                       if n.kind == "INPUT" and n.label not in ("0", "1")], key=self._key)

    def outputs(self):
        return sorted([n for n in self.nodes.values() if n.kind == "OUTPUT"], key=self._key)

    def table(self, max_inputs=6):
        """Truth table of the whole circuit: (headers, rows)."""
        ins, outs = self.inputs(), self.outputs()
        if not ins or not outs:
            raise ValueError("Add at least one input switch and one output LED.")
        if len(ins) > max_inputs:
            raise ValueError("Too many inputs for a truth table (max %d)." % max_inputs)
        saved = [n.value for n in ins]
        rows = []
        try:
            for combo in itertools.product((0, 1), repeat=len(ins)):
                for n, v in zip(ins, combo):
                    n.value = v
                vals = self.evaluate()
                rows.append(list(combo) + [vals[o.id] for o in outs])
        finally:
            for n, v in zip(ins, saved):
                n.value = v
        return [n.label for n in ins] + [o.label for o in outs], rows

    def bounds(self):
        if not self.nodes:
            return 0, 0, 0, 0
        bs = [n.bbox() for n in self.nodes.values()]
        return (min(b[0] for b in bs), min(b[1] for b in bs),
                max(b[2] for b in bs), max(b[3] for b in bs) + 14)

    def free_spot(self, base=(60, 60)):
        """A staggered position that is not already occupied."""
        x, y = base
        taken = {(n.x, n.y) for n in self.nodes.values()}
        while (x, y) in taken:
            x += 24
            y += 24
        return x, y

    # --- (de)serialisation
    def to_dict(self):
        return {
            "version": FORMAT_VERSION,
            "nodes": [dict(id=n.id, kind=n.kind, x=n.x, y=n.y, label=n.label, value=n.value)
                      for n in self.nodes.values()],
            "wires": [dict(src=w.src, dst=w.dst, port=w.port) for w in self.wires],
        }

    @classmethod
    def from_dict(cls, data):
        c = cls()
        for nd in data.get("nodes", []):
            kind = nd["kind"]
            if kind not in ("INPUT", "OUTPUT") and kind not in gates.GATES:
                raise ValueError("Unknown component: %s" % kind)
            node = Node(int(nd["id"]), kind, float(nd["x"]), float(nd["y"]),
                        str(nd.get("label", "")), 1 if nd.get("value") else 0)
            c.nodes[node.id] = node
        c._next = max(c.nodes, default=0) + 1
        for wd in data.get("wires", []):
            s, d, p = int(wd["src"]), int(wd["dst"]), int(wd["port"])
            if s in c.nodes and d in c.nodes:
                c.add_wire(s, d, p)
        return c

    def copy(self):
        return Circuit.from_dict(self.to_dict())


# ------------------------------------------------------------------ presets
def _single(kind):
    c = Circuit()
    ar = gates.GATES[kind]["arity"]
    g = c.add_node(kind, 260, 90)
    a = c.add_node("INPUT", 60, 70 if ar == 2 else 90, "A")
    c.add_wire(a, g, 0)
    if ar == 2:
        b = c.add_node("INPUT", 60, 150, "B")
        c.add_wire(b, g, 1)
    y = c.add_node("OUTPUT", 450, 99, "Y1")
    c.add_wire(g, y, 0)
    return c


def preset_half_adder():
    c = Circuit()
    a = c.add_node("INPUT", 40, 50, "A")
    b = c.add_node("INPUT", 40, 170, "B")
    x = c.add_node("XOR", 250, 30)
    n = c.add_node("AND", 250, 160)
    s = c.add_node("OUTPUT", 450, 40, "SUM")
    co = c.add_node("OUTPUT", 450, 170, "CARRY")
    for src, dst, p in ((a, x, 0), (b, x, 1), (a, n, 0), (b, n, 1), (x, s, 0), (n, co, 0)):
        c.add_wire(src, dst, p)
    return c


def preset_full_adder():
    c = Circuit()
    a = c.add_node("INPUT", 30, 40, "A")
    b = c.add_node("INPUT", 30, 130, "B")
    ci = c.add_node("INPUT", 30, 260, "CIN")
    x1 = c.add_node("XOR", 200, 60)
    x2 = c.add_node("XOR", 380, 100)
    a1 = c.add_node("AND", 200, 170)
    a2 = c.add_node("AND", 380, 230)
    o = c.add_node("OR", 540, 190)
    s = c.add_node("OUTPUT", 560, 100, "SUM")
    co = c.add_node("OUTPUT", 680, 200, "COUT")
    for src, dst, p in ((a, x1, 0), (b, x1, 1), (x1, x2, 0), (ci, x2, 1), (a, a1, 0), (b, a1, 1),
                        (x1, a2, 0), (ci, a2, 1), (a1, o, 0), (a2, o, 1), (x2, s, 0), (o, co, 0)):
        c.add_wire(src, dst, p)
    return c


def preset_mux():
    c = Circuit()
    d0 = c.add_node("INPUT", 30, 40, "D0")
    d1 = c.add_node("INPUT", 30, 150, "D1")
    s = c.add_node("INPUT", 30, 260, "S")
    inv = c.add_node("NOT", 170, 250)
    a0 = c.add_node("AND", 330, 50)
    a1 = c.add_node("AND", 330, 170)
    o = c.add_node("OR", 490, 110)
    y = c.add_node("OUTPUT", 650, 120, "Y1")
    for src, dst, p in ((s, inv, 0), (d0, a0, 0), (inv, a0, 1), (d1, a1, 0), (s, a1, 1),
                        (a0, o, 0), (a1, o, 1), (o, y, 0)):
        c.add_wire(src, dst, p)
    return c


def preset_xor_nand():
    c = Circuit()
    a = c.add_node("INPUT", 30, 50, "A")
    b = c.add_node("INPUT", 30, 190, "B")
    n1 = c.add_node("NAND", 190, 110)
    n2 = c.add_node("NAND", 360, 30)
    n3 = c.add_node("NAND", 360, 200)
    n4 = c.add_node("NAND", 530, 110)
    y = c.add_node("OUTPUT", 700, 120, "Y1")
    for src, dst, p in ((a, n1, 0), (b, n1, 1), (a, n2, 0), (n1, n2, 1), (b, n3, 0), (n1, n3, 1),
                        (n2, n4, 0), (n3, n4, 1), (n4, y, 0)):
        c.add_wire(src, dst, p)
    return c


def preset_majority():
    c = Circuit()
    a = c.add_node("INPUT", 30, 30, "A")
    b = c.add_node("INPUT", 30, 140, "B")
    d = c.add_node("INPUT", 30, 250, "C")
    g1 = c.add_node("AND", 200, 30)
    g2 = c.add_node("AND", 200, 140)
    g3 = c.add_node("AND", 200, 250)
    o1 = c.add_node("OR", 380, 80)
    o2 = c.add_node("OR", 540, 150)
    y = c.add_node("OUTPUT", 700, 160, "Y1")
    for src, dst, p in ((a, g1, 0), (b, g1, 1), (b, g2, 0), (d, g2, 1), (a, g3, 0), (d, g3, 1),
                        (g1, o1, 0), (g2, o1, 1), (o1, o2, 0), (g3, o2, 1), (o2, y, 0)):
        c.add_wire(src, dst, p)
    return c


PRESETS = {
    "half_adder": ("Half Adder", preset_half_adder),
    "full_adder": ("Full Adder", preset_full_adder),
    "mux": ("2-to-1 Multiplexer", preset_mux),
    "xor_nand": ("XOR built from NAND gates", preset_xor_nand),
    "majority": ("Majority Voter (3 inputs)", preset_majority),
}


def single_gate_circuit(kind):
    return _single(kind)


def build_preset(key):
    return PRESETS[key][1]()


# ---------------------------------------------------- expression -> circuit
def from_ast(ast):
    """Lay out an expression tree as a circuit (inputs left, output right)."""
    c = Circuit()
    vars_ = ex.variables(ast)
    var_nodes = {}
    for i, v in enumerate(vars_):
        var_nodes[v] = c.add_node("INPUT", 30, 40 + i * 80, v)
    const_nodes = {}

    def level(n):
        if n[0] in ("VAR", "CONST"):
            return 0
        return 1 + max(level(ch) for ch in n[1:])

    col_used = {}

    def build(n):
        """Return (node_id, y_center)."""
        if n[0] == "VAR":
            nid = var_nodes[n[1]]
            return nid, c.nodes[nid].y + IN_H / 2
        if n[0] == "CONST":
            if n[1] not in const_nodes:
                y = 40 + (len(vars_) + len(const_nodes)) * 80
                const_nodes[n[1]] = c.add_node("INPUT", 30, y, str(n[1]), n[1])
            nid = const_nodes[n[1]]
            return nid, c.nodes[nid].y + IN_H / 2
        kids = [build(ch) for ch in n[1:]]
        lv = level(n)
        yc = sum(k[1] for k in kids) / len(kids)
        lst = col_used.setdefault(lv, [])
        y = yc - GATE_H / 2
        for other in sorted(lst):
            if abs(other - y) < GATE_H + 24:
                y = other + GATE_H + 24
        lst.append(y)
        nid = c.add_node(n[0], 40 + lv * 170, y)
        for port, k in enumerate(kids):
            c.add_wire(k[0], nid, port)
        return nid, y + GATE_H / 2

    root, yc = build(ast)
    top = level(ast)
    out = c.add_node("OUTPUT", 40 + (top + 1) * 170 - 40, yc - OUT_H / 2, "Y1")
    c.add_wire(root, out, 0)
    return c