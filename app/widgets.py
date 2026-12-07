"""Reusable custom widgets: neon buttons, cards, icons, gate diagram, truth-table view..."""
import tkinter as tk
from tkinter import ttk

from . import gates
from .theme import C, font, mono, lerp_color, round_rect_points


# ------------------------------------------------------------------ buttons
class NeonButton(tk.Canvas):
    STYLES = {
        "primary": dict(a=C["blue"], b=C["purple"], fg="#ffffff"),
        "cyan": dict(a=C["cyan"], b=C["blue"], fg="#04101c"),
        "success": dict(a=C["green"], b="#19c47a", fg="#04140d"),
        "danger": dict(a=C["red"], b="#c22a49", fg="#ffffff"),
        "ghost": dict(a=C["panel2"], b=C["panel3"], fg=C["text"]),
    }

    def __init__(self, master, text, command=None, style="primary", width=140, height=36, size=10, bg=None):
        self._bg = bg or master.cget("bg")
        super().__init__(master, width=width, height=height, bg=self._bg, highlightthickness=0, bd=0,
                         cursor="hand2")
        self.text, self.command, self.style = text, command, style
        self.w, self.h, self.size = width, height, size
        self._t, self._target, self._job = 0.0, 0.0, None
        self._pressed = self._active = self._disabled = False
        self.bind("<Enter>", lambda e: self._go(1.0))
        self.bind("<Leave>", lambda e: self._leave())
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        self._draw()

    # --- public api
    def set_text(self, text):
        self.text = text
        self._draw()

    def set_active(self, flag):
        self._active = bool(flag)
        self._draw()

    def set_disabled(self, flag):
        self._disabled = bool(flag)
        self.configure(cursor="arrow" if flag else "hand2")
        self._draw()

    # --- internals
    def _leave(self):
        self._pressed = False
        self._go(0.0)

    def _go(self, target):
        self._target = target
        if self._job is None:
            self._step()

    def _step(self):
        self._job = None
        d = self._target - self._t
        if abs(d) < 0.05:
            self._t = self._target
        else:
            self._t += d * 0.45
            try:
                self._job = self.after(16, self._step)
            except tk.TclError:
                return
        self._draw()

    def _press(self, _e):
        if not self._disabled:
            self._pressed = True
            self._draw()

    def _release(self, e):
        was = self._pressed
        self._pressed = False
        self._draw()
        if was and not self._disabled and 0 <= e.x <= self.w and 0 <= e.y <= self.h and self.command:
            self.command()

    def _draw(self):
        self.delete("all")
        st = self.STYLES[self.style]
        t = self._t
        w, h = self.w, self.h
        if self._disabled:
            fill, outline, fg = C["panel"], C["border"], C["muted"]
        elif self.style == "ghost":
            fill = lerp_color(st["a"], st["b"], t)
            outline = C["cyan"] if self._active else lerp_color(C["border"], C["cyan"], t)
            fg = C["cyan"] if self._active else st["fg"]
            if self._active:
                fill = C["panel3"]
        else:
            fill = lerp_color(st["a"], st["b"], t)
            outline = lerp_color(st["a"], "#ffffff", 0.25 + 0.2 * t)
            fg = st["fg"]
        if t > 0 and not self._disabled and self.style != "ghost":
            self.create_polygon(round_rect_points(0, 0, w, h, 12), smooth=True,
                                fill=lerp_color(self._bg, st["a"], 0.25 * t), outline="")
        off = 1 if self._pressed else 0
        self.create_polygon(round_rect_points(3, 3 + off, w - 3, h - 3 + off, 9), smooth=True,
                            fill=fill, outline=outline, width=1)
        self.create_text(w / 2, h / 2 + off, text=self.text, fill=fg, font=font(self.size, "bold"))


class Card(tk.Frame):
    def __init__(self, master, bg=None, **kw):
        super().__init__(master, bg=bg or C["panel"], highlightbackground=C["border"],
                         highlightthickness=1, **kw)


def label(parent, text, size=10, color=None, bold=False, bg=None, **kw):
    return tk.Label(parent, text=text, font=font(size, "bold" if bold else "normal"),
                    fg=color or C["text"], bg=bg or parent.cget("bg"), **kw)


def page_header(parent, title, subtitle=""):
    f = tk.Frame(parent, bg=C["bg"])
    tk.Label(f, text=title, font=font(22, "bold"), fg=C["text"], bg=C["bg"]).pack(anchor="w")
    if subtitle:
        tk.Label(f, text=subtitle, font=font(10), fg=C["muted"], bg=C["bg"]).pack(anchor="w", pady=(2, 0))
    return f


