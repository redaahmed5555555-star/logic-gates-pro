"""Drawing primitives for circuits (screen, PNG, SVG) plus CSV / print helpers."""
import csv
import html
import math
import os
import tempfile
import webbrowser

from . import gates
from .circuit import wire_points, IN_W, IN_H, OUT_W, OUT_H, GATE_W, GATE_H
from .theme import C, FONT, lerp_color


# ------------------------------------------------------------- primitives
def _rrect(x1, y1, x2, y2, r, n=6):
    pts = []
    for cx, cy, a0 in ((x2 - r, y1 + r, -90), (x2 - r, y2 - r, 0), (x1 + r, y2 - r, 90), (x1 + r, y1 + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def _poly(pts, fill=None, outline=None, width=1, dash=None, tags=()):
    return dict(t="poly", pts=pts, fill=fill, outline=outline, width=width, dash=dash, tags=tags)


def _line(pts, color, width=2, dash=None, tags=()):
    return dict(t="line", pts=pts, color=color, width=width, dash=dash, tags=tags)


def _oval(cx, cy, r, fill=None, outline=None, width=1, tags=()):
    return dict(t="oval", pts=[(cx - r, cy - r), (cx + r, cy + r)], fill=fill, outline=outline, width=width, tags=tags)


def _text(x, y, text, color, size=10, bold=False, anchor="center", mono=False):
    return dict(t="text", pts=[(x, y)], text=text, color=color, size=size, bold=bold, anchor=anchor, mono=mono)


def circuit_primitives(circ, vals=None, selected=(), selected_wire=None, temp_wire=None,
                       hover_port=None, targets=(), export=False):
    """Describe how to draw a circuit as a list of simple primitives."""
    vals = circ.evaluate() if vals is None else vals
    prims = []
    # ---- wires (drawn below the nodes)
    for w in circ.wires:
        s, d = circ.nodes[w.src], circ.nodes[w.dst]
        pts = wire_points(s.output_position(), d.input_positions()[w.port])
        v = vals.get(w.src, 0)
        sel = (w is selected_wire) and not export
        if v:
            prims.append(_line(pts, lerp_color(C["bg"], C["cyan"], 0.22), 8, tags=("wire",)))
            prims.append(_line(pts, C["yellow"] if sel else C["cyan"], 3,
                               None if export else (10, 6), tags=("wire_on",)))
        else:
            prims.append(_line(pts, C["yellow"] if sel else C["wire_off"], 3 if sel else 2, tags=("wire",)))
    if temp_wire:
        prims.append(_line(temp_wire, C["yellow"], 2, (6, 4)))
    # ---- nodes
    for n in circ.nodes.values():
        v = vals.get(n.id, 0)
        x, y = n.x, n.y
        if n.kind == "INPUT":
            col = C["cyan"]
            prims.append(_text(x + 4, y - 4, n.label, C["text"], 10, True, "sw"))
            prims.append(_poly(_rrect(x, y, x + IN_W, y + IN_H, 18),
                               lerp_color(C["panel"], col, 0.30) if v else C["panel2"],
                               col if v else C["border"], 2))
            kx = x + 46 if v else x + 18
            prims.append(_oval(kx, y + 18, 12, col if v else C["muted"]))
            prims.append(_text(x + 20 if v else x + 44, y + 18, str(v), col if v else C["muted"], 10, True))
            ox, oy = n.output_position()
            prims.append(_oval(ox, oy, 5, C["cyan"] if v else C["bg"], C["cyan"] if v else C["muted"], 2))
        elif n.kind == "OUTPUT":
            cx, cy = x + 28, y + OUT_H / 2
            if v:
                prims.append(_oval(cx, cy, 24, lerp_color(C["bg"], C["green"], 0.15)))
                prims.append(_oval(cx, cy, 19, lerp_color(C["bg"], C["green"], 0.35)))
            prims.append(_line([(x, cy), (cx - 15, cy)], C["green"] if v else C["wire_off"], 2))
            prims.append(_oval(cx, cy, 15, C["green"] if v else C["panel2"],
                               "#c8ffe5" if v else C["border"], 2))
            prims.append(_text(cx, cy, str(v), C["bg"] if v else C["muted"], 11, True))
            prims.append(_text(cx, y + OUT_H + 4, n.label, C["text"], 9, True, "n"))
            px, py = n.input_positions()[0]
            src = circ.wire_to(n.id, 0)
            on = src is not None and vals.get(src.src, 0)
            prims.append(_oval(px, py, 5, C["cyan"] if on else C["bg"], C["cyan"] if on else C["muted"], 2))
        else:
            info = gates.GATES[n.kind]
            col = info["color"]
            geom = gates.gate_geometry(n.kind, x, y, GATE_W, GATE_H)
            fill = lerp_color(C["panel"], col, 0.22) if v else C["panel"]
            wd = 3 if v else 2
            prims.append(_poly(geom["poly"], fill, col, wd))
            for ln in geom["lines"]:
                prims.append(_line(ln, col, wd))
            if geom["bubble"]:
                bx, by, br = geom["bubble"]
                prims.append(_oval(bx, by, br, fill, col, wd))
            lx = x + (30 if n.kind == "NOT" else 46)
            prims.append(_text(lx, y + GATE_H / 2, n.kind, col if v else C["muted"], 9, True))
            sources = circ.sources(n.id)
            for (px, py), src in zip(geom["inputs"], sources):
                on = src is not None and vals.get(src, 0)
                prims.append(_oval(px, py, 5, C["cyan"] if on else C["bg"], C["cyan"] if on else C["muted"], 2))
            ox, oy = geom["output"]
            prims.append(_oval(ox, oy, 5, C["cyan"] if v else C["bg"], C["cyan"] if v else C["muted"], 2))
        if n.id in selected and not export:
            x1, y1, x2, y2 = n.bbox()
            pad = 8
            prims.append(_poly([(x1 - pad, y1 - pad), (x2 + pad, y1 - pad), (x2 + pad, y2 + pad), (x1 - pad, y2 + pad)],
                               None, C["purple"], 2, (5, 4)))
    for (tx, ty) in targets:
        prims.append(_oval(tx, ty, 9, None, lerp_color(C["bg"], C["cyan"], 0.6), 2))
    if hover_port:
        prims.append(_oval(hover_port[0], hover_port[1], 10, None, C["yellow"], 2))
    return prims


def paint_primitives(canvas, prims, scale=1.0, dx=0.0, dy=0.0):
    """Draw primitives onto a Tk canvas."""
    def tr(pts):
        out = []
        for px, py in pts:
            out.extend((px * scale + dx, py * scale + dy))
        return out

    for p in prims:
        t = p["t"]
        if t == "poly":
            kw = dict(fill=p["fill"] or "", outline=p["outline"] or "", width=max(1, p["width"] * scale),
                      tags=p["tags"])
            if p["dash"]:
                kw["dash"] = p["dash"]
            canvas.create_polygon(tr(p["pts"]), joinstyle="round", **kw)
        elif t == "line":
            kw = dict(fill=p["color"], width=max(1, p["width"] * scale), capstyle="round",
                      joinstyle="round", tags=p["tags"])
            if p["dash"]:
                kw["dash"] = p["dash"]
            canvas.create_line(tr(p["pts"]), **kw)
        elif t == "oval":
            (x1, y1), (x2, y2) = p["pts"]
            canvas.create_oval(x1 * scale + dx, y1 * scale + dy, x2 * scale + dx, y2 * scale + dy,
                               fill=p["fill"] or "", outline=p["outline"] or "",
                               width=max(1, p["width"] * scale), tags=p["tags"])
        elif t == "text":
            x, y = p["pts"][0]
            fam = "Consolas" if p["mono"] else FONT
            canvas.create_text(x * scale + dx, y * scale + dy, text=p["text"], fill=p["color"],
                               anchor=p["anchor"],
                               font=(fam, max(6, int(round(p["size"] * scale))), "bold" if p["bold"] else "normal"))


# ------------------------------------------------------------ SVG / PNG
def _bounds(circ, pad=36):
    x1, y1, x2, y2 = circ.bounds()
    return x1 - pad, y1 - pad, x2 + pad, y2 + pad


def export_svg(circ, path):
    x1, y1, x2, y2 = _bounds(circ)
    w, h = x2 - x1, y2 - y1
    prims = circuit_primitives(circ, export=True)
    out = ['<?xml version="1.0" encoding="UTF-8"?>',
           '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="%.1f %.1f %.1f %.1f">'
           % (w, h, x1, y1, w, h),
           '<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/>' % (x1, y1, w, h, C["bg"])]

    def pts_attr(pts):
        return " ".join("%.1f,%.1f" % p for p in pts)

    for p in prims:
        t = p["t"]
        if t == "poly":
            out.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>'
                       % (pts_attr(p["pts"]), p["fill"] or "none", p["outline"] or "none", p["width"]))
        elif t == "line":
            out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="%s" stroke-linecap="round" stroke-linejoin="round"/>'
                       % (pts_attr(p["pts"]), p["color"], p["width"]))
        elif t == "oval":
            (ax, ay), (bx, by) = p["pts"]
            out.append('<ellipse cx="%.1f" cy="%.1f" rx="%.1f" ry="%.1f" fill="%s" stroke="%s" stroke-width="%s"/>'
                       % ((ax + bx) / 2, (ay + by) / 2, (bx - ax) / 2, (by - ay) / 2,
                          p["fill"] or "none", p["outline"] or "none", p["width"]))
        elif t == "text":
            x, y = p["pts"][0]
            a = p["anchor"]
            anchor = "start" if "w" in a else ("end" if "e" in a else "middle")
            base = "hanging" if a.startswith("n") else ("auto" if a.startswith("s") else "central")
            out.append('<text x="%.1f" y="%.1f" fill="%s" font-size="%d" font-family="Segoe UI, Arial, sans-serif" '
                       'font-weight="%s" text-anchor="%s" dominant-baseline="%s">%s</text>'
                       % (x, y, p["color"], int(p["size"] * 1.35), "bold" if p["bold"] else "normal",
                          anchor, base, html.escape(str(p["text"]))))
    out.append("</svg>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(out))


def _pil_font(size):
    from PIL import ImageFont
    for name in ("segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except (OSError, IOError):
            continue
    return ImageFont.load_default()


_PIL_ANCHOR = {"center": "mm", "w": "lm", "e": "rm", "n": "mt", "s": "ms",
               "nw": "lt", "ne": "rt", "sw": "ls", "se": "rs"}


def png_available():
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False


def export_png(circ, path, scale=2, ss=3):
    """Render the circuit to a PNG (needs Pillow). Super-sampled for smooth edges."""
    from PIL import Image, ImageDraw
    x1, y1, x2, y2 = _bounds(circ)
    k = scale * ss
    W, H = int((x2 - x1) * k), int((y2 - y1) * k)
    img = Image.new("RGB", (W, H), C["bg"])
    d = ImageDraw.Draw(img)

    def tr(pts):
        return [((px - x1) * k, (py - y1) * k) for px, py in pts]

    for p in circuit_primitives(circ, export=True):
        t = p["t"]
        if t == "poly":
            pts = tr(p["pts"])
            if p["fill"]:
                d.polygon(pts, fill=p["fill"])
            if p["outline"]:
                d.line(pts + [pts[0]], fill=p["outline"], width=max(1, int(p["width"] * k)), joint="curve")
        elif t == "line":
            d.line(tr(p["pts"]), fill=p["color"], width=max(1, int(p["width"] * k)), joint="curve")
        elif t == "oval":
            (ax, ay), (bx, by) = tr(p["pts"])
            d.ellipse([ax, ay, bx, by], fill=p["fill"] or None, outline=p["outline"] or None,
                      width=max(1, int(p["width"] * k)))
        elif t == "text":
            (tx, ty), = tr(p["pts"])
            f = _pil_font(int(p["size"] * 1.35 * k))
            try:
                d.text((tx, ty), str(p["text"]), fill=p["color"], font=f, anchor=_PIL_ANCHOR.get(p["anchor"], "mm"))
            except (ValueError, TypeError):
                d.text((tx, ty), str(p["text"]), fill=p["color"], font=f)
    img = img.resize((W // ss, H // ss), Image.LANCZOS)
    img.save(path, "PNG")


# ---------------------------------------------------------- CSV / printing
def export_csv(path, headers, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)


def print_table(title, headers, rows, n_inputs=None):
    """Open a printable HTML page in the default browser (print dialog opens automatically)."""
    n_inputs = n_inputs if n_inputs is not None else max(1, len(headers) - 1)
    th = "".join("<th>%s</th>" % html.escape(str(h)) for h in headers)
    body = []
    for r in rows:
        cells = []
        for i, v in enumerate(r):
            cls = "in" if i < n_inputs else ("one" if str(v) == "1" else "zero")
            cells.append('<td class="%s">%s</td>' % (cls, html.escape(str(v))))
        body.append("<tr>%s</tr>" % "".join(cells))
    page = """<!doctype html><html><head><meta charset="utf-8"><title>%s</title>
<style>
body{font-family:'Segoe UI',Arial,sans-serif;margin:40px;color:#111}
h1{font-size:22px;margin:0 0 4px} p{color:#555;margin:0 0 18px;font-size:13px}
table{border-collapse:collapse;min-width:280px}
th,td{border:1px solid #888;padding:7px 18px;text-align:center;font-family:Consolas,monospace;font-size:15px}
th{background:#1f2a55;color:#fff} td.in{background:#eef1ff} td.one{background:#d6f8e6;font-weight:bold}
td.zero{background:#fde3e8}
@media print{body{margin:12mm}}
</style></head><body onload="window.print()">
<h1>%s</h1><p>Generated by LOGIC GATES PRO &mdash; Digital Logic Simulator</p>
<table><thead><tr>%s</tr></thead><tbody>%s</tbody></table></body></html>""" % (
        html.escape(title), html.escape(title), th, "".join(body))
    fd, path = tempfile.mkstemp(suffix=".html", prefix="logic_gates_")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(page)
    webbrowser.open("file://" + path.replace("\\", "/") if os.name != "nt" else "file:///" + path.replace("\\", "/"))
    return path