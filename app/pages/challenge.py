import tkinter as tk

from .. import gates
from ..data import questions as Q
from ..theme import C, font, mono, lerp_color
from ..widgets import Card, NeonButton, OptionCard, ScrollFrame, reflow
from .base import Page

LEVEL_COLORS = {"Easy": C["green"], "Medium": C["yellow"], "Hard": C["red"], "Mixed": C["purple"]}
LEVEL_INFO = {
    "Easy": "Basic gate behaviour\n10 points per question",
    "Medium": "Truth tables and small circuits\n20 points per question",
    "Hard": "Expressions, counting and simplification\n30 points per question",
    "Mixed": "All levels in a random mix\nPoints depend on each question",
}
ROUND_LEN = 10


class ChallengePage(Page):
    title = "Challenge Mode"
    subtitle = "Ten random questions per round - build a streak for bonus points"

    def __init__(self, app):
        super().__init__(app)
        self.sf = ScrollFrame(self)
        self.sf.pack(fill="both", expand=True)
        self.root_frame = tk.Frame(self.sf.inner, bg=C["bg"])
        self.root_frame.pack(fill="both", expand=True, padx=26, pady=(0, 20))
        self.level = "Easy"
        self.questions, self.i = [], 0
        self.score = self.correct = self.streak = self.best_streak = 0
        self.answered = False
        self.cards = []
        self.show_start()

    def _clear(self):
        for w in self.root_frame.winfo_children():
            w.destroy()
        self.cards = []
        self.sf.scroll_top()

    # ------------------------------------------------------------- start
    def show_start(self):
        self._clear()
        f = self.root_frame
        tk.Label(f, text="Choose a difficulty", font=font(16, "bold"), fg=C["text"], bg=C["bg"]).pack(anchor="w", pady=(4, 10))
        grid = tk.Frame(f, bg=C["bg"])
        grid.pack(fill="x")
        cards = []
        hs = self.store.data["high_scores"]
        for lvl in Q.LEVELS:
            col = LEVEL_COLORS[lvl]
            card = Card(grid, cursor="hand2")
            tk.Frame(card, bg=col, height=4).pack(fill="x")
            tk.Label(card, text=lvl, font=font(20, "bold"), fg=col, bg=C["panel"]).pack(anchor="w", padx=18, pady=(12, 0))
            tk.Label(card, text=LEVEL_INFO[lvl], font=font(10), fg=C["muted"], bg=C["panel"], justify="left").pack(
                anchor="w", padx=18, pady=(4, 8))
            tk.Label(card, text="High score:  %d" % hs.get(lvl, 0), font=mono(11, "bold"), fg=C["yellow"], bg=C["panel"]).pack(
                anchor="w", padx=18, pady=(0, 14))
            for w in (card,) + tuple(card.winfo_children()):
                w.bind("<Button-1>", lambda e, l=lvl: self.start_round(l))
                w.bind("<Enter>", lambda e, c=card, k=col: c.configure(highlightbackground=k))
                w.bind("<Leave>", lambda e, c=card: c.configure(highlightbackground=C["border"]))
            cards.append(card)
        reflow(grid, cards, 260, 14)
        d = self.store.data
        stats = Card(f)
        stats.pack(fill="x", pady=(18, 0))
        tk.Label(stats, text="Overall: %d questions answered  ·  %d%% accuracy  ·  best streak %d  ·  %d rounds played" % (
            d["questions_answered"], self.store.accuracy, d["best_streak"], d["rounds_played"]),
            font=font(10), fg=C["muted"], bg=C["panel"], pady=12).pack(padx=16, anchor="w")

    # -------------------------------------------------------------- quiz
    def start_round(self, level):
        self.level = level
        self.questions = Q.make_round(level, ROUND_LEN)
        self.i = 0
        self.score = self.correct = self.streak = self.best_streak = 0
        self.show_question()

    def show_question(self):
        self._clear()
        self.answered = False
        q = self.questions[self.i]
        f = self.root_frame
        # top bar
        bar = tk.Frame(f, bg=C["bg"])
        bar.pack(fill="x", pady=(4, 6))
        tk.Label(bar, text="%s  ·  Question %d / %d" % (self.level, self.i + 1, len(self.questions)),
                 font=font(11, "bold"), fg=LEVEL_COLORS[self.level], bg=C["bg"]).pack(side="left")
        tk.Label(bar, text="Score %d" % self.score, font=mono(12, "bold"), fg=C["yellow"], bg=C["bg"]).pack(side="right")
        tk.Label(bar, text="Streak %d   " % self.streak, font=mono(12, "bold"), fg=C["cyan"], bg=C["bg"]).pack(side="right", padx=14)
        prog = tk.Canvas(f, height=8, bg=C["panel2"], highlightthickness=0)
        prog.pack(fill="x", pady=(0, 12))
        prog.bind("<Configure>", lambda e: (prog.delete("all"), prog.create_rectangle(
            0, 0, e.width * self.i / len(self.questions), 8, fill=C["cyan"], outline="")))
        # question card
        card = Card(f)
        card.pack(fill="x")
        tk.Label(card, text="%s  ·  %d points" % (q.level.upper(), q.points), font=font(9, "bold"),
                 fg=LEVEL_COLORS[q.level], bg=C["panel"]).pack(anchor="w", padx=20, pady=(14, 4))
        use_mono = "|" in q.text or "Y =" in q.text
        self.q_label = tk.Label(card, text=q.text, font=mono(13) if use_mono else font(14), fg=C["text"], bg=C["panel"],
                                anchor="w", justify="left", wraplength=700)
        self.q_label.pack(fill="x", padx=20, pady=(0, 10))
        if q.diagram:
            cv = tk.Canvas(card, width=190, height=100, bg=C["panel"], highlightthickness=0)
            cv.pack(anchor="w", padx=20, pady=(0, 14))
            geom = gates.gate_geometry(q.diagram, 50, 15, 90, 62)
            col = gates.GATES[q.diagram]["color"]
            gates.draw_gate(cv, geom, col, C["bg2"], 3)
            for k, (ix, iy) in enumerate(geom["inputs"]):
                cv.create_line(14, iy, ix, iy, fill=C["wire_off"], width=2)
                cv.create_text(8, iy - 10, text="AB"[k], fill=C["muted"], font=font(9, "bold"), anchor="w")
            ox, oy = geom["output"]
            cv.create_line(ox, oy, ox + 40, oy, fill=C["wire_off"], width=2)
            cv.create_text(ox + 44, oy, text="Y", fill=C["muted"], font=font(10, "bold"), anchor="w")
        else:
            tk.Frame(card, height=6, bg=C["panel"]).pack()
        # options
        opts = tk.Frame(f, bg=C["bg"])
        opts.pack(fill="x", pady=14)
        for k, text in enumerate(q.options):
            oc = OptionCard(opts, str(k + 1), text, lambda k=k: self.answer(k))
            oc.pack(fill="x", pady=4)
            self.cards.append(oc)
        self.feedback = tk.Frame(f, bg=C["bg"])
        self.feedback.pack(fill="x")
        self.after(30, self._wrap)
        self.root_frame.bind("<Configure>", lambda e: self._wrap(), add="+")

    def _wrap(self):
        try:
            w = max(300, self.root_frame.winfo_width() - 90)
            self.q_label.configure(wraplength=w)
            for c in self.cards:
                c.set_wrap(w - 60)
        except (tk.TclError, AttributeError):
            pass

    def answer(self, k):
        if self.answered:
            return
        self.answered = True
        q = self.questions[self.i]
        ok = k == q.answer
        self.store.record_answer(ok)
        gained = 0
        if ok:
            self.correct += 1
            self.streak += 1
            self.best_streak = max(self.best_streak, self.streak)
            gained = q.points + (min(self.streak - 1, 5) * 2 if self.streak >= 2 else 0)
            self.score += gained
        else:
            self.streak = 0
        for idx, c in enumerate(self.cards):
            c.set_state("correct" if idx == q.answer else ("wrong" if idx == k else "dim"))
        col = C["green"] if ok else C["red"]
        box = tk.Frame(self.feedback, bg=lerp_color(C["panel"], col, 0.10), highlightbackground=col, highlightthickness=1)
        box.pack(fill="x", pady=(4, 0))
        head = "Correct!  +%d points" % gained if ok else "Not quite."
        if ok and self.streak >= 2:
            head += "   (streak bonus included)"
        tk.Label(box, text=head, font=font(13, "bold"), fg=col, bg=box.cget("bg")).pack(anchor="w", padx=18, pady=(12, 2))
        if not ok:
            tk.Label(box, text="Correct answer:  " + q.options[q.answer].replace("\n", " "), font=font(11, "bold"),
                     fg=C["text"], bg=box.cget("bg"), anchor="w", justify="left", wraplength=700).pack(anchor="w", padx=18)
        tk.Label(box, text=q.explanation, font=mono(11), fg="#c9d2f5", bg=box.cget("bg"), anchor="w", justify="left",
                 wraplength=700).pack(anchor="w", padx=18, pady=(6, 12))
        last = self.i == len(self.questions) - 1
        NeonButton(self.feedback, "Finish  ✓" if last else "Next question  →", self.next, "primary", 190, 40, 11).pack(
            anchor="e", pady=12)
        self.sf.canvas.update_idletasks()
        self.sf.canvas.yview_moveto(1.0)

    def next(self):
        if not self.answered:
            return
        if self.i >= len(self.questions) - 1:
            return self.show_result()
        self.i += 1
        self.show_question()

    def on_key(self, event):
        if event.char in "1234" and event.char and not self.answered and self.questions and self.cards:
            k = int(event.char) - 1
            if k < len(self.cards):
                self.answer(k)
        elif event.keysym in ("Return", "space") and self.answered and self.cards:
            self.next()

    # ------------------------------------------------------------ result
    def show_result(self):
        total = len(self.questions)
        record = self.store.finish_round(self.level, self.score, self.best_streak)
        self._clear()
        pct = round(100 * self.correct / total)
        grade, col = ("Logic Master!", C["green"]) if pct >= 90 else ("Great job!", C["cyan"]) if pct >= 70 else \
            ("Good effort - keep practising", C["yellow"]) if pct >= 50 else ("Review the Learning Center and try again", C["red"])
        f = self.root_frame
        card = Card(f)
        card.pack(fill="x", pady=(10, 0))
        tk.Frame(card, bg=col, height=4).pack(fill="x")
        tk.Label(card, text=grade, font=font(24, "bold"), fg=col, bg=C["panel"]).pack(pady=(20, 4))
        if record:
            tk.Label(card, text="★  NEW HIGH SCORE  ★", font=font(13, "bold"), fg=C["yellow"], bg=C["panel"]).pack()
        stats = tk.Frame(card, bg=C["panel"])
        stats.pack(pady=16)
        for k, (label, value, c2) in enumerate((("Score", self.score, C["yellow"]),
                                                ("Correct", "%d / %d" % (self.correct, total), C["green"]),
                                                ("Accuracy", "%d%%" % pct, C["cyan"]),
                                                ("Best streak", self.best_streak, C["purple"]))):
            cell = tk.Frame(stats, bg=C["panel2"], padx=22, pady=12)
            cell.grid(row=0, column=k, padx=6)
            tk.Label(cell, text=str(value), font=font(24, "bold"), fg=c2, bg=C["panel2"]).pack()
            tk.Label(cell, text=label, font=font(9), fg=C["muted"], bg=C["panel2"]).pack()
        tk.Label(card, text="High score for %s: %d" % (self.level, self.store.data["high_scores"].get(self.level, 0)),
                 font=mono(11), fg=C["muted"], bg=C["panel"]).pack()
        btns = tk.Frame(card, bg=C["panel"])
        btns.pack(pady=20)
        NeonButton(btns, "Play again", lambda: self.start_round(self.level), "primary", 140, 40, 11, bg=C["panel"]).pack(side="left", padx=6)
        NeonButton(btns, "Change level", self.show_start, "ghost", 140, 40, 11, bg=C["panel"]).pack(side="left", padx=6)
        NeonButton(btns, "Learning Center", lambda: self.app.show_page("learning"), "cyan", 150, 40, 11, bg=C["panel"]).pack(side="left", padx=6)

    def on_show(self):
        if not self.questions or self.root_frame.winfo_children() == []:
            self.show_start()