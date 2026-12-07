import math
import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

from .. import export, gates, storage
from ..circuit import Circuit, PRESETS, build_preset, wire_points
from ..theme import C, font, mono, lerp_color
from ..widgets import Card, NeonButton, ScrollFrame, TruthTableView
from .base import Page

SPAN = 4000          # half-size of the scrollable (pannable) canvas area
SNAP = 10


def show_table_dialog(app, title, headers, rows, n_inputs):
    """Modal-style window showing a truth table with export / print buttons."""
    win = tk.Toplevel(app)
    win.title(title)
    win.configure(bg=C["bg"])
    win.geometry("520x560")
    win.transient(app)
    tk.Label(win, text=title, font=font(16, "bold"), fg=C["text"], bg=C["bg"]).pack(anchor="w", padx=20, pady=(16, 6))
    sf = ScrollFrame(win)
    sf.pack(fill="both", expand=True, padx=10)
    holder = Card(sf.inner)
    holder.pack(anchor="w", padx=10, pady=6)
    tv = TruthTableView(holder)
    tv.pack(padx=14, pady=14)
    tv.set_data(headers, rows, n_inputs, True, cell_w=7)

    def do_csv():
        path = filedialog.asksaveasfilename(parent=win, defaultextension=".csv", initialfile="circuit_truth_table.csv",
                                            filetypes=[("CSV file", "*.csv")])
        if path:
            try:
                export.export_csv(path, headers, rows)
                app.store.bump("exports")
                app.toast("Truth table exported", "ok")
            except OSError as e:
                app.toast("Could not save: %s" % e, "error")

    bar = tk.Frame(win, bg=C["bg"])
    bar.pack(fill="x", padx=20, pady=12)
    NeonButton(bar, "Export CSV", do_csv, "primary", 120, 36).pack(side="left", padx=(0, 8))
    NeonButton(bar, "Print", lambda: export.print_table(title, headers, rows, n_inputs), "cyan", 90, 36).pack(side="left")
    NeonButton(bar, "Close", win.destroy, "ghost", 90, 36).pack(side="right")


