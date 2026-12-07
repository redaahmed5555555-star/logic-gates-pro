import tkinter as tk

from ..theme import C, font, mono
from ..widgets import Card, ScrollFrame
from .base import Page

VERSION = "1.0.0"


class AboutPage(Page):
    title = "About"
    subtitle = "LOGIC GATES PRO - Digital Logic Simulator"

    def __init__(self, app):
        super().__init__(app)
        sf = ScrollFrame(self)
        sf.pack(fill="both", expand=True)
        body = tk.Frame(sf.inner, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=26, pady=(0, 20))
        card = Card(body)
        card.pack(fill="x")
        tk.Frame(card, bg=C["purple"], height=4).pack(fill="x")
        tk.Label(card, text="LOGIC GATES PRO", font=font(26, "bold"), fg=C["cyan"], bg=C["panel"]).pack(anchor="w", padx=24, pady=(18, 0))
        tk.Label(card, text="Digital Logic Simulator  ·  version " + VERSION, font=font(11), fg=C["muted"],
                 bg=C["panel"]).pack(anchor="w", padx=24)
        tk.Label(card, justify="left", anchor="w", wraplength=760, font=font(11), fg="#c9d2f5", bg=C["panel"],
                 text="An interactive educational desktop application for learning, simulating and testing digital "
                      "logic gates. It combines a gate explorer, a drag-and-wire circuit simulator, truth-table tools, "
                      "a full learning center, a scored quiz mode and a Boolean expression lab.").pack(
            anchor="w", padx=24, pady=(12, 18))
        self._block(body, "Features", [
            "Gate Explorer: AND, OR, NOT, NAND, NOR, XOR, XNOR with instant output",
            "Circuit Simulator: place, wire, move and delete components; live animated signals; undo",
            "Truth tables: colour-coded, export to CSV, print, copy to clipboard",
            "Learning Center: 14 lessons with interactive diagrams and example circuits",
            "Challenge Mode: random questions, Easy / Medium / Hard, score, accuracy, saved high scores",
            "Expression Lab: parser, truth table, algebraic and Quine-McCluskey minimization, build as circuit",
            "Projects: save / open (.lgp), export circuits as PNG or SVG"])
        self._block(body, "Simulator shortcuts", [
            "Drag from an output pin to an input pin to create a wire; drag a wire end away to remove it",
            "Click an input switch to toggle it   ·   Double-click an input / output to rename it",
            "Drag empty space to pan   ·   Right-click for the context menu",
            "Delete / Backspace: delete selection   ·   Ctrl+Z: undo   ·   Ctrl+S: save   ·   Ctrl+O: open"])
        self._block(body, "Technical", [
            "Python 3 + Tkinter (standard library) with custom-drawn widgets",
            "Optional: Pillow for PNG export (SVG export works without it)",
            "Your statistics and projects are stored in the folder  ~/.logic_gates_pro"])

    def _block(self, parent, title, items):
        card = Card(parent)
        card.pack(fill="x", pady=(12, 0))
        tk.Label(card, text=title.upper(), font=font(9, "bold"), fg=C["muted"], bg=C["panel"]).pack(anchor="w", padx=24, pady=(14, 4))
        for it in items:
            row = tk.Frame(card, bg=C["panel"])
            row.pack(fill="x", padx=24, pady=2)
            tk.Label(row, text="◆", font=font(8), fg=C["purple"], bg=C["panel"]).pack(side="left", anchor="n", padx=(0, 8), pady=4)
            tk.Label(row, text=it, font=font(10), fg=C["text"], bg=C["panel"], anchor="w", justify="left",
                     wraplength=720).pack(side="left", fill="x")
        tk.Frame(card, height=12, bg=C["panel"]).pack()