# --------------------------------------------------------------- scrolling
class ScrollFrame(tk.Frame):
    def __init__(self, master, bg=None):
        bg = bg or C["bg"]
        super().__init__(master, bg=bg)
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0, yscrollincrement=24)
        self.vsb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.vsb.set)
        self.vsb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg)
        self._win = self.canvas.create_window((0, 0), window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self._win, width=e.width))
        self.is_scrollframe = True

    def scroll_top(self):
        self.canvas.yview_moveto(0)


def install_mousewheel(root):
    """One global handler: scroll whichever ScrollFrame is under the pointer."""
    def find(widget):
        while widget is not None:
            if getattr(widget, "is_scrollframe", False):
                return widget
            widget = getattr(widget, "master", None)
        return None

    def on_wheel(event):
        try:
            w = root.winfo_containing(event.x_root, event.y_root)
        except (KeyError, tk.TclError):
            return
        sf = find(w)
        if sf is None:
            return
        if getattr(event, "num", 0) == 4:
            step = -3
        elif getattr(event, "num", 0) == 5:
            step = 3
        else:
            d = event.delta
            step = int(-d / 120) * 3 if abs(d) >= 120 else (-3 if d > 0 else 3)
        lo, hi = sf.canvas.yview()
        if lo <= 0.0 and hi >= 1.0:
            return
        sf.canvas.yview_scroll(step, "units")

    root.bind_all("<MouseWheel>", on_wheel, add="+")
    root.bind_all("<Button-4>", on_wheel, add="+")
    root.bind_all("<Button-5>", on_wheel, add="+")


