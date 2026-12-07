import datetime
import math
import os
import tkinter as tk
from tkinter import messagebox

from .. import gates, storage
from ..theme import C, font, mono, lerp_color
from ..widgets import (Card, GateDiagram, NeonButton, ScrollFrame, draw_icon, reflow, TruthTableView)
from .base import Page


class DashboardPage(Page):
    title = "Dashboard"
    subtitle = "Your progress and quick access to every tool"

    TILES = [
        ("gates", "Gate Explorer", "Toggle inputs and watch each gate react instantly.", "gates", C["cyan"]),
        ("simulator", "Circuit Simulator", "Drag, wire and test your own logic circuits.", "simulator", C["purple"]),
        ("truth", "Truth Tables", "Generate, colour, export and print truth tables.", "truth", C["green"]),
        ("learning", "Learning Center", "Lessons on gates, Boolean algebra and CPUs.", "learn", C["blue"]),
        ("challenge", "Challenge Mode", "Quiz yourself, earn points, beat your record.", "challenge", C["yellow"]),
        ("calculator", "Expression Lab", "Evaluate and simplify Boolean expressions.", "calculator", C["pink"]),
    ]

    def __init__(self, app):
        super().__init__(app)
        self._t = 0
        self._anim = False
        self._paths = []
        sf = ScrollFrame(self)
        sf.pack(fill="both", expand=True)
        body = sf.inner
        # ---- hero banner
        self.hero = tk.Canvas(body, height=176, bg=C["bg"], highlightthickness=0)
        self.hero.pack(fill="x", padx=26, pady=(8, 10))
        self.hero.bind("<Configure>", self._draw_hero)
        # ---- statistics
        tk.Label(body, text="YOUR STATISTICS", font=font(9, "bold"), fg=C["muted"], bg=C["bg"]).pack(
            anchor="w", padx=30, pady=(10, 2))
        self.stat_frame = tk.Frame(body, bg=C["bg"])
        self.stat_frame.pack(fill="x", padx=22)
        self.stat_labels = {}
        cards = []
        for key, caption, color in (("questions", "Questions answered", C["cyan"]),
                                    ("accuracy", "Accuracy", C["green"]),
                                    ("best", "Best score", C["yellow"]),
                                    ("rounds", "Rounds played", C["purple"]),
                                    ("circuits", "Circuits saved", C["blue"]),
                                    ("gates", "Gates explored", C["pink"])):
            card = Card(self.stat_frame)
            tk.Frame(card, bg=color, height=3).pack(fill="x")
            v = tk.Label(card, text="0", font=font(26, "bold"), fg=color, bg=C["panel"])
            v.pack(anchor="w", padx=16, pady=(10, 0))
            tk.Label(card, text=caption, font=font(9), fg=C["muted"], bg=C["panel"]).pack(anchor="w", padx=16, pady=(0, 12))
            self.stat_labels[key] = v
            cards.append(card)
        reflow(self.stat_frame, cards, 190, 12)
        # ---- tiles
        tk.Label(body, text="QUICK ACCESS", font=font(9, "bold"), fg=C["muted"], bg=C["bg"]).pack(
            anchor="w", padx=30, pady=(16, 2))
        self.tile_frame = tk.Frame(body, bg=C["bg"])
        self.tile_frame.pack(fill="x", padx=22)
        tiles = [self._tile(*t) for t in self.TILES]
        reflow(self.tile_frame, tiles, 300, 12)
        # ---- bottom row
        tk.Label(body, text="TODAY", font=font(9, "bold"), fg=C["muted"], bg=C["bg"]).pack(
            anchor="w", padx=30, pady=(16, 2))
        self.bottom = tk.Frame(body, bg=C["bg"])
        self.bottom.pack(fill="x", padx=22, pady=(0, 8))
        gotd = self._gate_of_day()
        self.recent_card = Card(self.bottom)
        self._build_recent()
        reflow(self.bottom, [gotd, self.recent_card], 460, 12)
        foot = tk.Frame(body, bg=C["bg"])
        foot.pack(fill="x", padx=30, pady=(4, 24))
        NeonButton(foot, "Reset statistics", self._reset_stats, "ghost", 150, 32, 9).pack(side="right")

    # ---------------------------------------------------------- builders
    def _tile(self, page, title, desc, icon, color):
        card = Card(self.tile_frame, cursor="hand2")
        ic = tk.Canvas(card, width=52, height=52, bg=C["panel"], highlightthickness=0)
        ic.create_oval(2, 2, 50, 50, fill=lerp_color(C["panel"], color, 0.16), outline=lerp_color(C["panel"], color, 0.5))
        draw_icon(ic, icon, 26, 26, 11, color)
        ic.pack(side="left", padx=(14, 10), pady=14)
        txt = tk.Frame(card, bg=C["panel"])
        txt.pack(side="left", fill="both", expand=True, pady=10, padx=(0, 10))
        tk.Label(txt, text=title, font=font(12, "bold"), fg=C["text"], bg=C["panel"], anchor="w").pack(anchor="w")
        tk.Label(txt, text=desc, font=font(9), fg=C["muted"], bg=C["panel"], anchor="w", justify="left",
                 wraplength=190).pack(anchor="w", pady=(2, 0))

        def enter(_e):
            card.configure(highlightbackground=color)

        def leave(_e):
            card.configure(highlightbackground=C["border"])

        def go(_e):
            self.app.show_page(page)

        for w in (card, ic, txt) + tuple(txt.winfo_children()):
            w.bind("<Enter>", enter)
            w.bind("<Leave>", leave)
            w.bind("<Button-1>", go)
        return card

    def _gate_of_day(self):
        today = datetime.date.today()
        kind = gates.GATE_ORDER[today.toordinal() % len(gates.GATE_ORDER)]
        info = gates.GATES[kind]
        card = Card(self.bottom)
        head = tk.Frame(card, bg=C["panel"])
        head.pack(fill="x", padx=16, pady=(12, 0))
        tk.Label(head, text="GATE OF THE DAY", font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(side="left")
        tk.Label(head, text=kind, font=font(12, "bold"), fg=info["color"], bg=C["panel"]).pack(side="right")
        gd = GateDiagram(card, kind, height=190, show_expr=True)
        gd.pack(fill="x", padx=8, pady=4)
        tk.Label(card, text=info["short"] + "\n" + info["analogy"], font=font(10), fg=C["text"], bg=C["panel"],
                 wraplength=420, justify="left").pack(anchor="w", padx=16, pady=(0, 14))
        return card

    def _build_recent(self):
        for w in self.recent_card.winfo_children():
            w.destroy()
        tk.Label(self.recent_card, text="RECENT PROJECTS", font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(
            anchor="w", padx=16, pady=(12, 6))
        recent = [p for p in self.store.data["recent_projects"] if os.path.exists(p)]
        if not recent:
            tk.Label(self.recent_card, text="No saved projects yet.\nBuild a circuit in the Simulator and press Save.",
                     font=font(10), fg=C["muted"], bg=C["panel"], justify="left").pack(anchor="w", padx=16, pady=(4, 16))
            return
        for path in recent[:5]:
            row = tk.Frame(self.recent_card, bg=C["panel2"], cursor="hand2")
            row.pack(fill="x", padx=14, pady=3)
            name = os.path.splitext(os.path.basename(path))[0]
            a = tk.Label(row, text="⚡  " + name, font=font(11, "bold"), fg=C["cyan"], bg=C["panel2"], anchor="w",
                         padx=10, pady=8)
            a.pack(side="left", fill="x", expand=True)
            for w in (row, a):
                w.bind("<Button-1>", lambda e, p=path: self.app.open_project(p))
                w.bind("<Enter>", lambda e, r=row: r.configure(bg=C["panel3"]))
                w.bind("<Leave>", lambda e, r=row: r.configure(bg=C["panel2"]))
        tk.Frame(self.recent_card, height=10, bg=C["panel"]).pack()

    # ------------------------------------------------------------ hero
    def _draw_hero(self, _e=None):
        cv = self.hero
        W, H = cv.winfo_width(), cv.winfo_height()
        if W < 100:
            return
        cv.delete("all")
        a, b, c = "#0c2a66", "#2a1466", "#0d1330"
        for x in range(0, W, 4):
            t = x / W
            col = lerp_color(a, b, t * 2) if t < 0.5 else lerp_color(b, c, (t - 0.5) * 2)
            cv.create_rectangle(x, 0, x + 4, H, fill=col, outline="")
        cv.create_rectangle(0, 0, W - 1, H - 1, outline=C["border"])
        # decorative circuit
        ys = [H * 0.25, H * 0.5, H * 0.75]
        self._paths = []
        for i, y in enumerate(ys):
            x0 = W * (0.52 + 0.05 * i)
            pts = [(x0, y), (x0 + 60, y), (x0 + 60, y + (18 if i % 2 else -18)), (W - 30, y + (18 if i % 2 else -18))]
            cv.create_line([c for p in pts for c in p], fill=lerp_color("#0d1330", C["cyan"], 0.35), width=2)
            self._paths.append(pts)
        for i, (kind, col) in enumerate((("AND", C["cyan"]), ("XOR", C["purple"]), ("NOR", C["pink"]))):
            gx = W * 0.60 + i * min(130, W * 0.11)
            gy = H * 0.30 + (i % 2) * 18
            geom = gates.gate_geometry(kind, gx, gy, 84, 56)
            gates.draw_gate(cv, geom, col, lerp_color("#0d1330", col, 0.18), 3)
        cv.create_text(36, 52, text="LOGIC GATES PRO", anchor="w", fill="#ffffff", font=font(30, "bold"))
        cv.create_text(38, 92, text="Digital Logic Simulator", anchor="w", fill=C["cyan"], font=font(14, "bold"))
        cv.create_text(38, 122, text="Design  ·  Simulate  ·  Learn  ·  Master", anchor="w", fill="#b7c3f0",
                       font=font(11))
        self._pulses()

    @staticmethod
    def _point_on(path, d):
        total = 0.0
        segs = []
        for p, q in zip(path, path[1:]):
            l = math.hypot(q[0] - p[0], q[1] - p[1])
            segs.append((p, q, l))
            total += l
        d = d % total if total else 0
        for p, q, l in segs:
            if d <= l and l:
                t = d / l
                return p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t
            d -= l
        return path[-1]

    def _pulses(self):
        cv = self.hero
        cv.delete("pulse")
        for i, path in enumerate(self._paths):
            for k in range(2):
                x, y = self._point_on(path, self._t * 2.2 + i * 40 + k * 130)
                cv.create_oval(x - 8, y - 8, x + 8, y + 8, fill=lerp_color("#0d1330", C["cyan"], 0.25), outline="", tags="pulse")
                cv.create_oval(x - 3, y - 3, x + 3, y + 3, fill=C["cyan"], outline="", tags="pulse")

    def _tick(self):
        if not self.winfo_ismapped():
            self._anim = False
            return
        self._t += 1
        try:
            self._pulses()
            self.after(55, self._tick)
        except tk.TclError:
            self._anim = False

    # ------------------------------------------------------------ events
    def on_show(self):
        d = self.store.data
        self.stat_labels["questions"].configure(text=str(d["questions_answered"]))
        self.stat_labels["accuracy"].configure(text="%d%%" % self.store.accuracy)
        self.stat_labels["best"].configure(text=str(max(d["high_scores"].values())))
        self.stat_labels["rounds"].configure(text=str(d["rounds_played"]))
        self.stat_labels["circuits"].configure(text=str(d["circuits_saved"]))
        self.stat_labels["gates"].configure(text="%d/7" % len(d["gates_explored"]))
        self._build_recent()
        if not self._anim:
            self._anim = True
            self.after(55, self._tick)

    def _reset_stats(self):
        if messagebox.askyesno("Reset statistics", "Reset all statistics and high scores?"):
            self.store.reset()
            self.on_show()
            self.app.toast("Statistics reset", "warn")