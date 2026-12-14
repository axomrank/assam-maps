"""Plate 8.1 · National highways and great bridges."""
from shapely.geometry import LineString, box
from lib.carto import (data, frame, base, graticule, svg, label, furniture, Placer, pale_districts, river_lines, draw_rivers, INK, MAROON, GOLD)
from lib.geo import fmt, simplify
from lib.pyq import stats_match, pick

NH, NH_BUILD = "#B23A2E", "#B23A2E"
TOWNS = [("Guwahati", 91.75, 26.18), ("Silchar", 92.78, 24.83), ("Dibrugarh", 94.91, 27.47), ("Jorhat", 94.21, 26.76), ("Tezpur", 92.79, 26.65),
         ("Nagaon", 92.69, 26.35), ("Bongaigaon", 90.56, 26.48), ("Dhubri", 89.98, 26.02), ("Tinsukia", 95.36, 27.49), ("Diphu", 93.44, 25.84),
         ("Haflong", 93.01, 25.17), ("North Lakhimpur", 94.10, 27.24), ("Golaghat", 93.97, 26.51), ("Kokrajhar", 90.27, 26.40), ("Sivasagar", 94.64, 26.99)]
BRIDGES = {  # OSM name -> label
    "Bhupen Hazarika Setu": "Bhupen Hazarika Setu (2017)", "Bogibeel Bridge": "Bogibeel Bridge (2018)", "Kolia Bhomora Setu": "Kolia Bhomora Setu (1987)",
    "Naranarayan Setu": "Naranarayan Setu (1998)", "New Saraighat Bridge": "Saraighat Bridges (1962, 2017)"}


def shield(x, y, num):
    w = 1.0 + len(num) * 1.05; h = 2.3
    return (f'<rect x="{fmt(x - w / 2)}" y="{fmt(y - h / 2)}" width="{fmt(w)}" height="{h}" rx="0.5" fill="#fff" stroke="{NH}" stroke-width="0.3"/>'
            + label(x, y + 0.62, num, 1.6, weight=700, fill=NH, halo=None)), box(x - w / 2, y - h / 2, x + w / 2, y + h / 2)


