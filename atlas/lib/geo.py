"""Plain-Python cartography for the atlas: projection, simplification, labels, SVG paths.

One projection for every plate so that plates line up: Lambert Conformal Conic on WGS84,
standard parallels 25°N and 27.5°N, origin 26°N 93°E. Output is in metres; Frame maps
metres onto a millimetre viewBox so that stroke widths and font sizes are print sizes.
"""
import json, math
from pathlib import Path

A, F = 6378137.0, 1 / 298.257223563
E = math.sqrt(2 * F - F * F)
PHI1, PHI2, PHI0, LAM0 = map(math.radians, (25.0, 27.5, 26.0, 93.0))


def _m(phi): return math.cos(phi) / math.sqrt(1 - (E * math.sin(phi)) ** 2)
def _t(phi): return math.tan(math.pi / 4 - phi / 2) / ((1 - E * math.sin(phi)) / (1 + E * math.sin(phi))) ** (E / 2)


_N = (math.log(_m(PHI1)) - math.log(_m(PHI2))) / (math.log(_t(PHI1)) - math.log(_t(PHI2)))
_F = _m(PHI1) / (_N * _t(PHI1) ** _N)
_R0 = A * _F * _t(PHI0) ** _N


def project(lon, lat):
    """WGS84 lon/lat in degrees -> LCC metres (x east, y north)."""
    phi, lam = math.radians(lat), math.radians(lon)
    r = A * _F * _t(phi) ** _N
    th = _N * (lam - LAM0)
    return r * math.sin(th), _R0 - r * math.cos(th)


# ---------- reading GeoJSON ----------
def load(path):
    return json.loads(Path(path).read_text())["features"]


def polygons(geom):
    """Yield each polygon as a list of rings ([outer, hole...]) of (lon, lat)."""
    if not geom: return
    t = geom["type"]
    if t == "Polygon": yield geom["coordinates"]
    elif t == "MultiPolygon": yield from geom["coordinates"]
    elif t == "GeometryCollection":
        for g in geom["geometries"]: yield from polygons(g)


def lines(geom):
    t = geom["type"]
    if t == "LineString": yield geom["coordinates"]
    elif t == "MultiLineString": yield from geom["coordinates"]


# ---------- geometry ----------
def simplify(pts, tol):
    """Douglas-Peucker on projected points (iterative)."""
    if len(pts) < 3: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    while stack:
        i, j = stack.pop()
        (x1, y1), (x2, y2) = pts[i], pts[j]
        dx, dy = x2 - x1, y2 - y1; L = math.hypot(dx, dy)
        dmax, k = 0, -1
        for m in range(i + 1, j):
            # closed rings start and end on the same point: measure plain distance then
            d = abs(dy * (pts[m][0] - x1) - dx * (pts[m][1] - y1)) / L if L > 1e-9 else math.hypot(pts[m][0] - x1, pts[m][1] - y1)
            if d > dmax: dmax, k = d, m
        if dmax > tol: keep[k] = True; stack += [(i, k), (k, j)]
    return [p for p, f in zip(pts, keep) if f]


def ring_area(r):
    return sum(r[i][0] * r[i - 1][1] - r[i - 1][0] * r[i][1] for i in range(len(r))) / 2


def inside(pt, ring):
    x, y, c = pt[0], pt[1], False
    for i in range(len(ring)):
        (x1, y1), (x2, y2) = ring[i - 1], ring[i]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1: c = not c
    return c


def _seg_dist(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay; L = dx * dx + dy * dy
    t = 0 if L == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / L))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)


def label_point(rings, steps=28):
    """Pole of inaccessibility by grid refinement: the point inside the largest ring
    that is farthest from any edge. Returns (point, clearance)."""
    ring = max(rings, key=lambda r: abs(ring_area(r)))
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    best, bd = ((x0 + x1) / 2, (y0 + y1) / 2), -1
    for _ in range(3):
        sx, sy = (x1 - x0) / steps, (y1 - y0) / steps
        for i in range(steps + 1):
            for j in range(steps + 1):
                p = (x0 + i * sx, y0 + j * sy)
                if not inside(p, ring): continue
                d = min(_seg_dist(p, ring[k - 1], ring[k]) for k in range(len(ring)))
                if d > bd: best, bd = p, d
        x0, x1, y0, y1 = best[0] - 2 * sx, best[0] + 2 * sx, best[1] - 2 * sy, best[1] + 2 * sy
    return best, bd


# ---------- frame: metres -> millimetres on the page ----------
class Frame:
    """Fits a lon/lat box into a w x h millimetre panel; y grows downward."""

    def __init__(self, bbox, w, h, pad=0.02):
        self.bbox = bbox
        lon0, lat0, lon1, lat1 = bbox
        pts = [project(lon, lat) for lon in (lon0, (lon0 + lon1) / 2, lon1) for lat in (lat0, lat1)]
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        self.x0, self.y1 = min(xs), max(ys)
        sw, sh = max(xs) - min(xs), max(ys) - min(ys)
        self.k = min(w * (1 - 2 * pad) / sw, h * (1 - 2 * pad) / sh)  # mm per metre
        self.ox = (w - sw * self.k) / 2; self.oy = (h - sh * self.k) / 2
        self.w, self.h = w, h

    def m2mm(self, x, y): return self.ox + (x - self.x0) * self.k, self.oy + (self.y1 - y) * self.k
    def __call__(self, lon, lat): return self.m2mm(*project(lon, lat))
    @property
    def scale(self): return 1 / (self.k / 1000)  # 1 : N


def fmt(v): return f"{v:.2f}".rstrip("0").rstrip(".")


def path_rings(rings, fr, tol=0.15, close=True):
    """rings of lon/lat -> SVG path data in mm, simplified to tol mm."""
    out = []
    for r in rings:
        pts = simplify([fr(*p[:2]) for p in r], tol)
        if len(pts) < (3 if close else 2): continue
        out.append("M" + "L".join(f"{fmt(x)},{fmt(y)}" for x, y in pts) + ("Z" if close else ""))
    return "".join(out)


def esc(s): return str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
