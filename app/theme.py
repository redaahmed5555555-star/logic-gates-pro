"""Theme: colours, fonts and small drawing helpers shared by the whole app."""
import tkinter as tk
from tkinter import ttk

C = {
    "bg": "#070b16",
    "bg2": "#0b1020",
    "panel": "#11172e",
    "panel2": "#18203d",
    "panel3": "#212b52",
    "border": "#2a3566",
    "text": "#e8edff",
    "muted": "#8b97c4",
    "blue": "#2f8bff",
    "cyan": "#22e4ff",
    "purple": "#a855f7",
    "pink": "#ff4fd8",
    "green": "#2cff9a",
    "red": "#ff4d6d",
    "yellow": "#ffd166",
    "wire_off": "#3a4580",
    "grid": "#121a36",
}

FONT = "Segoe UI"
MONO = "Consolas"


def font(size=10, weight="normal"):
    return (FONT, size, weight)


def mono(size=10, weight="normal"):
    return (MONO, size, weight)


def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_to_hex(rgb):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(v))) for v in rgb)


def lerp_color(c1, c2, t):
    a, b = hex_to_rgb(c1), hex_to_rgb(c2)
    return rgb_to_hex([a[i] + (b[i] - a[i]) * t for i in range(3)])


def round_rect_points(x1, y1, x2, y2, r):
    """Points for a rounded rectangle (use with smooth=True)."""
    return [x1 + r, y1, x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
            x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2, x2 - r, y2,
            x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y2 - r, x1, y1 + r,
            x1, y1 + r, x1, y1]


def apply_styles(root):
    """Dark ttk styles (scrollbars)."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    for orient in ("Vertical", "Horizontal"):
        name = orient + ".TScrollbar"
        style.configure(name, background=C["panel3"], troughcolor=C["bg2"],
                        bordercolor=C["bg2"], arrowcolor=C["muted"],
                        lightcolor=C["panel3"], darkcolor=C["panel3"], relief="flat")
        style.map(name, background=[("active", C["border"])])