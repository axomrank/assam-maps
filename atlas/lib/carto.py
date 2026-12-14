"""Shared map furniture: base layers, rivers, label placement, graticule, scale bar, north arrow, locator.

All sizes are millimetres on the printed page (the SVG viewBox is in mm). Needs shapely (atlas/.venv).
"""
import json, math
from pathlib import Path
from shapely.geometry import LineString, box
from shapely import affinity
from .geo import Frame, path_rings, fmt, esc, project, label_point, simplify

ATLAS = Path(__file__).resolve().parents[1]
CLEAN = ATLAS / "data/clean"
APP_INDIA = ATLAS / "data/raw/external/india.json"

MAP_W, MAP_H = 192, 162              # map panel on an A4 landscape plate
BBOX = (89.55, 23.95, 96.25, 28.15)    # Assam frame
NE_BBOX = (88.75, 21.85, 97.1, 29.25)  # North-East frame

INK, MUTED, MAROON, GOLD = "#292929", "#6F625B", "#80151A", "#A77B37"
LAND_IN, LAND_OUT = "#EEE8E0", "#E2DDD6"   # Indian neighbours / other countries
DISTRICT_FILLS = ["#F1DDB5", "#D9E5C3", "#F2CDBE", "#D4DCEB", "#E6D6EA"]
RIVER_COL = {"main": "#3E7DB8", "north": "#1F5C99", "south": "#1B7A72", "head": "#173F6B", "barak": "#6A4C93"}

_cache = {}
def data(name):
    if name not in _cache: _cache[name] = json.loads((CLEAN / f"{name}.json").read_text())
    return _cache[name]


def frame(bbox=BBOX): return Frame(bbox, MAP_W, MAP_H, pad=0.0)


def label(x, y, text, size=2.2, anchor="middle", weight=None, italic=False, fill=INK, halo="#fff", spacing=None, rotate=None):
    a = [f'x="{fmt(x)}" y="{fmt(y)}"', f'font-size="{fmt(size)}"', f'text-anchor="{anchor}"', f'fill="{fill}"']
    if weight: a.append(f'font-weight="{weight}"')
    if italic: a.append('font-style="italic"')
    if spacing: a.append(f'letter-spacing="{spacing}"')
    if rotate is not None and abs(rotate) > 0.3: a.append(f'transform="rotate({fmt(rotate)} {fmt(x)} {fmt(y)})"')
    if halo: a.append(f'stroke="{halo}" stroke-width="{fmt(size * 0.28)}" stroke-linejoin="round" paint-order="stroke"')
    return f'<text {" ".join(a)}>{esc(text)}</text>'


# ---------------- label placement ----------------
class Placer:
    """Greedy label placement: a label goes only where its box touches no placed label and no obstacle."""

    def __init__(self, w=MAP_W, h=MAP_H, edge=1.5):
        self.boxes, self.obstacles = [], []
        self.inner = box(edge, edge, w - edge, h - edge)

    def block(self, geom): self.obstacles.append(geom)
    def block_box(self, x0, y0, x1, y1): self.boxes.append(box(x0, y0, x1, y1))

    @staticmethod
    def text_box(x, y, text, size, anchor="start", angle=0, cw=0.56, spacing=0):
        w = len(text) * size * cw + max(len(text) - 1, 0) * spacing
        x0 = x if anchor == "start" else x - w / 2 if anchor == "middle" else x - w
        b = box(x0, y - size * 0.74, x0 + w, y + size * 0.2)
        return affinity.rotate(b, angle, origin=(x, y)) if angle else b

    def free(self, b, pad=0.25):
        if not self.inner.contains(b): return False
        bb = b.buffer(pad)
        return not any(bb.intersects(o) for o in self.boxes) and not any(bb.intersects(o) for o in self.obstacles)

    def take(self, b): self.boxes.append(b)

    def point(self, x, y, text, size, r=0.9, **kw):
        """Try eight positions round a point; returns the <text> ('' if nothing fits)."""
        sp = kw.get("spacing") or 0
        cands = [(r, size * 0.35, "start"), (-r, size * 0.35, "end"), (r * 0.7, -r * 0.6, "start"), (r * 0.7, r * 0.6 + size * 0.7, "start"),
                 (-r * 0.7, -r * 0.6, "end"), (-r * 0.7, r * 0.6 + size * 0.7, "end"), (0, -r - 0.2, "middle"), (0, r + size * 0.8, "middle")]
        for soft in (False, True):
            for k in (1, 1.6):
                for dx, dy, anc in cands:
                    dx, dy = dx * k, dy * k if dy < 0 else dy + (k - 1) * r
                    b = self.text_box(x + dx, y + dy, text, size, anc, spacing=sp)
                    ok = self.free(b) if not soft else (self.inner.contains(b) and not any(b.buffer(0.2).intersects(o) for o in self.boxes))
                    if ok: self.take(b); return label(x + dx, y + dy, text, size, anchor=anc, **kw)
        return ""


