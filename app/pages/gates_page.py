import tkinter as tk

from .. import gates
from ..circuit import single_gate_circuit
from ..theme import C, font, mono, lerp_color
from ..widgets import Card, GateDiagram, NeonButton, ScrollFrame, TruthTableView
from .base import Page


class GatesPage(Page):
    title = "Gate Explorer"
    subtitle = "Click the input switches and watch the output react in real time"

    def __init__(self, app):
        super().__init__(app)
        self.kind = "AND"
        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        # ---- left: gate list
        left = tk.Frame(self, bg=C["bg"])
        left.grid(row=0, column=0, sticky="ns", padx=(26, 8), pady=(4, 20))
        tk.Label(left, text="GATES", font=font(9, "bold"), fg=C["muted"], bg=C["bg"]).pack(anchor="w", pady=(0, 6))
        self.buttons = {}
        for g in gates.GATE_ORDER:
            b = NeonButton(left, g, lambda k=g: self.select(k), "ghost", 130, 40, 11)
            b.pack(pady=3)
            self.buttons[g] = b
        # ---- centre: diagram + controls
        mid = tk.Frame(self, bg=C["bg"])
        mid.grid(row=0, column=1, sticky="nsew", padx=8, pady=(4, 20))
        mid.rowconfigure(0, weight=1)
        mid.columnconfigure(0, weight=1)
        card = Card(mid)
        card.grid(row=0, column=0, sticky="nsew")
        self.diagram = GateDiagram(card, "AND", height=300, on_change=lambda a, b: self.refresh())
        self.diagram.pack(fill="both", expand=True, padx=6, pady=6)
        ctrl = tk.Frame(mid, bg=C["bg"])
        ctrl.grid(row=1, column=0, sticky="ew", pady=(10, 0))
        self.btn_a = NeonButton(ctrl, "Toggle A", lambda: self.diagram.toggle("A"), "cyan", 110, 36)
        self.btn_a.pack(side="left", padx=(0, 8))
        self.btn_b = NeonButton(ctrl, "Toggle B", lambda: self.diagram.toggle("B"), "cyan", 110, 36)
        self.btn_b.pack(side="left", padx=(0, 8))
        NeonButton(ctrl, "Reset", self.reset, "ghost", 90, 36).pack(side="left", padx=(0, 8))
        NeonButton(ctrl, "Open in Simulator", self.to_sim, "primary", 160, 36).pack(side="right")
        # ---- right: info
        right = Card(self, width=340)
        right.grid(row=0, column=2, sticky="ns", padx=(8, 26), pady=(4, 20))
        right.grid_propagate(False)
        right.pack_propagate(False)
        pane_sf = ScrollFrame(right, bg=C["panel"])
        pane_sf.pack(fill="both", expand=True)
        pane = pane_sf.inner
        self.name_lbl = tk.Label(pane, text="", font=font(22, "bold"), bg=C["panel"])
        self.name_lbl.pack(anchor="w", padx=18, pady=(14, 0))
        self.expr_lbl = tk.Label(pane, text="", font=mono(12, "bold"), fg=C["cyan"], bg=C["panel"])
        self.expr_lbl.pack(anchor="w", padx=18, pady=(2, 8))
        self.short_lbl = tk.Label(pane, text="", font=font(11, "bold"), fg=C["text"], bg=C["panel"],
                                  wraplength=300, justify="left")
        self.short_lbl.pack(anchor="w", padx=18)
        self.desc_lbl = tk.Label(pane, text="", font=font(10), fg=C["muted"], bg=C["panel"], wraplength=300,
                                 justify="left")
        self.desc_lbl.pack(anchor="w", padx=18, pady=(6, 0))
        self.analogy_lbl = tk.Label(pane, text="", font=font(10), fg=C["muted"], bg=C["panel"], wraplength=300,
                                    justify="left")
        self.analogy_lbl.pack(anchor="w", padx=18, pady=(6, 0))
        tk.Label(pane, text="TRUTH TABLE", font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(
            anchor="w", padx=18, pady=(14, 4))
        self.table = TruthTableView(pane)
        self.table.pack(anchor="w", padx=18)
        tk.Label(pane, text="ALL GATES AT THESE INPUTS", font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(
            anchor="w", padx=18, pady=(14, 4))
        self.chips = tk.Frame(pane, bg=C["panel"])
        self.chips.pack(anchor="w", padx=14)
        self.chip_labels = {}
        for i, g in enumerate(gates.GATE_ORDER):
            lbl = tk.Label(self.chips, text="", font=mono(9, "bold"), width=9, pady=3)
            lbl.grid(row=i // 3, column=i % 3, padx=3, pady=3)
            self.chip_labels[g] = lbl
        self.select("AND")

    # -------------------------------------------------------------- logic
    def select(self, kind):
        self.kind = kind
        for g, b in self.buttons.items():
            b.set_active(g == kind)
        self.diagram.set_kind(kind)
        self.btn_b.set_disabled(gates.GATES[kind]["arity"] == 1)
        info = gates.GATES[kind]
        self.name_lbl.configure(text=kind + " gate", fg=info["color"])
        self.expr_lbl.configure(text=info["expr"])
        self.short_lbl.configure(text=info["short"])
        self.desc_lbl.configure(text=info["desc"])
        self.analogy_lbl.configure(text="Analogy: " + info["analogy"] + "\nChip: " + info["ic"])
        self.store.explore_gate(kind)
        self.refresh()

    def refresh(self):
        kind, a, b = self.kind, self.diagram.a, self.diagram.b
        rows = gates.truth_rows(kind)
        if gates.GATES[kind]["arity"] == 1:
            headers, data, n_in, hl = ["A", "Y"], [[r[0][0], r[1]] for r in rows], 1, a
        else:
            headers, data, n_in, hl = ["A", "B", "Y"], [[r[0][0], r[0][1], r[1]] for r in rows], 2, a * 2 + b
        self.table.set_data(headers, data, n_in, True, hl, cell_w=5)
        for g, lbl in self.chip_labels.items():
            v = gates.evaluate(g, a, b)
            col = gates.GATES[g]["color"]
            lbl.configure(text="%s = %d" % (g, v), fg=C["bg"] if v else C["muted"],
                          bg=col if v else C["panel2"])

    def reset(self):
        self.diagram.set_inputs(0, 0)
        self.refresh()

    def to_sim(self):
        self.app.open_circuit(single_gate_circuit(self.kind), "%s gate" % self.kind)

    def on_show(self):
        self.refresh()