class SimulatorPage(Page):
    title = "Circuit Simulator"
    subtitle = "Drag from an output pin to an input pin to wire gates. Click switches to change inputs."

    def __init__(self, app):
        super().__init__(app)
        self.circuit = Circuit()
        self.selected = set()
        self.sel_wire = None
        self.undo_stack = []
        self.drag = None
        self.temp = None
        self.hover = None
        self.phase = 0
        self._anim = False
        self.project_path = None
        self.project_name = "Untitled"
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self._build_toolbar()
        self._build_canvas()
        self.redraw()

    # ================================================================ UI
    def _build_toolbar(self):
        sf = ScrollFrame(self, bg=C["bg"])
        sf.grid(row=0, column=0, sticky="ns", padx=(22, 4), pady=(0, 16))
        sf.canvas.configure(width=190)
        t = sf.inner

        def section(text):
            tk.Label(t, text=text, font=font(9, "bold"), fg=C["muted"], bg=C["bg"]).pack(anchor="w", pady=(10, 4), padx=4)

        def row(buttons):
            f = tk.Frame(t, bg=C["bg"])
            f.pack(anchor="w", padx=2)
            for text, cmd, style in buttons:
                NeonButton(f, text, cmd, style, 88, 32, 9).pack(side="left", padx=2, pady=2)

        section("COMPONENTS")
        row([("Input", lambda: self.add_component("INPUT"), "cyan"), ("Output", lambda: self.add_component("OUTPUT"), "success")])
        order = ["AND", "OR", "NOT", "NAND", "NOR", "XOR", "XNOR"]
        for i in range(0, len(order), 2):
            row([(g, lambda k=g: self.add_component(k), "ghost") for g in order[i:i + 2]])
        section("EXAMPLES")
        self.menu = tk.Menu(self, tearoff=0, bg=C["panel"], fg=C["text"], activebackground=C["blue"],
                            activeforeground="#ffffff", bd=0, font=font(10))
        for key, (name, _) in PRESETS.items():
            self.menu.add_command(label=name, command=lambda k=key: self.load_preset(k))
        self.ex_btn = NeonButton(t, "Load example  ▾", self._popup_examples, "primary", 180, 34, 10)
        self.ex_btn.pack(anchor="w", padx=4, pady=2)
        section("PROJECT")
        row([("New", self.new_project, "ghost"), ("Open...", self.open_dialog, "ghost")])
        row([("Save", self.save, "primary"), ("Save as...", lambda: self.save(True), "ghost")])
        section("TOOLS")
        row([("Delete", self.delete_selected, "danger"), ("Undo", self.undo, "ghost")])
        row([("Reset inputs", self.reset_inputs, "ghost"), ("Clear all", self.clear_all, "ghost")])
        NeonButton(t, "Truth table of circuit", self.circuit_table, "cyan", 180, 34, 10).pack(anchor="w", padx=4, pady=2)
        NeonButton(t, "Export as image", self.export_image, "ghost", 180, 34, 10).pack(anchor="w", padx=4, pady=2)
        NeonButton(t, "Center view", self.center_view, "ghost", 180, 34, 10).pack(anchor="w", padx=4, pady=2)

    def _build_canvas(self):
        mid = tk.Frame(self, bg=C["bg"])
        mid.grid(row=0, column=1, sticky="nsew", padx=(8, 26), pady=(0, 16))
        mid.rowconfigure(0, weight=1)
        mid.columnconfigure(0, weight=1)
        card = Card(mid, bg=C["bg2"])
        card.grid(row=0, column=0, sticky="nsew")
        self.cv = tk.Canvas(card, bg=C["bg2"], highlightthickness=0, bd=0, cursor="crosshair",
                            scrollregion=(-SPAN, -SPAN, SPAN, SPAN), takefocus=1)
        self.cv.pack(fill="both", expand=True)
        self.cv.xview_moveto(0.5)
        self.cv.yview_moveto(0.5)
        bar = tk.Frame(mid, bg=C["panel"], highlightbackground=C["border"], highlightthickness=1)
        bar.grid(row=1, column=0, sticky="ew", pady=(8, 0))
        self.status = tk.Label(bar, text="Ready", font=font(10), fg=C["muted"], bg=C["panel"], anchor="w", padx=12, pady=6)
        self.status.pack(side="left")
        self.info = tk.Label(bar, text="", font=mono(10), fg=C["cyan"], bg=C["panel"], padx=12)
        self.info.pack(side="right")
        cv = self.cv
        cv.bind("<Configure>", lambda e: self.redraw())
        cv.bind("<ButtonPress-1>", self.on_press)
        cv.bind("<B1-Motion>", self.on_motion)
        cv.bind("<ButtonRelease-1>", self.on_release)
        cv.bind("<Motion>", self.on_hover)
        cv.bind("<Double-Button-1>", self.on_double)
        cv.bind("<Button-3>", self.on_context)
        if sys.platform == "darwin":
            cv.bind("<Button-2>", self.on_context)
            cv.bind("<Control-Button-1>", self.on_context)
        for seq in ("<Delete>", "<BackSpace>"):
            cv.bind(seq, lambda e: self.delete_selected())
        cv.bind("<Control-z>", lambda e: self.undo())
        cv.bind("<Control-s>", lambda e: self.save())
        cv.bind("<Control-o>", lambda e: self.open_dialog())
        self.ctx = tk.Menu(self, tearoff=0, bg=C["panel"], fg=C["text"], activebackground=C["blue"],
                           activeforeground="#ffffff", bd=0, font=font(10))

    # ============================================================ helpers
    def set_status(self, text):
        self.status.configure(text=text)

    def _pt(self, e):
        return self.cv.canvasx(e.x), self.cv.canvasy(e.y)

    def push_undo(self):
        self.undo_stack.append(self.circuit.to_dict())
        del self.undo_stack[:-60]

    def undo(self):
        if not self.undo_stack:
            self.set_status("Nothing to undo")
            return
        self.circuit = Circuit.from_dict(self.undo_stack.pop())
        self.selected, self.sel_wire = set(), None
        self.redraw()
        self.set_status("Undone")

    def _port_at(self, x, y, kind):
        for n in reversed(list(self.circuit.nodes.values())):
            if kind == "out":
                p = n.output_position()
                if p and math.hypot(p[0] - x, p[1] - y) <= 10:
                    return n.id, 0, p
            else:
                for i, p in enumerate(n.input_positions()):
                    if math.hypot(p[0] - x, p[1] - y) <= 10:
                        return n.id, i, p
        return None

    def _node_at(self, x, y):
        for n in reversed(list(self.circuit.nodes.values())):
            x1, y1, x2, y2 = n.bbox()
            if x1 <= x <= x2 and y1 <= y <= y2:
                return n
        return None

    @staticmethod
    def _seg_dist(px, py, a, b):
        ax, ay = a
        bx, by = b
        dx, dy = bx - ax, by - ay
        l2 = dx * dx + dy * dy
        t = 0 if l2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / l2))
        return math.hypot(px - (ax + t * dx), py - (ay + t * dy))

    def _wire_at(self, x, y):
        for w in reversed(self.circuit.wires):
            s, d = self.circuit.nodes[w.src], self.circuit.nodes[w.dst]
            pts = wire_points(s.output_position(), d.input_positions()[w.port])
            for a, b in zip(pts, pts[1:]):
                if self._seg_dist(x, y, a, b) <= 7:
                    return w
        return None

    # ====================================================== mouse / keys
    def on_press(self, e):
        self.cv.focus_set()
        x, y = self._pt(e)
        self.drag = None
        p = self._port_at(x, y, "out")
        if p:
            self.selected, self.sel_wire = set(), None
            self.drag = dict(mode="wire", src=p[0], start=p[2])
            self.temp = [p[2], (x, y)]
            return self.redraw()
        p = self._port_at(x, y, "in")
        if p:
            w = self.circuit.wire_to(p[0], p[1])
            if w:
                self.push_undo()
                self.circuit.remove_wire(w)
                start = self.circuit.nodes[w.src].output_position()
                self.drag = dict(mode="wire", src=w.src, start=start)
                self.temp = [start, (x, y)]
                self.selected, self.sel_wire = set(), None
                return self.redraw()
        n = self._node_at(x, y)
        if n:
            self.selected, self.sel_wire = {n.id}, None
            self.drag = dict(mode="node", id=n.id, ox=x - n.x, oy=y - n.y, sx=x, sy=y, moved=False)
            return self.redraw()
        w = self._wire_at(x, y)
        if w:
            self.sel_wire, self.selected = w, set()
            return self.redraw()
        self.selected, self.sel_wire = set(), None
        self.drag = dict(mode="pan")
        self.cv.scan_mark(e.x, e.y)
        self.redraw()

    def on_motion(self, e):
        if not self.drag:
            return
        x, y = self._pt(e)
        mode = self.drag["mode"]
        if mode == "wire":
            self.temp = [self.drag["start"], (x, y)]
            tgt = self._port_at(x, y, "in")
            self.hover = tgt[2] if tgt else None
        elif mode == "node":
            d = self.drag
            if not d["moved"] and math.hypot(x - d["sx"], y - d["sy"]) > 3:
                d["moved"] = True
                self.push_undo()
            if d["moved"]:
                n = self.circuit.nodes[d["id"]]
                n.x = round((x - d["ox"]) / SNAP) * SNAP
                n.y = round((y - d["oy"]) / SNAP) * SNAP
        elif mode == "pan":
            self.cv.scan_dragto(e.x, e.y, gain=1)
        self.redraw()

    def on_release(self, e):
        d, self.drag = self.drag, None
        self.temp, self.hover = None, None
        if not d:
            return
        x, y = self._pt(e)
        if d["mode"] == "wire":
            tgt = self._port_at(x, y, "in")
            if tgt:
                self.push_undo()
                ok, msg = self.circuit.add_wire(d["src"], tgt[0], tgt[1])
                if not ok:
                    self.undo_stack.pop()
                self.set_status(msg)
            else:
                self.set_status("Wire released - dropped on empty space")
        elif d["mode"] == "node" and not d["moved"]:
            n = self.circuit.nodes.get(d["id"])
            if n and n.kind == "INPUT" and n.label not in ("0", "1"):
                n.value ^= 1
                self.set_status("%s = %d" % (n.label, n.value))
        self.redraw()

    def on_hover(self, e):
        if self.drag:
            return
        x, y = self._pt(e)
        over = self._port_at(x, y, "out") or self._port_at(x, y, "in")
        new = over[2] if over else None
        if new != self.hover:
            self.hover = new
            self.redraw()

    def on_double(self, e):
        x, y = self._pt(e)
        n = self._node_at(x, y)
        if n and n.kind in ("INPUT", "OUTPUT") and n.label not in ("0", "1"):
            name = simpledialog.askstring("Rename", "Label for this %s:" % n.kind.lower(), initialvalue=n.label,
                                          parent=self.app)
            if name and name.strip():
                self.push_undo()
                n.label = name.strip()[:8]
                self.redraw()

    def on_context(self, e):
        x, y = self._pt(e)
        self.ctx.delete(0, "end")
        n = self._node_at(x, y)
        w = None if n else self._wire_at(x, y)
        if n:
            self.selected, self.sel_wire = {n.id}, None
            if n.kind == "INPUT" and n.label not in ("0", "1"):
                self.ctx.add_command(label="Toggle value", command=lambda: self._toggle(n.id))
            if n.kind in ("INPUT", "OUTPUT"):
                self.ctx.add_command(label="Rename...", command=lambda: self.on_double(e))
            self.ctx.add_command(label="Duplicate", command=lambda: self.duplicate(n.id))
            self.ctx.add_command(label="Delete", command=self.delete_selected)
        elif w:
            self.sel_wire, self.selected = w, set()
            self.ctx.add_command(label="Delete wire", command=self.delete_selected)
        else:
            self.ctx.add_command(label="Center view", command=self.center_view)
        self.redraw()
        self.ctx.tk_popup(e.x_root, e.y_root)

    def _toggle(self, nid):
        n = self.circuit.nodes.get(nid)
        if n:
            n.value ^= 1
            self.redraw()

    # ====================================================== editing
    def add_component(self, kind):
        self.push_undo()
        bx = self.cv.canvasx(0) + 80
        by = self.cv.canvasy(0) + 70
        x, y = self.circuit.free_spot((round(bx / SNAP) * SNAP, round(by / SNAP) * SNAP))
        nid = self.circuit.add_node(kind, x, y)
        self.selected, self.sel_wire = {nid}, None
        self.redraw()
        self.set_status("Added %s - drag it where you want" % kind)

    def duplicate(self, nid):
        n = self.circuit.nodes.get(nid)
        if not n:
            return
        self.push_undo()
        new = self.circuit.add_node(n.kind, n.x + 30, n.y + 30, None if n.kind in ("INPUT", "OUTPUT") else "")
        self.selected = {new}
        self.redraw()

    def delete_selected(self):
        if not self.selected and not self.sel_wire:
            self.set_status("Select a component or wire first")
            return
        self.push_undo()
        for nid in list(self.selected):
            self.circuit.remove_node(nid)
        if self.sel_wire:
            self.circuit.remove_wire(self.sel_wire)
        self.selected, self.sel_wire = set(), None
        self.redraw()
        self.set_status("Deleted")

    def reset_inputs(self):
        self.circuit.reset_inputs()
        self.redraw()
        self.set_status("All inputs reset to 0")

    def clear_all(self):
        if not self.circuit.nodes:
            return
        if messagebox.askyesno("Clear workspace", "Remove every component and wire?"):
            self.push_undo()
            self.circuit.clear()
            self.selected, self.sel_wire = set(), None
            self.redraw()
            self.set_status("Workspace cleared")

    def center_view(self):
        if self.circuit.nodes:
            x1, y1, _, _ = self.circuit.bounds()
            bx, by = x1 - 50, y1 - 50
        else:
            bx, by = 0, 0
        self.cv.xview_moveto((bx + SPAN) / (2 * SPAN))
        self.cv.yview_moveto((by + SPAN) / (2 * SPAN))
        self.redraw()

    def _popup_examples(self):
        b = self.ex_btn
        self.menu.tk_popup(b.winfo_rootx(), b.winfo_rooty() + b.winfo_height())

    def load_preset(self, key):
        self.push_undo()
        self.load_circuit(build_preset(key), PRESETS[key][0], push=False)

    def load_circuit(self, circuit, name="Untitled", path=None, push=True):
        if push:
            self.push_undo()
        self.circuit = circuit
        self.project_path = path
        self.project_name = name
        self.selected, self.sel_wire = set(), None
        self.center_view()
        self.set_status("Loaded: %s - click the input switches to test it" % name)

    # ====================================================== projects
    def new_project(self):
        if self.circuit.nodes and not messagebox.askyesno("New project", "Discard the current circuit?"):
            return
        self.push_undo()
        self.circuit = Circuit()
        self.project_path, self.project_name = None, "Untitled"
        self.selected, self.sel_wire = set(), None
        self.redraw()
        self.set_status("New empty project")

    def save(self, as_new=False):
        if not self.circuit.nodes:
            self.app.toast("Nothing to save yet", "warn")
            return
        path = self.project_path
        if as_new or not path:
            storage.ensure_dirs()
            path = filedialog.asksaveasfilename(
                title="Save project", initialdir=str(storage.PROJECTS_DIR), defaultextension=".lgp",
                initialfile=self.project_name if self.project_name != "Untitled" else "my_circuit",
                filetypes=[("LOGIC GATES PRO project", "*.lgp"), ("JSON", "*.json")])
            if not path:
                return
        try:
            first_time = path != self.project_path
            storage.save_project(path, self.circuit)
        except OSError as e:
            self.app.toast("Could not save: %s" % e, "error")
            return
        self.project_path = path
        self.project_name = os.path.splitext(os.path.basename(path))[0]
        if first_time:
            self.store.bump("circuits_saved")
        self.store.add_recent(path)
        self.app.toast("Saved: %s" % os.path.basename(path), "ok")
        self.set_status("Saved to " + path)

    def open_dialog(self):
        storage.ensure_dirs()
        path = filedialog.askopenfilename(title="Open project", initialdir=str(storage.PROJECTS_DIR),
                                          filetypes=[("LOGIC GATES PRO project", "*.lgp *.json"), ("All files", "*.*")])
        if path:
            self.open_path(path)

    def open_path(self, path):
        try:
            circuit, name = storage.load_project(path)
        except (OSError, ValueError, KeyError, TypeError) as e:
            self.app.toast("Could not open: %s" % e, "error")
            return
        self.load_circuit(circuit, name, path)
        self.store.add_recent(path)
        self.app.toast("Opened %s" % name, "ok")

    def circuit_table(self):
        try:
            headers, rows = self.circuit.table()
        except ValueError as e:
            self.app.toast(str(e), "warn")
            return
        if self.circuit.cycle:
            self.app.toast("The circuit contains a feedback loop - results may be unreliable", "warn")
        show_table_dialog(self.app, "Circuit truth table", headers, rows, len(self.circuit.inputs()))

    def export_image(self):
        if not self.circuit.nodes:
            self.app.toast("Add some components first", "warn")
            return
        types = [("PNG image", "*.png"), ("SVG vector image", "*.svg")] if export.png_available() \
            else [("SVG vector image", "*.svg")]
        path = filedialog.asksaveasfilename(title="Export circuit as image", defaultextension=types[0][1][1:],
                                            initialfile="circuit", filetypes=types)
        if not path:
            return
        try:
            if path.lower().endswith(".svg"):
                export.export_svg(self.circuit, path)
            else:
                if not export.png_available():
                    path = os.path.splitext(path)[0] + ".svg"
                    export.export_svg(self.circuit, path)
                    self.app.toast("Pillow not installed - saved as SVG instead", "warn")
                    return
                export.export_png(self.circuit, path)
            self.store.bump("exports")
            self.app.toast("Image exported: %s" % os.path.basename(path), "ok")
        except Exception as e:  # noqa: BLE001 - show any export problem to the user
            self.app.toast("Export failed: %s" % e, "error")

    # ====================================================== drawing
    def _draw_grid(self, x0, y0, W, H):
        step = 40
        gx = int(x0 // step) * step
        col = lerp_color(C["bg2"], C["border"], 0.55)
        while gx < x0 + W + step:
            gy = int(y0 // step) * step
            while gy < y0 + H + step:
                self.cv.create_rectangle(gx, gy, gx + 2, gy + 2, fill=col, outline="")
                gy += step
            gx += step

    def redraw(self):
        cv = self.cv
        cv.delete("all")
        W, H = max(cv.winfo_width(), 200), max(cv.winfo_height(), 200)
        x0, y0 = cv.canvasx(0), cv.canvasy(0)
        self._draw_grid(x0, y0, W, H)
        vals = self.circuit.evaluate()
        targets = []
        if self.drag and self.drag["mode"] == "wire":
            for n in self.circuit.nodes.values():
                if n.id != self.drag["src"]:
                    targets.extend(n.input_positions())
        prims = export.circuit_primitives(self.circuit, vals, self.selected, self.sel_wire, self.temp,
                                          self.hover, targets)
        export.paint_primitives(cv, prims)
        if not self.circuit.nodes:
            cv.create_text(x0 + W / 2, y0 + H / 2 - 14, text="Your workspace is empty", fill=C["text"], font=font(18, "bold"))
            cv.create_text(x0 + W / 2, y0 + H / 2 + 20, fill=C["muted"], font=font(11), justify="center",
                           text="Add components from the left panel, or load an example.\n"
                                "Drag from an output pin to an input pin to draw a wire.")
        ng = sum(1 for n in self.circuit.nodes.values() if n.kind not in ("INPUT", "OUTPUT"))
        self.info.configure(text="gates %d · wires %d" % (ng, len(self.circuit.wires)))
        if self.circuit.cycle:
            self.set_status("Warning: feedback loop detected (loops are evaluated as 0)")

    # ====================================================== animation
    def _tick(self):
        if not self.winfo_ismapped():
            self._anim = False
            return
        self.phase = (self.phase + 1) % 16
        try:
            self.cv.itemconfigure("wire_on", dashoffset=16 - self.phase)
            self.after(60, self._tick)
        except tk.TclError:
            self._anim = False

    def on_show(self):
        self.redraw()
        if not self._anim:
            self._anim = True
            self.after(60, self._tick)