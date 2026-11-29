"""Tiny Excalidraw scene builder that follows the excalidraw-diagram skill's
element template, plus an SVG preview renderer and an overlap checker."""
import json, random, html

FONT = 5          # Excalifont, required by the skill
CW = 0.55         # width estimate per char * fontSize
LH = 1.25

BANNED = ['"', '(', ')']


class Scene:
    def __init__(self):
        self.els = []
        self.n = 0
        self.boxes = {}       # name -> (x, y, w, h) for overlap checks
        self.segments = []    # (name, p1, p2, owners) line segments
        self.labels = []      # text boxes to check

    def _id(self, p):
        self.n += 1
        return f"{p}{self.n:04d}"

    def _base(self, t, x, y, w, h, **kw):
        e = {
            "id": self._id(t[:2]), "type": t, "x": x, "y": y, "width": w, "height": h,
            "angle": 0, "strokeColor": kw.get("stroke", "#1e1e1e"),
            "backgroundColor": kw.get("fill", "transparent"), "fillStyle": "solid",
            "strokeWidth": kw.get("sw", 2), "strokeStyle": kw.get("style", "solid"),
            "roughness": 0, "opacity": kw.get("opacity", 100),
            "groupIds": list(kw.get("groups", [])),
            "roundness": kw.get("roundness", None),
            "seed": random.randint(1, 2**31 - 1), "version": 1, "isDeleted": False,
            "boundElements": None, "updated": 1, "link": None, "locked": False,
        }
        self.els.append(e)
        return e

    def rect(self, x, y, w, h, round_=True, **kw):
        return self._base("rectangle", x, y, w, h, roundness={"type": 3} if round_ else None, **kw)

    def ellipse(self, cx, cy, r, **kw):
        return self._base("ellipse", cx - r, cy - r, 2 * r, 2 * r, **kw)

    def diamond(self, cx, cy, w, h, **kw):
        return self._base("diamond", cx - w / 2, cy - h / 2, w, h, **kw)

    def text(self, x, y, s, size=16, color="#1e1e1e", align="left", check=True, **kw):
        for b in BANNED:
            assert b not in s, f"banned char {b!r} in text: {s}"
        lines = s.split("\n")
        w = max(len(l) for l in lines) * size * CW
        h = len(lines) * size * LH
        if align == "center":
            x = x - w / 2
        e = self._base("text", x, y, w, h, stroke=color, **kw)
        e.update({"text": s, "fontSize": size, "fontFamily": FONT, "textAlign": align,
                  "verticalAlign": "top", "containerId": None, "originalText": s,
                  "autoResize": True, "lineHeight": LH})
        if check:
            self.labels.append((s.split("\n")[0][:30], (x, y, w, h)))
        return e

    def line(self, pts, curved=False, arrow=None, **kw):
        x0, y0 = pts[0]
        rel = [[px - x0, py - y0] for px, py in pts]
        xs = [p[0] for p in rel]; ys = [p[1] for p in rel]
        t = "arrow" if arrow else "line"
        e = self._base(t, x0, y0, max(xs) - min(xs), max(ys) - min(ys),
                       roundness={"type": 2} if curved else None, **kw)
        e.update({"points": rel, "lastCommittedPoint": None, "startBinding": None,
                  "endBinding": None, "startArrowhead": None,
                  "endArrowhead": "arrow" if arrow else None})
        if t == "line":
            e["polygon"] = False
        return e


def to_obsidian_md(scene):
    data = {"type": "excalidraw", "version": 2,
            "source": "https://github.com/zsviczian/obsidian-excalidraw-plugin",
            "elements": [e for e in scene.els if not e.get("_preview")],
            "appState": {"gridSize": None, "viewBackgroundColor": "#ffffff"},
            "files": {}}
    return ("---\nexcalidraw-plugin: parsed\ntags: [excalidraw]\n---\n"
            "==⚠  Switch to EXCALIDRAW VIEW in the MORE OPTIONS menu of this document. ⚠== "
            "You can decompress Drawing data with the command palette: 'Decompress current "
            "Excalidraw file'. For more info check in plugin settings under 'Saving'\n\n"
            "# Excalidraw Data\n\n## Text Elements\n%%\n## Drawing\n```json\n"
            + json.dumps(data, indent=1, ensure_ascii=False) + "\n```\n%%\n")


