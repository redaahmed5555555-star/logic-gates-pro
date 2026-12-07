"""Main application window: sidebar navigation, header, page management."""
import tkinter as tk

from . import gates, storage
from .pages.about import AboutPage
from .pages.calculator import CalculatorPage
from .pages.challenge import ChallengePage
from .pages.dashboard import DashboardPage
from .pages.gates_page import GatesPage
from .pages.learning import LearningPage
from .pages.simulator import SimulatorPage
from .pages.truth_page import TruthPage
from .theme import C, apply_styles, font
from .widgets import NavButton, Toast, install_mousewheel

NAV = [
    ("dashboard", "Dashboard", "dashboard", DashboardPage),
    ("gates", "Gate Explorer", "gates", GatesPage),
    ("simulator", "Circuit Simulator", "simulator", SimulatorPage),
    ("truth", "Truth Tables", "truth", TruthPage),
    ("learning", "Learning Center", "learn", LearningPage),
    ("challenge", "Challenge Mode", "challenge", ChallengePage),
    ("calculator", "Expression Lab", "calculator", CalculatorPage),
    ("about", "About", "about", AboutPage),
]
FULL_W, SLIM_W = 232, 68


class LogicGatesApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("LOGIC GATES PRO - Digital Logic Simulator")
        self.configure(bg=C["bg"])
        w, h = 1320, 820
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(w, sw - 60), min(h, sh - 100)
        self.geometry("%dx%d+%d+%d" % (w, h, max(0, (sw - w) // 2), max(0, (sh - h) // 3)))
        self.minsize(900, 600)
        apply_styles(self)
        self.store = storage.Store()
        self.pages = {}
        self.current = None
        self.collapsed = None
        self._slide_job = None
        self._build_sidebar()
        self._build_main()
        self.toaster = Toast(self)
        install_mousewheel(self)
        self.bind("<Key>", self._dispatch_key)
        self.bind("<Configure>", self._on_resize)
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.show_page("dashboard")
        self._apply_layout(self.winfo_width())

    # ------------------------------------------------------------ layout
    def _build_sidebar(self):
        self.sidebar = tk.Frame(self, bg=C["bg2"], width=FULL_W, highlightbackground=C["border"], highlightthickness=0)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)
        self.logo = tk.Canvas(self.sidebar, height=84, bg=C["bg2"], highlightthickness=0)
        self.logo.pack(fill="x")
        self.logo.bind("<Configure>", lambda e: self._draw_logo())
        self.nav = {}
        for key, text, icon, _cls in NAV:
            b = NavButton(self.sidebar, text, icon, lambda k=key: self.show_page(k), bg=C["bg2"])
            b.pack(fill="x", padx=4, pady=1)
            self.nav[key] = b
        tk.Frame(self.sidebar, bg=C["bg2"]).pack(fill="both", expand=True)
        self.foot = tk.Label(self.sidebar, text="v1.0.0", font=font(9), fg=C["muted"], bg=C["bg2"])
        self.foot.pack(pady=10)
        tk.Frame(self, bg=C["border"], width=1).pack(side="left", fill="y")

    def _draw_logo(self):
        cv = self.logo
        cv.delete("all")
        w = cv.winfo_width()
        geom = gates.gate_geometry("AND", 18, 26, 40, 30)
        gates.draw_gate(cv, geom, C["cyan"], C["bg2"], 3)
        for ix, iy in geom["inputs"]:
            cv.create_line(8, iy, ix, iy, fill=C["purple"], width=2)
        ox, oy = geom["output"]
        cv.create_line(ox, oy, ox + 8, oy, fill=C["purple"], width=2)
        if not self.collapsed and w > 120:
            cv.create_text(78, 34, text="LOGIC GATES", anchor="w", fill="#ffffff", font=font(14, "bold"))
            cv.create_text(78, 54, text="PRO  ·  Simulator", anchor="w", fill=C["cyan"], font=font(10, "bold"))

    def _build_main(self):
        self.main = tk.Frame(self, bg=C["bg"])
        self.main.pack(side="left", fill="both", expand=True)
        head = tk.Frame(self.main, bg=C["bg"])
        head.pack(fill="x", padx=28, pady=(18, 10))
        self.h_title = tk.Label(head, text="", font=font(22, "bold"), fg=C["text"], bg=C["bg"])
        self.h_title.pack(anchor="w")
        self.h_sub = tk.Label(head, text="", font=font(10), fg=C["muted"], bg=C["bg"])
        self.h_sub.pack(anchor="w")
        self.container = tk.Frame(self.main, bg=C["bg"])
        self.container.pack(fill="both", expand=True)

    def _on_resize(self, e):
        if e.widget is self:
            self._apply_layout(e.width)

    def _apply_layout(self, width):
        collapse = width < 1120
        if collapse == self.collapsed:
            return
        self.collapsed = collapse
        self.sidebar.configure(width=SLIM_W if collapse else FULL_W)
        for b in self.nav.values():
            b.set_collapsed(collapse)
        self.foot.configure(text="" if collapse else "v1.0.0")
        self._draw_logo()

    # ------------------------------------------------------------- pages
    def get_page(self, key):
        if key not in self.pages:
            cls = next(c for k, _t, _i, c in NAV if k == key)
            self.pages[key] = cls(self)
        return self.pages[key]

    def show_page(self, key):
        if key == self.current:
            self.pages[key].on_show()
            return
        page = self.get_page(key)
        if self.current:
            self.pages[self.current].place_forget()
        self.current = key
        for k, b in self.nav.items():
            b.set_active(k == key)
        self.h_title.configure(text=page.title)
        self.h_sub.configure(text=page.subtitle)
        self._slide_in(page, 26)
        page.on_show()

    def _slide_in(self, page, offset):
        if self._slide_job:
            self.after_cancel(self._slide_job)
            self._slide_job = None
        page.place(x=offset, y=0, relwidth=1.0, relheight=1.0)
        if offset > 0:
            self._slide_job = self.after(12, lambda: self._slide_in(page, int(offset * 0.55)))
        else:
            page.place(x=0, y=0, relwidth=1.0, relheight=1.0)

    def _dispatch_key(self, event):
        page = self.pages.get(self.current)
        if page is not None:
            page.on_key(event)

    # --------------------------------------------------- cross-page API
    def toast(self, text, kind="info"):
        self.toaster.show(text, kind)

    def open_circuit(self, circuit, name="Untitled"):
        self.show_page("simulator")
        self.pages["simulator"].load_circuit(circuit, name)

    def open_project(self, path):
        self.show_page("simulator")
        self.pages["simulator"].open_path(path)

    def _close(self):
        self.store.save()
        self.destroy()