def build():
    fr = frame(); pl = Placer()
    body = [base(fr, district_fill=pale_districts(), district_stroke="#D9CFC4", district_sw=0.18), graticule(fr)]
    body.append(draw_rivers(river_lines(fr, systems=("main", "head")), {"main": 1.0, "head": 0.4}, colours={"main": "#B8D1E6", "head": "#B8D1E6"}))
    nhs = data("nh")["features"]; drawn = []
    for f in nhs:
        ls = [LineString(p) for p in (simplify([fr(*q) for q in l], 0.1) for l in f["lines"]) if len(p) > 1]
        ls = [l for l in ls if l.intersects(box(0, 0, 192, 162))]
        if not ls: continue
        drawn.append((f, ls))
        for l in ls:
            d = "M" + "L".join(f"{fmt(a)},{fmt(b)}" for a, b in l.coords)
            body.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="0.85" stroke-linejoin="round" stroke-linecap="round"/>')
            body.append(f'<path d="{d}" fill="none" stroke="{NH}" stroke-width="0.5" stroke-linejoin="round" stroke-linecap="round"/>')
    br = {}
    for b in data("bridges")["features"]:
        if b["name"] in BRIDGES and b["name"] not in br: br[b["name"]] = b
    marks = []
    for name, b in br.items():
        x, y = fr(*b["xy"])
        marks.append(f'<rect x="{fmt(x - 1.1)}" y="{fmt(y - 1.1)}" width="2.2" height="2.2" fill="{GOLD}" stroke="#fff" stroke-width="0.35" transform="rotate(45 {fmt(x)} {fmt(y)})"/>')
        pl.block_box(x - 1.3, y - 1.3, x + 1.3, y + 1.3)
    for t, lon, lat in TOWNS:
        x, y = fr(lon, lat)
        marks.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="0.6" fill="{INK}" stroke="#fff" stroke-width="0.25"/>')
        pl.block_box(x - 0.7, y - 0.7, x + 0.7, y + 0.7)
    rows = [(lambda X, Y: f'<line x1="{X-2.3}" y1="{Y}" x2="{X+2.3}" y2="{Y}" stroke="{NH}" stroke-width="0.5"/>', "National highway"),
            (lambda X, Y: shield(X, Y, "27")[0], "NH number (2010 numbering)"),
            (lambda X, Y: f'<rect x="{X-1.1}" y="{Y-1.1}" width="2.2" height="2.2" fill="{GOLD}" transform="rotate(45 {X} {Y})"/>', "Major bridge on the Brahmaputra system"),
            (lambda X, Y: f'<circle cx="{X}" cy="{Y}" r="0.6" fill="{INK}"/>', "Town")]
    body.append(furniture(fr, pl, rows, legend_w=50))
    for name, b in br.items():
        x, y = fr(*b["xy"]); marks.append(pl.point(x, y, BRIDGES[name], 1.55, r=1.5, weight=700, fill="#7A5A1E", halo="#fff"))
    for t, lon, lat in TOWNS:
        x, y = fr(lon, lat); marks.append(pl.point(x, y, t, 1.5, r=0.9, fill=INK, halo="#fff"))
    shields = []
    for f, ls in sorted(drawn, key=lambda t: -t[0]["km"]):
        n = 2 if f["km"] > 300 else 1; placed = 0
        for l in sorted(ls, key=lambda l: -l.length):
            for frac in ((0.3, 0.7, 0.5, 0.2, 0.8) if n == 2 else (0.5, 0.35, 0.65, 0.2, 0.8)):
                p = l.interpolate(frac, normalized=True)
                s, bx = shield(p.x, p.y, f["nh"])
                if pl.free(bx, pad=0.6):
                    pl.take(bx.buffer(4.0)); shields.append(s); placed += 1
                    if placed >= n: break
            if placed >= n or l.length < 15: break
    body += shields + marks
    in_assam = sorted({f["nh"] for f, _ in drawn}, key=lambda s: (len(s), s))
    return {
        "id": "8.1", "section": "Connectivity", "title": "National highways and great bridges",
        "svg": svg("\n".join(body), "Map of national highways and major bridges in Assam"),
        "stats": stats_match(r"national highway|\bNH[- ]?\d|bridge|setu"),
        "facts": [
            "Since 2010, north–south highways take even numbers and east–west ones odd numbers.",
            "<b>NH 27</b>, the East–West Corridor, runs from Porbandar in Gujarat to <b>Silchar</b>; it enters Assam at Srirampur.",
            "<b>Bhupen Hazarika Setu</b> (Dhola–Sadiya, 2017): 9.15 km over the <b>Lohit</b>. <b>Bogibeel</b> (2018), near Dibrugarh, is rail-cum-road.",
            "<b>Saraighat</b> (1962) was the first bridge over the Brahmaputra. <b>Kolia Bhomora Setu</b> (1987) is at Tezpur; <b>Naranarayan Setu</b> (1998) links Jogighopa and Pancharatna.",
            "Being built: the <b>Dhubri–Phulbari</b> bridge, about 19 km, to link Assam and Meghalaya.",
        ],
        "confuse": [("Naranarayan Setu", "Jogighopa–Pancharatna, rail and road", "Kolia Bhomora Setu", "Tezpur, road"),
                    ("NH 27", "East–West Corridor, to Silchar", "NH 15", "north bank, Baihata Chariali eastward")],
        "pyqs": [pick("ADRE", 2022, "Between which two towns is the Naranarayan Setu"),
                 pick("Assam-Police-SI", 2020, "The Dhola-Sadiya Bridge")],
        "practice": "play.axomrank.com/mapmaster",
        "_nh_list": in_assam,
    }