def line_label(placer, line, text, size, fill, fracs=(0.5, 0.4, 0.6, 0.32, 0.68, 0.24, 0.76, 0.16, 0.84, 0.1, 0.9),
               offset=0.45, spacing=0.03, weight=None, italic=True, curvy=0.6, own=None):
    """Label set just beside a line (never on it), on a straight-enough stretch, where nothing else is."""
    w = len(text) * size * 0.56 + len(text) * spacing
    if line.length < w * 1.15: return ""
    for f in fracs:
        d = line.length * f
        if d - w / 2 < 0 or d + w / 2 > line.length: continue
        a, b = line.interpolate(d - w / 2), line.interpolate(d + w / 2)
        ang = math.degrees(math.atan2(b.y - a.y, b.x - a.x))
        flip = ang > 90 or ang < -90
        if flip: ang = ang - 180 if ang > 0 else ang + 180
        seg = LineString([line.interpolate(d - w / 2 + i * w / 10) for i in range(11)])
        if seg.hausdorff_distance(LineString([a, b])) > size * curvy: continue  # too curvy for a straight label
        mx, my = (a.x + b.x) / 2, (a.y + b.y) / 2
        nx, ny = math.sin(math.radians(ang)), -math.cos(math.radians(ang))  # unit normal pointing "up" the text
        dev = max(seg.hausdorff_distance(LineString([a, b])), 0)
        for side, lift in ((1, offset + dev), (-1, offset + dev + size * 0.72)):
            ox, oy = mx + side * nx * lift, my + side * ny * lift
            bx = placer.text_box(ox, oy, text, size, "middle", ang, spacing=spacing)
            if bx.intersects(own if own is not None else line) or not placer.free(bx, pad=0.12): continue
            placer.take(bx)
            return label(ox, oy, text, size, anchor="middle", italic=italic, fill=fill, halo=None, spacing=spacing, rotate=ang, weight=weight)
    return ""


# ---------------- base layers ----------------
ASSAM_LABELS = [  # (text, lon, lat, size, is_country)
    ("ARUNACHAL PRADESH", 93.6, 27.88, 2.4, False), ("BHUTAN", 90.85, 27.2, 2.6, True), ("MEGHALAYA", 91.25, 25.62, 2.4, False),
    ("NAGALAND", 94.55, 25.92, 2.2, False), ("MANIPUR", 93.95, 24.75, 2.2, False), ("MIZORAM", 92.75, 24.08, 2.0, False),
    ("TRIPURA", 91.95, 24.12, 2.0, False), ("BANGLADESH", 91.72, 24.62, 2.2, True), ("W. BENGAL", 89.86, 26.72, 1.7, False),
    ("MYANMAR", 95.75, 25.75, 2.6, True), ("CHINA", 95.9, 28.08, 2.2, True)]
NE_LABELS = [("ARUNACHAL PRADESH", 94.0, 28.3, 2.6, False), ("MEGHALAYA", 91.0, 25.45, 2.4, False),
             ("NAGALAND", 94.45, 26.0, 2.3, False), ("MANIPUR", 93.95, 24.35, 2.3, False), ("MIZORAM", 92.85, 22.85, 2.3, False),
             ("TRIPURA", 91.55, 23.35, 2.1, False), ("BANGLADESH", 90.0, 23.2, 2.8, True), ("BHUTAN", 90.5, 27.4, 2.6, True),
             ("MYANMAR", 95.7, 23.6, 2.8, True), ("CHINA", 92.3, 28.95, 2.6, True), ("W. BENGAL", 89.15, 26.0, 1.8, False)]


