import tkinter as tk
from tkinter import filedialog

from .. import export
from .. import expression as ex
from ..circuit import from_ast
from ..theme import C, font, mono, lerp_color
from ..widgets import Card, NeonButton, ScrollFrame, TruthTableView
from .base import Page

EXAMPLES = ["A·B + A·B'", "(A + B)'", "A ⊕ B ⊕ C", "A + A·B", "(A NAND B) XOR C",
            "A'B + AB + AB'", "(A + B)(A + C)", "NOT(A AND B) OR C"]
INSERTS = ["AND", "OR", "NOT", "NAND", "NOR", "XOR", "XNOR", "(", ")", "'", "0", "1", "A", "B", "C", "D"]


class CalculatorPage(Page):
    title = "Expression Lab"
    subtitle = "Evaluate, tabulate and simplify Boolean expressions"

    def __init__(self, app):
        super().__init__(app)
        self.result = None
        self.env = {}
        sf = ScrollFrame(self)
        sf.pack(fill="both", expand=True)
        body = tk.Frame(sf.inner, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=26, pady=(0, 20))
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, weight=1, uniform="cols")
        body.columnconfigure(0, uniform="cols")
        # input card
        card = Card(body)
        card.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        tk.Label(card, text="BOOLEAN EXPRESSION", font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(
            anchor="w", padx=18, pady=(14, 4))
        row = tk.Frame(card, bg=C["panel"])
        row.pack(fill="x", padx=18)
        self.var = tk.StringVar(value="A·B + A·B'")
        self.entry = tk.Entry(row, textvariable=self.var, font=mono(16, "bold"), bg=C["bg2"], fg=C["cyan"],
                              insertbackground=C["cyan"], relief="flat", highlightthickness=2,
                              highlightbackground=C["border"], highlightcolor=C["cyan"])
        self.entry.pack(side="left", fill="x", expand=True, ipady=9)
        self.entry.bind("<Return>", lambda e: self.analyze())
        NeonButton(row, "Analyze", self.analyze, "primary", 110, 42, 11, bg=C["panel"]).pack(side="left", padx=(10, 0))
        NeonButton(row, "Reset", self.reset, "ghost", 80, 42, 10, bg=C["panel"]).pack(side="left", padx=(8, 0))
        self.err = tk.Label(card, text="", font=font(10, "bold"), fg=C["red"], bg=C["panel"], anchor="w")
        self.err.pack(fill="x", padx=18, pady=(4, 0))
        keys = tk.Frame(card, bg=C["panel"])
        keys.pack(fill="x", padx=14, pady=(6, 0))
        for t in INSERTS:
            NeonButton(keys, t, lambda s=t: self.insert(s), "ghost", 62 if len(t) > 2 else 40, 30, 9,
                       bg=C["panel"]).pack(side="left", padx=3, pady=2)
        tk.Label(card, text="Operators: AND · &  *   OR · +  |   NOT · ! ~ '   XOR · ^ ⊕   NAND  NOR  XNOR.  "
                            "Writing AB means A AND B.", font=font(9), fg=C["muted"], bg=C["panel"]).pack(
            anchor="w", padx=18, pady=(8, 4))
        ex_row = tk.Frame(card, bg=C["panel"])
        ex_row.pack(fill="x", padx=14, pady=(0, 14))
        tk.Label(ex_row, text="Examples:", font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(side="left", padx=4)
        for e in EXAMPLES[:5]:
            b = tk.Label(ex_row, text=e, font=mono(10), fg=C["cyan"], bg=C["panel2"], padx=8, pady=3, cursor="hand2")
            b.pack(side="left", padx=3)
            b.bind("<Button-1>", lambda ev, s=e: self.use_example(s))
        # left results
        self.left = Card(body)
        self.left.grid(row=1, column=0, sticky="nsew", padx=(0, 6))
        self.right = Card(body)
        self.right.grid(row=1, column=1, sticky="nsew", padx=(6, 0))
        self.analyze()

    # ------------------------------------------------------------ input
    def insert(self, s):
        text = s if s in ("(", ")", "'", "0", "1", "A", "B", "C", "D") else " %s " % s
        self.entry.insert("insert", text)
        self.entry.focus_set()

    def use_example(self, s):
        self.var.set(s)
        self.analyze()

    def reset(self):
        self.var.set("")
        self.result = None
        self.err.configure(text="")
        self._clear()

    def _clear(self):
        for card in (self.left, self.right):
            for w in card.winfo_children():
                w.destroy()

    # --------------------------------------------------------- analysis
    def analyze(self):
        text = self.var.get().strip()
        try:
            res = ex.analyze(text)
        except ex.ExprError as e:
            self.err.configure(text="⚠  " + str(e))
            return
        except RecursionError:
            self.err.configure(text="⚠  Expression is too deeply nested")
            return
        self.err.configure(text="")
        self.result = res
        self.env = {v: 0 for v in res["vars"]}
        self._render()

    def _section(self, parent, title, text, color=None, mono_font=True):
        tk.Label(parent, text=title, font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(anchor="w", padx=18, pady=(12, 2))
        tk.Label(parent, text=text, font=mono(12, "bold") if mono_font else font(11), fg=color or C["text"],
                 bg=C["panel"], anchor="w", justify="left", wraplength=380).pack(anchor="w", padx=18)

    def _render(self):
        r = self.result
        self._clear()
        L, R = self.left, self.right
        n = len(r["vars"])
        self._section(L, "PARSED EXPRESSION", "Y = " + ex.to_string(r["ast"]), C["text"])
        self._section(L, "VARIABLES", ", ".join(r["vars"]) if r["vars"] else "(none - constant expression)", C["cyan"])
        self._section(L, "MINIMIZED (SUM OF PRODUCTS)", "Y = " + r["minimized"], C["green"])
        self._section(L, "ALGEBRAIC SIMPLIFICATION", "Y = " + r["algebra"], C["yellow"])
        mt = "Σm(%s)" % ", ".join(map(str, r["minterms"])) if r["minterms"] else "Σm() - always 0"
        mx = "ΠM(%s)" % ", ".join(map(str, r["maxterms"])) if r["maxterms"] else "ΠM() - always 1"
        self._section(L, "CANONICAL FORMS", mt + "\n" + mx, C["purple"])
        self._section(L, "GATE COUNT", "%d gate(s) in the expression as written" % r["gates"], C["muted"])
        tk.Label(L, text="SIMPLIFICATION STEPS", font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(
            anchor="w", padx=18, pady=(14, 2))
        if r["steps"]:
            for k, (law, expr) in enumerate(r["steps"], 1):
                tk.Label(L, text="%d. %s" % (k, law), font=font(10, "bold"), fg=C["text"], bg=C["panel"], anchor="w",
                         wraplength=380, justify="left").pack(anchor="w", padx=18, pady=(4, 0))
                tk.Label(L, text="   →  " + expr, font=mono(11), fg=C["cyan"], bg=C["panel"], anchor="w",
                         wraplength=380, justify="left").pack(anchor="w", padx=18)
        else:
            tk.Label(L, text="No basic algebraic law applies. The minimized form above comes from the truth table.",
                     font=font(10), fg=C["muted"], bg=C["panel"], wraplength=380, justify="left").pack(anchor="w", padx=18)
        tk.Frame(L, height=16, bg=C["panel"]).pack()
        # ---- right: live evaluator
        tk.Label(R, text="LIVE EVALUATOR", font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(anchor="w", padx=18, pady=(14, 6))
        self.live = tk.Frame(R, bg=C["panel"])
        self.live.pack(fill="x", padx=14)
        self.var_buttons = {}
        for v in r["vars"]:
            b = NeonButton(self.live, "%s = 0" % v, lambda k=v: self.toggle(k), "ghost", 84, 34, 10, bg=C["panel"])
            b.pack(side="left", padx=3, pady=2)
            self.var_buttons[v] = b
        self.out_lbl = tk.Label(R, text="", font=mono(20, "bold"), bg=C["panel"])
        self.out_lbl.pack(anchor="w", padx=18, pady=(8, 2))
        tk.Label(R, text="TRUTH TABLE", font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(anchor="w", padx=18, pady=(10, 4))
        self.tv = TruthTableView(R)
        self.tv.pack(anchor="w", padx=18)
        acts = tk.Frame(R, bg=C["panel"])
        acts.pack(fill="x", padx=14, pady=(14, 4))
        for text, cmd, style, w in (("Export CSV", self.do_csv, "primary", 100), ("Print", self.do_print, "cyan", 70),
                                    ("Copy", self.do_copy, "ghost", 70)):
            NeonButton(acts, text, cmd, style, w, 34, 10, bg=C["panel"]).pack(side="left", padx=3)
        NeonButton(R, "Build as circuit in Simulator", self.to_circuit, "success", 250, 38, 10, bg=C["panel"]).pack(
            anchor="w", padx=17, pady=(8, 16))
        self._refresh_live()

    def toggle(self, v):
        self.env[v] ^= 1
        self._refresh_live()

    def _refresh_live(self):
        r = self.result
        for v, b in self.var_buttons.items():
            b.set_text("%s = %d" % (v, self.env[v]))
            b.set_active(self.env[v] == 1)
        y = ex.eval_ast(r["ast"], self.env)
        self.out_lbl.configure(text="Y = %d" % y, fg=C["green"] if y else C["red"])
        idx = 0
        for v in r["vars"]:
            idx = idx * 2 + self.env[v]
        headers, rows = self._table()
        self.tv.set_data(headers, rows, len(r["vars"]), True, idx, cell_w=max(4, 7 - len(r["vars"]) // 2))

    def _table(self):
        r = self.result
        return r["vars"] + ["Y"], [list(c) + [y] for c, y in r["rows"]]

    # ---------------------------------------------------------- actions
    def do_csv(self):
        if not self.result:
            return
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="expression_truth_table.csv",
                                            filetypes=[("CSV file", "*.csv")])
        if path:
            try:
                h, rows = self._table()
                export.export_csv(path, h, rows)
                self.store.bump("exports")
                self.app.toast("Truth table exported", "ok")
            except OSError as e:
                self.app.toast("Could not save: %s" % e, "error")

    def do_print(self):
        if self.result:
            h, rows = self._table()
            export.print_table("Y = " + ex.to_string(self.result["ast"]), h, rows, len(self.result["vars"]))
            self.app.toast("Opening print preview in your browser...", "info")

    def do_copy(self):
        if self.result:
            h, rows = self._table()
            self.clipboard_clear()
            self.clipboard_append("\n".join("\t".join(str(c) for c in r) for r in [h] + rows))
            self.app.toast("Copied to clipboard", "ok")

    def to_circuit(self):
        if self.result:
            self.app.open_circuit(from_ast(self.result["ast"]), "Expression circuit")