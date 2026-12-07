import tkinter as tk
from tkinter import filedialog

from .. import export, gates
from ..theme import C, font, mono
from ..widgets import Card, NeonButton, ScrollFrame, TruthTableView
from .base import Page


class TruthPage(Page):
    title = "Truth Tables"
    subtitle = "Every input combination of every gate - colour it, export it, print it"

    def __init__(self, app):
        super().__init__(app)
        self.kind = "AND"
        self.colorize = tk.BooleanVar(value=True)
        self.headers, self.rows, self.n_in = [], [], 2
        # chooser row
        top = tk.Frame(self, bg=C["bg"])
        top.pack(fill="x", padx=26, pady=(4, 10))
        self.buttons = {}
        for g in gates.GATE_ORDER + ["ALL"]:
            b = NeonButton(top, g if g != "ALL" else "All gates", lambda k=g: self.select(k), "ghost", 92, 36, 10,
                           bg=C["bg"])
            b.pack(side="left", padx=(0, 6))
            self.buttons[g] = b
        sf = ScrollFrame(self)
        sf.pack(fill="both", expand=True)
        body = sf.inner
        wrap = tk.Frame(body, bg=C["bg"])
        wrap.pack(fill="x", padx=26, pady=(0, 20))
        wrap.columnconfigure(0, weight=1)
        # table card
        self.card = Card(wrap)
        self.card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        self.title_lbl = tk.Label(self.card, text="", font=font(16, "bold"), fg=C["text"], bg=C["panel"])
        self.title_lbl.pack(anchor="w", padx=18, pady=(14, 0))
        self.sub_lbl = tk.Label(self.card, text="", font=mono(11), fg=C["cyan"], bg=C["panel"])
        self.sub_lbl.pack(anchor="w", padx=18, pady=(0, 10))
        self.table = TruthTableView(self.card)
        self.table.pack(anchor="w", padx=18, pady=(0, 18))
        # actions card
        side = Card(wrap, width=250)
        side.grid(row=0, column=1, sticky="n")
        tk.Label(side, text="ACTIONS", font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(anchor="w", padx=16, pady=(14, 8))
        tk.Checkbutton(side, text="Colour the results", variable=self.colorize, command=self.render,
                       font=font(10), fg=C["text"], bg=C["panel"], activebackground=C["panel"],
                       activeforeground=C["text"], selectcolor=C["panel2"], bd=0, highlightthickness=0,
                       cursor="hand2").pack(anchor="w", padx=14, pady=(0, 10))
        for text, cmd, style in (("Export to CSV", self.do_csv, "primary"), ("Print table", self.do_print, "cyan"),
                                 ("Copy to clipboard", self.do_copy, "ghost")):
            NeonButton(side, text, cmd, style, 210, 38).pack(padx=16, pady=4)
        self.info = tk.Label(side, text="", font=font(10), fg=C["muted"], bg=C["panel"], wraplength=210, justify="left")
        self.info.pack(anchor="w", padx=16, pady=(12, 16))
        self.select("AND")

    def select(self, kind):
        self.kind = kind
        for g, b in self.buttons.items():
            b.set_active(g == kind)
        if kind == "ALL":
            self.headers, self.rows = gates.all_gates_table()
            self.n_in = 2
            self.title_lbl.configure(text="All gates (2 inputs)", fg=C["text"])
            self.sub_lbl.configure(text="NOT is single-input: Y = A'  →  A=0:1, A=1:0")
            self.info.configure(text="Compare all two-input gates side by side.")
        else:
            rows = gates.truth_rows(kind)
            if gates.GATES[kind]["arity"] == 1:
                self.headers, self.rows, self.n_in = ["A", "Y"], [[r[0][0], r[1]] for r in rows], 1
            else:
                self.headers, self.rows, self.n_in = ["A", "B", "Y"], [[r[0][0], r[0][1], r[1]] for r in rows], 2
            self.title_lbl.configure(text="%s gate" % kind, fg=gates.GATES[kind]["color"])
            self.sub_lbl.configure(text=gates.GATES[kind]["expr"])
            self.info.configure(text="%d rows (2^%d input combinations).\n%s" % (len(self.rows), self.n_in,
                                                                                gates.GATES[kind]["short"]))
        self.render()

    def render(self):
        self.table.set_data(self.headers, self.rows, self.n_in, self.colorize.get(), cell_w=7)

    def _name(self):
        return "truth_table_%s" % self.kind.lower()

    def do_csv(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile=self._name() + ".csv",
                                            filetypes=[("CSV file", "*.csv")], title="Export truth table")
        if not path:
            return
        try:
            export.export_csv(path, self.headers, self.rows)
            self.store.bump("exports")
            self.app.toast("Truth table exported to CSV", "ok")
        except OSError as e:
            self.app.toast("Could not save: %s" % e, "error")

    def do_print(self):
        try:
            export.print_table("Truth table - %s" % self.kind, self.headers, self.rows, self.n_in)
            self.app.toast("Opening print preview in your browser...", "info")
        except Exception as e:
            self.app.toast("Could not print: %s" % e, "error")

    def do_copy(self):
        text = "\n".join("\t".join(str(c) for c in r) for r in [self.headers] + self.rows)
        self.clipboard_clear()
        self.clipboard_append(text)
        self.app.toast("Copied - paste into Excel or Word", "ok")