def base(fr, district_fill=None, district_stroke="#ffffff", district_sw=0.3, labels=ASSAM_LABELS, assam_edge=1.1):
    """Context land, Assam districts, and a maroon state edge drawn from the districts themselves."""
    out = [f'<rect width="{MAP_W}" height="{MAP_H}" fill="{LAND_OUT}"/>']
    ctx = data("context")["features"]
    india = [f for f in ctx if f["admin"] == "India"]; foreign = [f for f in ctx if f["admin"] != "India"]
    for f in india:
        out.append(f'<path d="{path_rings(f["rings"], fr, 0.2)}" fill="{LAND_IN}" stroke="#C9BFB4" stroke-width="0.18"/>')
    for f in foreign:  # international boundary: only the half on the Indian side survives the refill below
        out.append(f'<path d="{path_rings(f["rings"], fr, 0.2)}" fill="none" stroke="#8E847B" stroke-width="0.7" stroke-dasharray="2 0.7 0.5 0.7"/>')
    for f in foreign:
        out.append(f'<path d="{path_rings(f["rings"], fr, 0.2)}" fill="{LAND_OUT}" stroke="{LAND_OUT}" stroke-width="0.25"/>')
    ds = data("districts")["features"]
    fills = district_fill or colour_districts(ds)
    for f in ds:
        out.append(f'<path d="{path_rings(f["rings"], fr, 0.12)}" fill="none" stroke="{MAROON}" stroke-width="{assam_edge}" stroke-linejoin="round"/>')
    for f in ds:
        out.append(f'<path d="{path_rings(f["rings"], fr, 0.12)}" fill="{fills.get(f["name"], "#F7F2EB")}" stroke="{district_stroke}" stroke-width="{district_sw}" stroke-linejoin="round"/>')
    for t, lon, lat, s, country in labels:
        x, y = fr(lon, lat)
        if 0 < x < MAP_W and 0 < y < MAP_H:
            out.append(label(x, y, t, s, weight=700 if country else 400, fill="#9A8F86" if country else "#A79D94", spacing=0.6, halo=None))
    return "\n".join(out)