def to_svg(scene, pad=40):
    xs, ys, xe, ye = [], [], [], []
    for e in scene.els:
        xs.append(e["x"]); ys.append(e["y"])
        xe.append(e["x"] + e["width"]); ye.append(e["y"] + e["height"])
    minx, miny = min(xs) - pad, min(ys) - pad
    W, H = max(xe) - minx + pad, max(ye) - miny + pad
    W = H = max(W, H)
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" '
           f'viewBox="{minx:.0f} {miny:.0f} {W:.0f} {H:.0f}"><rect x="{minx}" y="{miny}" '
           f'width="{W}" height="{H}" fill="#fff"/>']
    for e in scene.els:
        st = e["strokeColor"]; fill = e["backgroundColor"]
        fill = "none" if fill == "transparent" else fill
        dash = {"dashed": ' stroke-dasharray="10 6"', "dotted": ' stroke-dasharray="3 5"'}.get(e["strokeStyle"], "")
        op = e["opacity"] / 100
        common = f'stroke="{st}" stroke-width="{e["strokeWidth"]}"{dash} opacity="{op}"'
        t = e["type"]
        if t == "rectangle":
            rx = 10 if e["roundness"] else 0
            out.append(f'<rect x="{e["x"]}" y="{e["y"]}" width="{e["width"]}" height="{e["height"]}" rx="{rx}" fill="{fill}" {common}/>')
        elif t == "ellipse":
            out.append(f'<ellipse cx="{e["x"]+e["width"]/2}" cy="{e["y"]+e["height"]/2}" rx="{e["width"]/2}" ry="{e["height"]/2}" fill="{fill}" {common}/>')
        elif t == "diamond":
            x, y, w, h = e["x"], e["y"], e["width"], e["height"]
            out.append(f'<polygon points="{x+w/2},{y} {x+w},{y+h/2} {x+w/2},{y+h} {x},{y+h/2}" fill="{fill}" {common}/>')
        elif t in ("line", "arrow"):
            pts = [(e["x"] + px, e["y"] + py) for px, py in e["points"]]
            if e["roundness"] and len(pts) >= 3:
                d = f"M{pts[0][0]},{pts[0][1]} C{pts[1][0]},{pts[1][1]} {pts[-2][0]},{pts[-2][1]} {pts[-1][0]},{pts[-1][1]}"
                out.append(f'<path d="{d}" fill="none" {common}/>')
            else:
                out.append(f'<polyline points="{" ".join(f"{a},{b}" for a, b in pts)}" fill="none" {common}/>')
            if t == "arrow" and e.get("endArrowhead") == "arrow":
                (ax, ay), (bx, by) = pts[-2], pts[-1]
                import math
                ang = math.atan2(by - ay, bx - ax)
                p1 = (bx - 14 * math.cos(ang - 0.4), by - 14 * math.sin(ang - 0.4))
                p2 = (bx - 14 * math.cos(ang + 0.4), by - 14 * math.sin(ang + 0.4))
                out.append(f'<polyline points="{p1[0]},{p1[1]} {bx},{by} {p2[0]},{p2[1]}" fill="none" stroke="{st}" stroke-width="{e["strokeWidth"]}"/>')
        elif t == "text":
            for i, l in enumerate(e["text"].split("\n")):
                yy = e["y"] + e["fontSize"] * (i + 0.95) * LH * 0.9
                out.append(f'<text x="{e["x"]}" y="{yy}" font-family="Comic Sans MS, sans-serif" font-size="{e["fontSize"]}" fill="{st}" xml:space="preserve">{html.escape(l)}</text>')
    out.append("</svg>")
    return "\n".join(out)


def _seg_hits_box(p1, p2, box, shrink=2):
    x, y, w, h = box
    x += shrink; y += shrink; w -= 2 * shrink; h -= 2 * shrink
    (ax, ay), (bx, by) = p1, p2
    if ax == bx:
        return x < ax < x + w and min(ay, by) < y + h and max(ay, by) > y
    if ay == by:
        return y < ay < y + h and min(ax, bx) < x + w and max(ax, bx) > x
    return False


def _box_overlap(a, b, gap=0):
    return not (a[0] + a[2] + gap <= b[0] or b[0] + b[2] + gap <= a[0] or
                a[1] + a[3] + gap <= b[1] or b[1] + b[3] + gap <= a[1])


def check(scene):
    problems = []
    names = list(scene.boxes)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if scene.boxes[a][4] is None and scene.boxes[b][4] is None and _box_overlap(scene.boxes[a][:4], scene.boxes[b][:4], 20):
                problems.append(f"cards too close/overlap: {a} {b}")
    for name, p1, p2, owners in scene.segments:
        for bn, bv in scene.boxes.items():
            if bn in owners:
                continue
            if _seg_hits_box(p1, p2, bv[:4]):
                problems.append(f"line {name} crosses card {bn}")
    for ln, lb in scene.labels:
        for bn, bv in scene.boxes.items():
            pass
    # label vs label overlap
    for i, (ln, lb) in enumerate(scene.labels):
        for mn, mb in scene.labels[i + 1:]:
            if _box_overlap(lb, mb, -1):
                problems.append(f"labels overlap: {ln!r} / {mn!r}")
        for name, p1, p2, owners in scene.segments:
            if _seg_hits_box(p1, p2, lb, shrink=0):
                problems.append(f"line {name} crosses label {ln!r}")
    return problems
