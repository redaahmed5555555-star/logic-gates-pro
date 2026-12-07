import tkinter as tk

from .. import export, gates
from ..circuit import PRESETS, build_preset
from ..data.lessons import LESSONS
from ..theme import C, font, mono, lerp_color
from ..widgets import Card, GateDiagram, NeonButton, ScrollFrame, TruthTableView
from .base import Page


class LearningPage(Page):
    title = "Learning Center"
    subtitle = "From bits and gates to adders and CPUs"

    def __init__(self, app):
        super().__init__(app)
        self.index = 0
        self._wrap = []
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        # lesson list
        left = Card(self, width=250)
        left.grid(row=0, column=0, sticky="ns", padx=(26, 8), pady=(4, 20))
        left.pack_propagate(False)
        lsf = ScrollFrame(left, bg=C["panel"])
        lsf.pack(fill="both", expand=True)
        tk.Label(lsf.inner, text="LESSONS", font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(
            anchor="w", padx=14, pady=(12, 6))
        self.items = []
        for i, (title, _) in enumerate(LESSONS):
            lbl = tk.Label(lsf.inner, text=title, font=font(10), fg=C["text"], bg=C["panel"], anchor="w",
                           padx=14, pady=8, cursor="hand2", wraplength=200, justify="left")
            lbl.pack(fill="x", padx=6, pady=1)
            lbl.bind("<Button-1>", lambda e, k=i: self.show_lesson(k))
            lbl.bind("<Enter>", lambda e, k=i: self._hover(k, True))
            lbl.bind("<Leave>", lambda e, k=i: self._hover(k, False))
            self.items.append(lbl)
        # content
        right = Card(self)
        right.grid(row=0, column=1, sticky="nsew", padx=(8, 26), pady=(4, 20))
        self.sf = ScrollFrame(right, bg=C["panel"])
        self.sf.pack(fill="both", expand=True)
        self.sf.inner.bind("<Configure>", self._on_inner, add="+")
        self.show_lesson(0)

    def _hover(self, k, on):
        if k != self.index:
            self.items[k].configure(bg=C["panel2"] if on else C["panel"])

    def _on_inner(self, _e=None):
        w = max(300, self.sf.inner.winfo_width() - 90)
        for lbl in self._wrap:
            try:
                lbl.configure(wraplength=w)
            except tk.TclError:
                pass

    # ------------------------------------------------------------ rendering
    def show_lesson(self, idx):
        self.index = idx
        for i, lbl in enumerate(self.items):
            sel = i == idx
            lbl.configure(bg=C["panel3"] if sel else C["panel"], fg=C["cyan"] if sel else C["text"],
                          font=font(10, "bold" if sel else "normal"))
        for w in self.sf.inner.winfo_children():
            w.destroy()
        self._wrap = []
        body = tk.Frame(self.sf.inner, bg=C["panel"])
        body.pack(fill="both", expand=True, padx=34, pady=24)
        title, blocks = LESSONS[idx]
        for blk in blocks:
            getattr(self, "_b_" + blk[0])(body, *blk[1:])
        nav = tk.Frame(body, bg=C["panel"])
        nav.pack(fill="x", pady=(28, 6))
        if idx > 0:
            NeonButton(nav, "←  Previous", lambda: self.show_lesson(idx - 1), "ghost", 130, 36, bg=C["panel"]).pack(side="left")
        if idx < len(LESSONS) - 1:
            NeonButton(nav, "Next  →", lambda: self.show_lesson(idx + 1), "primary", 130, 36, bg=C["panel"]).pack(side="right")
        self.sf.scroll_top()
        self.after(30, self._on_inner)

    def _wrapped(self, lbl):
        self._wrap.append(lbl)
        return lbl

    def _b_h(self, parent, text):
        tk.Label(parent, text=text, font=font(24, "bold"), fg=C["cyan"], bg=C["panel"], anchor="w").pack(fill="x", pady=(0, 8))

    def _b_h2(self, parent, text):
        tk.Label(parent, text=text, font=font(14, "bold"), fg=C["text"], bg=C["panel"], anchor="w").pack(
            fill="x", pady=(18, 4))

    def _b_p(self, parent, text):
        self._wrapped(tk.Label(parent, text=text, font=font(11), fg="#c9d2f5", bg=C["panel"], anchor="w",
                               justify="left", wraplength=640)).pack(fill="x", pady=3)

    def _b_bullets(self, parent, items):
        for it in items:
            row = tk.Frame(parent, bg=C["panel"])
            row.pack(fill="x", pady=2)
            tk.Label(row, text="◆", font=font(8), fg=C["purple"], bg=C["panel"]).pack(side="left", anchor="n", padx=(4, 8), pady=4)
            self._wrapped(tk.Label(row, text=it, font=font(11), fg="#c9d2f5", bg=C["panel"], anchor="w",
                                   justify="left", wraplength=620)).pack(side="left", fill="x")

    def _b_code(self, parent, text):
        box = tk.Frame(parent, bg=C["bg2"], highlightbackground=C["border"], highlightthickness=1)
        box.pack(fill="x", pady=8)
        tk.Label(box, text=text, font=mono(11), fg=C["cyan"], bg=C["bg2"], anchor="w", justify="left",
                 padx=16, pady=12).pack(fill="x")

    def _b_note(self, parent, text):
        box = tk.Frame(parent, bg=lerp_color(C["panel"], C["purple"], 0.14))
        box.pack(fill="x", pady=10)
        tk.Frame(box, bg=C["purple"], width=4).pack(side="left", fill="y")
        self._wrapped(tk.Label(box, text="Tip  ·  " + text, font=font(10), fg=C["text"], bg=box.cget("bg"),
                               anchor="w", justify="left", padx=14, pady=10, wraplength=600)).pack(side="left", fill="x")

    def _b_gate(self, parent, kind):
        self.store.explore_gate(kind)
        card = tk.Frame(parent, bg=C["bg2"], highlightbackground=C["border"], highlightthickness=1)
        card.pack(fill="x", pady=10)
        card.columnconfigure(0, weight=1)
        info = gates.GATES[kind]
        diagram = GateDiagram(card, kind, height=210, bg=C["bg2"], show_expr=True)
        diagram.grid(row=0, column=0, sticky="nsew", padx=6, pady=6)
        side = tk.Frame(card, bg=C["bg2"])
        side.grid(row=0, column=1, padx=(0, 16), pady=10)
        tk.Label(side, text="TRUTH TABLE", font=font(9, "bold"), fg=C["muted"], bg=C["bg2"]).pack(anchor="w", pady=(0, 4))
        tv = TruthTableView(side)
        tv.pack()
        rows = gates.truth_rows(kind)
        if info["arity"] == 1:
            headers, data, n_in = ["A", "Y"], [[r[0][0], r[1]] for r in rows], 1
        else:
            headers, data, n_in = ["A", "B", "Y"], [[r[0][0], r[0][1], r[1]] for r in rows], 2

        def refresh(a=None, b=None):
            hl = diagram.a if n_in == 1 else diagram.a * 2 + diagram.b
            tv.set_data(headers, data, n_in, True, hl, cell_w=5)

        diagram.on_change = refresh
        refresh()
        tk.Label(card, text="Click the switches A and B to change the inputs", font=font(9), fg=C["muted"],
                 bg=C["bg2"]).grid(row=1, column=0, columnspan=2, pady=(0, 8))

    def _b_table(self, parent, headers, rows):
        box = Card(parent, bg=C["bg2"])
        box.pack(anchor="w", pady=10)
        tv = TruthTableView(box)
        tv.pack(padx=10, pady=10)
        tv.set_data(headers, rows, len(headers), False, cell_w=max(10, 24 // len(headers) + 4))

    def _b_example(self, parent, key, caption):
        name, _ = PRESETS[key]
        circ = build_preset(key)
        for i, n in enumerate(circ.inputs()):
            n.value = 1 if i % 2 == 0 else 0
        x1, y1, x2, y2 = circ.bounds()
        pad = 30
        scale = min(1.0, 700.0 / max(1, (x2 - x1) + 2 * pad))
        w, h = int(((x2 - x1) + 2 * pad) * scale), int(((y2 - y1) + 2 * pad) * scale)
        card = tk.Frame(parent, bg=C["bg2"], highlightbackground=C["border"], highlightthickness=1)
        card.pack(fill="x", pady=10)
        head = tk.Frame(card, bg=C["bg2"])
        head.pack(fill="x", padx=14, pady=(10, 0))
        tk.Label(head, text=name, font=font(12, "bold"), fg=C["text"], bg=C["bg2"]).pack(side="left")
        NeonButton(head, "Open in Simulator", lambda: self.app.open_circuit(build_preset(key), name), "primary",
                   160, 30, 9, bg=C["bg2"]).pack(side="right")
        cv = tk.Canvas(card, width=w, height=h, bg=C["bg2"], highlightthickness=0)
        cv.pack(anchor="w", padx=14, pady=6)
        prims = export.circuit_primitives(circ, export=True)
        export.paint_primitives(cv, prims, scale, (pad - x1) * scale, (pad - y1) * scale)
        tk.Label(card, text=caption + "  (inputs shown: A=1, B=0, ...)", font=font(9), fg=C["muted"],
                 bg=C["bg2"]).pack(anchor="w", padx=14, pady=(0, 10))

    def on_show(self):
        pass