def colour_districts(ds, tol_km=1.5):
    """Greedy map colouring so that no two touching districts share a fill."""
    P = {f["name"]: [project(*p) for r in f["rings"] for p in r[::2]] for f in ds}
    bb = {n: (min(x for x, _ in v), min(y for _, y in v), max(x for x, _ in v), max(y for _, y in v)) for n, v in P.items()}
    t = tol_km * 1000; adj = {n: set() for n in P}
    names = sorted(P)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            A, B = bb[a], bb[b]
            if A[0] - t > B[2] or B[0] - t > A[2] or A[1] - t > B[3] or B[1] - t > A[3]: continue
            gb = {}
            for x, y in P[b]: gb.setdefault((int(x // t), int(y // t)), []).append((x, y))
            if any(math.hypot(x - u, y - v) < t for x, y in P[a] for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                   for u, v in gb.get((int(x // t) + dx, int(y // t) + dy), ())):
                adj[a].add(b); adj[b].add(a)
    col = {}
    for n in sorted(names, key=lambda n: -len(adj[n])):
        used = {col[m] for m in adj[n] if m in col}
        col[n] = next(c for c in DISTRICT_FILLS if c not in used)
    return col


def district_labels(fr):
    return {f["name"]: label_point([[fr(*p) for p in r] for r in f["rings"]]) for f in data("districts")["features"]}


def pale_districts(): return {f["name"]: "#F7F2EB" for f in data("districts")["features"]}


# ---------------- rivers ----------------
def river_lines(fr, systems=None, tol=0.12):
    """Projected rivers: [(feature, [LineString in mm])]."""
    out = []
    for r in data("rivers")["features"]:
        if systems and r["bank"] not in systems: continue
        ls = [LineString(pts) for pts in (simplify([fr(*p) for p in l], tol) for l in r["lines"]) if len(pts) > 1]
        view = box(-2, -2, MAP_W + 2, MAP_H + 2)  # clip to the frame so label positions fall on the visible stretch
        ls = [g for l in ls for g in _lines(l.intersection(view)) if g.length > 0.5]
        out.append((r, ls))
    return out


def _lines(g):
    if g.is_empty: return []
    if g.geom_type == "LineString": return [g]
    return [x for p in getattr(g, "geoms", []) for x in _lines(p)]


def draw_rivers(rl, widths, colours=RIVER_COL, casing=False):
    out = []
    for r, ls in sorted(rl, key=lambda t: t[0]["bank"] == "main"):
        w = widths.get(r["name"], widths.get(r["bank"], 0.35)); c = colours.get(r["name"], colours[r["bank"]])
        for l in ls:
            d = "M" + "L".join(f"{fmt(x)},{fmt(y)}" for x, y in l.coords)
            if casing and r["bank"] == "main":
                out.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{fmt(w + 0.45)}" stroke-linecap="round" stroke-linejoin="round"/>')
            out.append(f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{fmt(w)}" stroke-linecap="round" stroke-linejoin="round"/>')
    return "\n".join(out)


def block_rivers(placer, rl, widths):
    """Every drawn river becomes an obstacle as wide as its stroke."""
    for r, ls in rl:
        w = widths.get(r["name"], widths.get(r["bank"], 0.35))
        for l in ls: placer.block(l.buffer(w / 2 + 0.05))


def label_rivers(placer, rl, widths, size=1.3, colours=RIVER_COL, skip=(), main_size=2.0, main_names=()):
    """Tiny, crisp, halo-free river names beside their lines. The main stem first, then longest rivers.

    main_names: extra labels for the main stem, e.g. ("SIANG", "BRAHMAPUTRA"), each placed on its own stretch."""
    out = []
    order = sorted(rl, key=lambda t: (t[0]["bank"] != "main", -sum(l.length for l in t[1])))
    for r, ls in order:
        if r["name"] in skip or not ls: continue
        main = r["bank"] == "main"
        w = widths.get(r["name"], widths.get(r["bank"], 0.35)); col = colours.get(r["name"], colours[r["bank"]])
        if main:
            for text, fracs, *opt in (main_names or (("BRAHMAPUTRA", (0.5, 0.4, 0.6, 0.3, 0.7)),)):
                sz = opt[0] if opt else main_size; cv = opt[1] if len(opt) > 1 else 1.2
                for l in sorted(ls, key=lambda l: -l.length)[:1]:
                    own = l.buffer(w / 2 + 0.15)
                    t = line_label(placer, l, text, sz, col, fracs=fracs, spacing=0.35, weight=600, offset=w / 2 + 0.5, curvy=cv, own=own)
                    if t: out.append(t); break
            continue
        for l in sorted(ls, key=lambda l: -l.length)[:1]:
            out.append(line_label(placer, l, r["name"], size, col, offset=w / 2 + 0.35, own=l.buffer(w / 2 + 0.1)))
    return "\n".join(o for o in out if o)


# ---------------- furniture ----------------
def graticule(fr, step=1):
    out = ['<g fill="none" stroke="#B5A99D" stroke-width="0.12" stroke-dasharray="0.8 0.8" opacity="0.8">']
    labels = []
    lon0, lat0, lon1, lat1 = math.floor(fr.bbox[0]), math.floor(fr.bbox[1]), math.ceil(fr.bbox[2]), math.ceil(fr.bbox[3])
    for lon in range(lon0 - 1, lon1 + 2, step):
        pts = [fr(lon, la / 10) for la in range(lat0 * 10 - 20, lat1 * 10 + 20)]
        out.append('<path d="M' + "L".join(f"{fmt(x)},{fmt(y)}" for x, y in pts) + '"/>')
        bottom = [p for p in pts if p[1] <= MAP_H]
        if bottom and 3 < bottom[0][0] < MAP_W - 3: labels.append(label(bottom[0][0], MAP_H - 1.2, f"{lon}°E", 1.7, fill=MUTED, halo=LAND_OUT))
    for lat in range(lat0, lat1 + 1, step):
        pts = [fr(lo / 10, lat) for lo in range(lon0 * 10 - 20, lon1 * 10 + 20)]
        out.append('<path d="M' + "L".join(f"{fmt(x)},{fmt(y)}" for x, y in pts) + '"/>')
        left = [p for p in pts if p[0] >= 0]
        if left and 3 < left[0][1] < MAP_H - 3: labels.append(label(1.2, left[0][1] - 0.6, f"{lat}°N", 1.7, anchor="start", fill=MUTED, halo=LAND_OUT))
    out.append("</g>")
    return "\n".join(out + labels)


def scale_bar(fr, x, y, km=100):
    mm_per_km = fr.k * 1000; L = km * mm_per_km; seg = L / 4
    out = [f'<g transform="translate({fmt(x)},{fmt(y)})">']
    for i in range(4):
        out.append(f'<rect x="{fmt(i * seg)}" y="0" width="{fmt(seg)}" height="1.1" fill="{INK if i % 2 == 0 else "#fff"}" stroke="{INK}" stroke-width="0.15"/>')
    for i, v in enumerate([0, km // 4, km // 2, 3 * km // 4, km]):
        out.append(label(i * seg, 3.6, str(v), 1.7, fill=INK, halo=None))
    out.append(label(L + 1.5, 1.1, "km", 1.7, anchor="start", fill=INK, halo=None))
    rf = round(fr.scale / 100000) * 100000
    out.append(label(0, -1.4, f"Scale about 1 : {rf:,.0f}".replace(",", " "), 1.7, anchor="start", fill=MUTED, halo=None))
    out.append("</g>")
    return "\n".join(out)


def north_arrow(x, y, s=7):
    return (f'<g transform="translate({fmt(x)},{fmt(y)})"><path d="M0,{-s/2} L{s*0.28},{s/2} L0,{s*0.3} Z" fill="{INK}"/>'
            f'<path d="M0,{-s/2} L{-s*0.28},{s/2} L0,{s*0.3} Z" fill="#fff" stroke="{INK}" stroke-width="0.2"/>'
            + label(0, -s / 2 - 1.2, "N", 2.2, weight=700, halo=None) + "</g>")


def locator(x, y, w=30, caption="Assam in India"):
    """India outline with Assam highlighted; simple equirectangular, India only."""
    ind = json.loads(APP_INDIA.read_text())
    lat0, lon0, lat1, lon1 = 6.5, 68, 37.2, 97.5
    k = w / ((lon1 - lon0) * math.cos(math.radians(22))); h = (lat1 - lat0) * k
    P = lambda la, lo: (x + (lo - lon0) * math.cos(math.radians(22)) * k, y + (lat1 - la) * k)
    rings = [r for r in ind["outline"] if len(r) > 12]
    d = "".join("M" + "L".join(f"{fmt(a)},{fmt(b)}" for a, b in (P(la, lo) for la, lo in r)) + "Z" for r in rings)
    st = data("state")["rings"]
    ds = "".join("M" + "L".join(f"{fmt(a)},{fmt(b)}" for a, b in (P(p[1], p[0]) for p in r[::25])) + "Z" for r in st)
    return (f'<g><rect x="{fmt(x - 1.5)}" y="{fmt(y - 1.5)}" width="{fmt(w + 3)}" height="{fmt(h + 6)}" fill="#fff" stroke="#CFC5BB" stroke-width="0.2" rx="1"/>'
            f'<path d="{d}" fill="#E9E2D9" stroke="#A99E94" stroke-width="0.15"/><path d="{ds}" fill="{MAROON}"/>'
            + label(x + w / 2, y + h + 3, caption, 1.7, fill=MUTED, halo=None) + "</g>"), (x - 1.5, y - 1.5, x + w + 1.5, y + h + 4.5)


def legend(x, y, w, rows, title="LEGEND", step=4.2):
    """rows: [(symbol_fn(cx, cy) -> svg, text)]. Returns (svg, box)."""
    h = 6 + len(rows) * step
    out = [f'<rect x="{fmt(x - 2)}" y="{fmt(y - 4)}" width="{fmt(w)}" height="{fmt(h)}" fill="#fff" fill-opacity="0.94" stroke="#CFC5BB" stroke-width="0.2" rx="1"/>',
           label(x, y, title, 1.8, anchor="start", weight=700, halo=None, spacing=0.4)]
    for i, (sym, t) in enumerate(rows):
        cy = y + 3.6 + i * step
        out.append(sym(x + 2.5, cy)); out.append(label(x + 6.5, cy + 0.6, t, 1.7, anchor="start", halo=None))
    return "<g>" + "".join(out) + "</g>", (x - 2, y - 4, x - 2 + w, y - 4 + h)


def furniture(fr, placer, legend_rows, legend_w=50, legend_pos="bl", scale_x=None, locator_on=True):
    """Legend, scale bar, north arrow and locator; their boxes are blocked for labels. Returns svg."""
    out = []
    lx, ly = 6, MAP_H - 8 - len(legend_rows) * 4.2
    lg, b = legend(lx, ly, legend_w, legend_rows); out.append(lg); placer.block_box(*b)
    sx = scale_x if scale_x is not None else b[2] + 6
    out.append(scale_bar(fr, sx, MAP_H - 9)); placer.block_box(sx - 1, MAP_H - 13, sx + 45, MAP_H - 3)
    out.append(north_arrow(MAP_W - 8, 10)); placer.block_box(MAP_W - 12, 2, MAP_W - 3, 15)
    if locator_on:
        loc, lb = locator(MAP_W - 36, MAP_H - 40); out.append(loc); placer.block_box(*lb)
    return "\n".join(out)


def svg(body, title):
    return (f'<svg class="map" viewBox="0 0 {MAP_W} {MAP_H}" width="{MAP_W}mm" height="{MAP_H}mm" role="img" aria-label="{esc(title)}" '
            f'font-family="Noto Sans, sans-serif" xmlns="http://www.w3.org/2000/svg">'
            f'<defs><clipPath id="clip"><rect width="{MAP_W}" height="{MAP_H}"/></clipPath></defs>'
            f'<g clip-path="url(#clip)">{body}</g><rect width="{MAP_W}" height="{MAP_H}" fill="none" stroke="{INK}" stroke-width="0.3"/></svg>')