def reflow(container, items, min_w, pad=10):
    """Grid layout that changes its column count with the container width."""
    state = {"cols": 0}

    def layout(_e=None):
        w = container.winfo_width()
        cols = max(1, min(len(items), w // min_w)) if w > 1 else max(1, len(items))
        if cols == state["cols"]:
            return
        state["cols"] = cols
        for it in items:
            it.grid_forget()
        for i, it in enumerate(items):
            it.grid(row=i // cols, column=i % cols, sticky="nsew", padx=pad // 2, pady=pad // 2)
        for c in range(len(items) + 1):
            if c < cols:
                container.grid_columnconfigure(c, weight=1, uniform="flow")
            else:
                container.grid_columnconfigure(c, weight=0, uniform="")

    container.bind("<Configure>", layout, add="+")
    layout()


# -------------------------------------------------------------------- icons
def draw_icon(cv, name, cx, cy, s, color, w=2):
    if name == "dashboard":
        g, q = s * 0.12, s * 0.85
        for ox in (-1, 1):
            for oy in (-1, 1):
                x1 = cx + (g if ox > 0 else -g - q)
                y1 = cy + (g if oy > 0 else -g - q)
                cv.create_rectangle(x1, y1, x1 + q, y1 + q, outline=color, width=w)
    elif name == "gates":
        geom = gates.gate_geometry("AND", cx - s * 0.9, cy - s * 0.75, s * 1.8, s * 1.5)
        gates.draw_gate(cv, geom, color, "", w)
        for (ix, iy) in geom["inputs"]:
            cv.create_line(ix - s * 0.35, iy, ix, iy, fill=color, width=w)
        ox, oy = geom["output"]
        cv.create_line(ox, oy, ox + s * 0.35, oy, fill=color, width=w)
    elif name == "simulator":
        cv.create_oval(cx - s, cy - s * 0.8, cx - s * 0.5, cy - s * 0.3, outline=color, width=w)
        cv.create_oval(cx - s, cy + s * 0.3, cx - s * 0.5, cy + s * 0.8, outline=color, width=w)
        cv.create_line(cx - s * 0.5, cy - s * 0.55, cx - s * 0.1, cy - s * 0.55, cx - s * 0.1, cy - s * 0.1,
                       cx + s * 0.1, cy - s * 0.1, fill=color, width=w)
        cv.create_line(cx - s * 0.5, cy + s * 0.55, cx - s * 0.1, cy + s * 0.55, cx - s * 0.1, cy + s * 0.1,
                       cx + s * 0.1, cy + s * 0.1, fill=color, width=w)
        cv.create_rectangle(cx + s * 0.1, cy - s * 0.4, cx + s * 0.6, cy + s * 0.4, outline=color, width=w)
        cv.create_line(cx + s * 0.6, cy, cx + s, cy, fill=color, width=w)
    elif name == "truth":
        cv.create_rectangle(cx - s, cy - s, cx + s, cy + s, outline=color, width=w)
        for k in (-s / 3, s / 3):
            cv.create_line(cx - s, cy + k, cx + s, cy + k, fill=color, width=1)
            cv.create_line(cx + k, cy - s, cx + k, cy + s, fill=color, width=1)
    elif name == "learn":
        cv.create_polygon(cx - s, cy - s * 0.7, cx, cy - s * 0.4, cx, cy + s * 0.8, cx - s, cy + s * 0.5,
                          outline=color, fill="", width=w)
        cv.create_polygon(cx + s, cy - s * 0.7, cx, cy - s * 0.4, cx, cy + s * 0.8, cx + s, cy + s * 0.5,
                          outline=color, fill="", width=w)
    elif name == "challenge":
        cv.create_polygon(cx - s * 0.7, cy - s * 0.8, cx + s * 0.7, cy - s * 0.8, cx + s * 0.5, cy + s * 0.1,
                          cx - s * 0.5, cy + s * 0.1, outline=color, fill="", width=w)
        cv.create_line(cx, cy + s * 0.1, cx, cy + s * 0.6, fill=color, width=w)
        cv.create_line(cx - s * 0.5, cy + s * 0.85, cx + s * 0.5, cy + s * 0.85, fill=color, width=w)
        cv.create_arc(cx - s * 1.1, cy - s * 0.7, cx - s * 0.5, cy - s * 0.1, start=90, extent=180,
                      style="arc", outline=color, width=w)
        cv.create_arc(cx + s * 0.5, cy - s * 0.7, cx + s * 1.1, cy - s * 0.1, start=-90, extent=180,
                      style="arc", outline=color, width=w)
    elif name == "calculator":
        cv.create_text(cx, cy, text="f(x)", fill=color, font=("Consolas", int(s * 1.25), "bold"))
    elif name == "about":
        cv.create_oval(cx - s, cy - s, cx + s, cy + s, outline=color, width=w)
        cv.create_text(cx, cy, text="i", fill=color, font=("Consolas", int(s * 1.3), "bold"))
    elif name == "reset":
        cv.create_arc(cx - s, cy - s, cx + s, cy + s, start=40, extent=280, style="arc", outline=color, width=w)


class NavButton(tk.Canvas):
    def __init__(self, master, text, icon, command, bg=None):
        self._bg = bg or master.cget("bg")
        super().__init__(master, height=46, bg=self._bg, highlightthickness=0, bd=0, cursor="hand2", width=224)
        self.text, self.icon, self.command = text, icon, command
        self.active, self.collapsed, self._t = False, False, 0.0
        self.bind("<Enter>", lambda e: self._hover(1.0))
        self.bind("<Leave>", lambda e: self._hover(0.0))
        self.bind("<Button-1>", lambda e: self.command())
        self.bind("<Configure>", lambda e: self._draw())
        self._draw()

    def set_active(self, flag):
        self.active = flag
        self._draw()

    def set_collapsed(self, flag):
        self.collapsed = flag
        self._draw()

    def _hover(self, target):
        self._t = target
        self._draw()

    def _draw(self):
        self.delete("all")
        w = max(self.winfo_width(), 60)
        h = 46
        col = C["cyan"] if self.active else lerp_color(C["muted"], C["text"], self._t)
        if self.active or self._t:
            self.create_polygon(round_rect_points(6, 3, w - 6, h - 3, 10), smooth=True,
                                fill=C["panel2"] if self.active else lerp_color(self._bg, C["panel"], 0.9),
                                outline="")
        if self.active:
            self.create_rectangle(0, 10, 3, h - 10, fill=C["cyan"], outline="")
            self.create_rectangle(3, 10, 5, h - 10, fill=lerp_color(C["bg2"], C["cyan"], 0.25), outline="")
        cx = w / 2 if self.collapsed else 32
        draw_icon(self, self.icon, cx, h / 2, 9, col)
        if not self.collapsed:
            self.create_text(58, h / 2, text=self.text, anchor="w", fill=col,
                             font=font(11, "bold" if self.active else "normal"))


# ------------------------------------------------------------ gate diagram
class GateDiagram(tk.Canvas):
    """Interactive gate drawing with clickable input switches and an output LED."""

    def __init__(self, master, kind="AND", height=240, on_change=None, bg=None, show_expr=True):
        super().__init__(master, height=height, bg=bg or C["panel"], highlightthickness=0, bd=0)
        self.kind, self.a, self.b = kind, 0, 0
        self.on_change = on_change
        self.show_expr = show_expr
        self._glow = 0.0
        self.bind("<Configure>", lambda e: self.redraw())
        self.bind("<Button-1>", self._click)

    def output(self):
        return gates.evaluate(self.kind, self.a, self.b)

    def set_kind(self, kind):
        self.kind = kind
        self.redraw()

    def set_inputs(self, a, b):
        self.a, self.b = a, b
        self.redraw()

    def toggle(self, which):
        if which == "A":
            self.a ^= 1
        else:
            self.b ^= 1
        self.redraw()
        if self.on_change:
            self.on_change(self.a, self.b)

    def _click(self, e):
        for item in self.find_overlapping(e.x - 1, e.y - 1, e.x + 1, e.y + 1):
            tags = self.gettags(item)
            if "sw_A" in tags:
                return self.toggle("A")
            if "sw_B" in tags:
                return self.toggle("B")

    def redraw(self):
        W, H = self.winfo_width(), self.winfo_height()
        if W < 80 or H < 60:
            return
        self.delete("all")
        info = gates.GATES[self.kind]
        col = info["color"]
        out = self.output()
        gw = min(230, W * 0.30)
        gh = gw * 0.68
        gx, gy = (W - gw) / 2, (H - gh) / 2 - (8 if self.show_expr else 0)
        geom = gates.gate_geometry(self.kind, gx, gy, gw, gh)
        # soft glow when output is high
        if out:
            cx, cy = gx + gw * 0.45, gy + gh / 2
            for k, a in ((1.0, 0.07), (0.8, 0.10), (0.6, 0.14)):
                self.create_oval(cx - gw * k, cy - gh * k * 0.95, cx + gw * k, cy + gh * k * 0.95,
                                 fill=lerp_color(self["bg"], col, a), outline="")
        fill = lerp_color(C["panel"], col, 0.24) if out else C["bg2"]
        gates.draw_gate(self, geom, col, fill, 3)
        self.create_text(gx + gw * 0.42, gy + gh / 2, text=self.kind, fill=col, font=font(max(8, int(gw / 14)), "bold"))
        # input switches
        vals = [self.a, self.b]
        names = ["A", "B"]
        sw_w, sw_h = 62, 32
        sx = max(14, gx - 190)
        for i, (ix, iy) in enumerate(geom["inputs"]):
            v = vals[i]
            on = C["cyan"]
            self.create_line(sx + sw_w, iy, ix, iy, fill=on if v else C["wire_off"], width=3 if v else 2)
            tag = "sw_" + names[i]
            self.create_polygon(round_rect_points(sx, iy - sw_h / 2, sx + sw_w, iy + sw_h / 2, 16), smooth=True,
                                fill=lerp_color(C["panel"], on, 0.3) if v else C["panel2"],
                                outline=on if v else C["border"], width=2, tags=(tag,))
            kx = sx + sw_w - 17 if v else sx + 17
            self.create_oval(kx - 11, iy - 11, kx + 11, iy + 11, fill=on if v else C["muted"], outline="", tags=(tag,))
            self.create_text(sx + (20 if v else sw_w - 20), iy, text=str(v), fill=on if v else C["muted"],
                             font=font(11, "bold"), tags=(tag,))
            lbl = names[i] if self.kind != "NOT" else "A"
            self.create_text(sx, iy - sw_h / 2 - 9, text=lbl, anchor="w", fill=C["text"], font=font(11, "bold"))
        # output LED
        ox, oy = geom["output"]
        lx = min(W - 40, ox + 80)
        self.create_line(ox, oy, lx - 20, oy, fill=C["green"] if out else C["wire_off"], width=3 if out else 2)
        if out:
            self.create_oval(lx - 34, oy - 34, lx + 34, oy + 34, fill=lerp_color(self["bg"], C["green"], 0.12), outline="")
            self.create_oval(lx - 27, oy - 27, lx + 27, oy + 27, fill=lerp_color(self["bg"], C["green"], 0.28), outline="")
        self.create_oval(lx - 20, oy - 20, lx + 20, oy + 20, fill=C["green"] if out else C["panel2"],
                         outline="#c8ffe5" if out else C["border"], width=2)
        self.create_text(lx, oy, text=str(out), fill=C["bg"] if out else C["muted"], font=font(14, "bold"))
        self.create_text(lx, oy - 36, text="Y", fill=C["text"], font=font(11, "bold"))
        if self.show_expr:
            self.create_text(W / 2, H - 16, text=info["expr"], fill=C["muted"], font=mono(12, "bold"))


# ------------------------------------------------------------ truth table
class TruthTableView(tk.Frame):
    MAX_ROWS = 128

    def __init__(self, master, bg=None):
        super().__init__(master, bg=C["border"])
        self._outer_bg = bg

    def set_data(self, headers, rows, n_inputs, colorize=True, highlight=None, cell_w=6):
        for w in self.winfo_children():
            w.destroy()
        shown = rows[:self.MAX_ROWS]
        for c, h in enumerate(headers):
            tk.Label(self, text=h, font=mono(11, "bold"), fg=C["cyan"] if c >= n_inputs else C["text"],
                     bg=C["panel3"], width=cell_w, pady=7).grid(row=0, column=c, padx=1, pady=1, sticky="nsew")
        for r, row in enumerate(shown):
            hl = highlight is not None and r == highlight
            for c, v in enumerate(row):
                if c < n_inputs:
                    bg, fg = C["panel2"], C["text"]
                elif colorize:
                    if str(v) == "1":
                        bg, fg = lerp_color(C["panel"], C["green"], 0.28), C["green"]
                    else:
                        bg, fg = lerp_color(C["panel"], C["red"], 0.18), "#ff8aa0"
                else:
                    bg, fg = C["panel"], C["text"]
                if hl:
                    bg = lerp_color(bg, C["cyan"], 0.30)
                tk.Label(self, text=str(v), font=mono(12, "bold"), fg=fg, bg=bg, width=cell_w,
                         pady=5).grid(row=r + 1, column=c, padx=1, pady=1, sticky="nsew")
        if len(rows) > self.MAX_ROWS:
            tk.Label(self, text="Showing first %d of %d rows (exports contain all rows)" % (self.MAX_ROWS, len(rows)),
                     font=font(9), fg=C["muted"], bg=C["panel"], pady=4).grid(
                row=len(shown) + 1, column=0, columnspan=len(headers), sticky="nsew", padx=1, pady=1)


# ----------------------------------------------------------- option card
class OptionCard(tk.Frame):
    """A clickable answer card used by the Challenge page."""

    def __init__(self, master, letter, text, command):
        super().__init__(master, bg=C["panel2"], highlightbackground=C["border"], highlightthickness=2,
                         cursor="hand2")
        self.command = command
        self.state = "normal"
        self.badge = tk.Label(self, text=letter, font=font(12, "bold"), fg=C["cyan"], bg=C["panel3"], width=3, pady=8)
        self.badge.pack(side="left", fill="y")
        self.lbl = tk.Label(self, text=text, font=font(12), fg=C["text"], bg=C["panel2"], anchor="w",
                            justify="left", padx=14, pady=10, wraplength=560)
        self.lbl.pack(side="left", fill="both", expand=True)
        for w in (self, self.badge, self.lbl):
            w.bind("<Enter>", lambda e: self._hover(True))
            w.bind("<Leave>", lambda e: self._hover(False))
            w.bind("<Button-1>", lambda e: self.command())

    def _hover(self, on):
        if self.state == "normal":
            self.configure(highlightbackground=C["cyan"] if on else C["border"])

    def set_wrap(self, px):
        self.lbl.configure(wraplength=max(200, px))

    def set_state(self, state):
        self.state = state
        colors = {
            "normal": (C["panel2"], C["border"], C["text"]),
            "correct": (lerp_color(C["panel"], C["green"], 0.25), C["green"], C["text"]),
            "wrong": (lerp_color(C["panel"], C["red"], 0.25), C["red"], C["text"]),
            "dim": (C["panel"], C["border"], C["muted"]),
        }
        bg, border, fg = colors[state]
        self.configure(bg=bg, highlightbackground=border, cursor="hand2" if state == "normal" else "arrow")
        self.lbl.configure(bg=bg, fg=fg)
        self.badge.configure(bg=border if state in ("correct", "wrong") else C["panel3"],
                             fg=C["bg"] if state in ("correct", "wrong") else C["cyan"])


class Toast:
    """Small transient message in the bottom-right corner of the window."""

    def __init__(self, root):
        self.root = root
        self.lbl = None
        self.job = None

    def show(self, text, kind="info"):
        if self.lbl is not None:
            self.lbl.destroy()
        color = {"info": C["cyan"], "ok": C["green"], "error": C["red"], "warn": C["yellow"]}.get(kind, C["cyan"])
        self.lbl = tk.Label(self.root, text="  " + text + "  ", font=font(10, "bold"), fg=color, bg=C["panel3"],
                            highlightbackground=color, highlightthickness=1, pady=8, padx=6)
        self.lbl.place(relx=1.0, rely=1.0, anchor="se", x=-24, y=-24)
        if self.job:
            self.root.after_cancel(self.job)
        self.job = self.root.after(2600, self._hide)

    def _hide(self):
        if self.lbl is not None:
            self.lbl.destroy()
            self.lbl = None