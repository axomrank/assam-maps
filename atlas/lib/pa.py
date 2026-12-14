"""Protected-area drawing shared by the section 3 plates: boundaries from data/clean/pa.json, points as a fallback."""
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from .carto import data, label, MAP_W, MAP_H
from .geo import fmt, simplify

NP, WS, TIGER, WHS, BIO, RAMSAR, ELE = "#24603A", "#7FAF68", "#CF4A2A", "#B8902F", "#2F7D5B", "#2F6A9E", "#6B4E9B"
NEIGHBOUR = "#C9D6BE"
YEAR_NP = {"Kaziranga": 1974, "Manas": 1990, "Nameri": 1998, "Orang": 1999, "Dibru-Saikhowa": 1999, "Dehing Patkai": 2021, "Raimona": 2021}
TIGER_YEAR = {"Manas": 1973, "Nameri": 2000, "Kaziranga": 2006, "Orang": 2016}


def shapes(fr, kinds=None, assam_only=True):
    """[(feature, shapely polygon in mm)] for the chosen kinds."""
    out = []
    for f in data("pa")["features"]:
        if kinds and f["kind"] not in kinds: continue
        if assam_only and not f["assam"] and f["kind"] != "nb": continue
        polys = [Polygon(simplify([fr(*p) for p in r], 0.05)) for r in f["rings"]]
        g = unary_union([p.buffer(0) for p in polys if len(p.exterior.coords) > 3])
        if g.is_empty or not g.intersects(box(0, 0, MAP_W, MAP_H)): continue
        out.append((f, g))
    return out


def path(g):
    polys = list(getattr(g, "geoms", [g]))
    return "".join("M" + "L".join(f"{fmt(x)},{fmt(y)}" for x, y in p.exterior.coords) + "Z" for p in polys)


def draw(items, fill, stroke, sw=0.25, opacity=1, dash=None):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return "".join(f'<path d="{path(g)}" fill="{fill}" fill-opacity="{opacity}" stroke="{stroke}" stroke-width="{sw}"{d} stroke-linejoin="round"/>'
                   for _, g in items)


def label_area(pl, g, text, size, fill, weight=None, italic=False, inside_min=None):
    """Name an area: inside it when it is big enough, else beside it."""
    c = g.representative_point()
    if inside_min:
        b = pl.text_box(c.x, c.y + size * 0.35, text, size, "middle")
        if g.buffer(0.2).contains(b) and pl.free(b, pad=0.1):
            pl.take(b); return label(c.x, c.y + size * 0.35, text, size, weight=weight, italic=italic, fill=fill, halo=None)
    minx, miny, maxx, maxy = g.bounds
    r = max(maxx - minx, maxy - miny) / 2 + 0.5
    cx, cy = (minx + maxx) / 2, (miny + maxy) / 2
    return pl.point(cx, cy, text, size, r=r, weight=weight, italic=italic, fill=fill, halo="#fff")


def block(pl, items, pad=0.1):
    for _, g in items: pl.block(g.buffer(pad))


def base_layers(fr, pl):
    """Pale districts, faint main rivers and neighbouring protected areas: the common ground of section 3."""
    from .carto import base, graticule, pale_districts, river_lines, draw_rivers
    body = [base(fr, district_fill=pale_districts(), district_stroke="#D9CFC4", district_sw=0.18), graticule(fr)]
    body.append(draw_rivers(river_lines(fr, systems=("main", "head")), {"main": 1.0, "head": 0.4}, colours={"main": "#B8D1E6", "head": "#B8D1E6"}))
    nb = shapes(fr, kinds=("nb",), assam_only=False)
    body.append(draw(nb, NEIGHBOUR, "#AEBFA2", 0.15, opacity=0.8))
    return body


def sym_square(c, s=2.2): return lambda X, Y: f'<rect x="{X - s / 2}" y="{Y - s / 2}" width="{s}" height="{s}" fill="{c}"/>'
def sym_patch(fill, stroke, dash=None, sw=0.3):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return lambda X, Y: f'<rect x="{X - 2.3}" y="{Y - 1.3}" width="4.6" height="2.6" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"{d}/>'
