"""Gate definitions, truth tables and the shared gate-shape geometry."""
import math
from .theme import C

GATE_ORDER = ["AND", "OR", "NOT", "NAND", "NOR", "XOR", "XNOR"]
BUBBLE_GATES = ("NOT", "NAND", "NOR", "XNOR")
OR_FAMILY = ("OR", "NOR", "XOR", "XNOR")

GATES = {
    "AND": dict(
        arity=2, fn=lambda a, b: a & b, color=C["cyan"], expr="Y = A · B", ic="74HC08",
        short="Output is 1 only when ALL inputs are 1.",
        analogy="Two switches in series: the lamp lights only if both are closed.",
        desc="The AND gate multiplies its inputs. If any input is 0, the output is 0."),
    "OR": dict(
        arity=2, fn=lambda a, b: a | b, color=C["green"], expr="Y = A + B", ic="74HC32",
        short="Output is 1 when AT LEAST ONE input is 1.",
        analogy="Two switches in parallel: the lamp lights if either one is closed.",
        desc="The OR gate adds its inputs (without carry). It is 0 only when all inputs are 0."),
    "NOT": dict(
        arity=1, fn=lambda a, b=0: 1 - a, color=C["yellow"], expr="Y = A'", ic="74HC04",
        short="Output is the opposite of the input (inverter).",
        analogy="A switch that turns the lamp OFF when pressed.",
        desc="The NOT gate (inverter) has a single input and flips it: 0 becomes 1 and 1 becomes 0."),
    "NAND": dict(
        arity=2, fn=lambda a, b: 1 - (a & b), color=C["blue"], expr="Y = (A · B)'", ic="74HC00",
        short="Output is 0 only when ALL inputs are 1.",
        analogy="An AND gate followed by an inverter.",
        desc="NAND is a universal gate: every other gate can be built using NAND gates only."),
    "NOR": dict(
        arity=2, fn=lambda a, b: 1 - (a | b), color=C["purple"], expr="Y = (A + B)'", ic="74HC02",
        short="Output is 1 only when ALL inputs are 0.",
        analogy="An OR gate followed by an inverter.",
        desc="NOR is also a universal gate. It outputs 1 only when no input is active."),
    "XOR": dict(
        arity=2, fn=lambda a, b: a ^ b, color=C["pink"], expr="Y = A ⊕ B = A'B + AB'", ic="74HC86",
        short="Output is 1 when the inputs are DIFFERENT.",
        analogy="Two-way stair switch: flipping either switch toggles the lamp.",
        desc="XOR (exclusive OR) is the heart of binary addition: it is the sum bit of a half adder."),
    "XNOR": dict(
        arity=2, fn=lambda a, b: 1 - (a ^ b), color=C["red"], expr="Y = (A ⊕ B)' = AB + A'B'", ic="74HC266",
        short="Output is 1 when the inputs are EQUAL.",
        analogy="An equality detector: lamp is ON when both switches agree.",
        desc="XNOR (equivalence) is used in comparators to check whether two bits are identical."),
}


def evaluate(name, a, b=0):
    g = GATES[name]
    return g["fn"](a, b) if g["arity"] == 2 else g["fn"](a)


def truth_rows(name):
    """Rows of (inputs tuple, output)."""
    if GATES[name]["arity"] == 1:
        return [((a,), evaluate(name, a)) for a in (0, 1)]
    return [((a, b), evaluate(name, a, b)) for a in (0, 1) for b in (0, 1)]


def all_gates_table():
    headers = ["A", "B"] + [g for g in GATE_ORDER if g != "NOT"]
    rows = []
    for a in (0, 1):
        for b in (0, 1):
            rows.append([a, b] + [evaluate(g, a, b) for g in GATE_ORDER if g != "NOT"])
    return headers, rows


# ---------------------------------------------------------------- geometry
def _bezier(p0, p1, p2, n=16):
    pts = []
    for i in range(n + 1):
        t = i / n
        x = (1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def gate_geometry(kind, x, y, w=96, h=64):
    """Return a dict describing the gate drawing.

    poly   : closed outline (list of (x, y))
    lines  : extra open polylines (stubs, XOR back-arc)
    bubble : (cx, cy, r) or None
    inputs : list of input port positions
    output : output port position
    """
    r = max(4.0, w * 0.055)
    has_bubble = kind in BUBBLE_GATES
    bw = w - 2 * r if has_bubble else w
    lines = []
    if kind == "NOT":
        inputs = [(x, y + h / 2)]
    else:
        inputs = [(x, y + h * 0.3), (x, y + h * 0.7)]

    if kind in ("AND", "NAND"):
        pts = [(x, y), (x + bw / 2, y)]
        for i in range(0, 19):
            ang = math.radians(-90 + i * 10)
            pts.append((x + bw / 2 + (bw / 2) * math.cos(ang), y + h / 2 + (h / 2) * math.sin(ang)))
        pts.append((x, y + h))
        poly = pts
    elif kind == "NOT":
        bw2 = bw
        poly = [(x, y), (x, y + h), (x + bw2, y + h / 2)]
    else:  # OR family
        shift = 8 if kind in ("XOR", "XNOR") else 0
        xs = x + shift
        bw2 = bw - shift
        top = _bezier((xs, y), (xs + bw2 * 0.6, y), (x + bw, y + h / 2))
        bot = _bezier((x + bw, y + h / 2), (xs + bw2 * 0.6, y + h), (xs, y + h))
        back = _bezier((xs, y + h), (xs + bw2 * 0.28, y + h / 2), (xs, y))
        poly = top + bot[1:] + back[1:]
        for f, (ix, iy) in zip((0.3, 0.7), inputs):
            off = 2 * (1 - f) * f * 0.28 * bw2
            lines.append([(ix, iy), (xs + off, iy)])
        if shift:
            lines.append(_bezier((x, y), (x + bw2 * 0.28, y + h / 2), (x, y + h)))
    bubble = (x + bw + r, y + h / 2, r) if has_bubble else None
    return dict(poly=poly, lines=lines, bubble=bubble, inputs=inputs,
                output=(x + w, y + h / 2))


def draw_gate(canvas, geom, color, fill, width=2, tags=()):
    flat = [c for p in geom["poly"] for c in p]
    canvas.create_polygon(flat, fill=fill, outline=color, width=width, joinstyle="round", tags=tags)
    for ln in geom["lines"]:
        canvas.create_line([c for p in ln for c in p], fill=color, width=width, tags=tags)
    if geom["bubble"]:
        cx, cy, r = geom["bubble"]
        canvas.create_oval(cx - r, cy - r, cx + r, cy + r, fill=fill, outline=color, width=width, tags=tags)