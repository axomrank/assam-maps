"""Plate 8.2 · Railways of the North-East."""
from shapely.geometry import LineString
from lib.carto import (data, frame, base, graticule, svg, label, furniture, Placer, pale_districts, river_lines, draw_rivers,
                       NE_BBOX, NE_LABELS, INK, MAROON)
from lib.geo import fmt, simplify
from lib.pyq import stats_match, pick

# Major stations: (OSM name, label). Labels drop "Junction" for "Jn".
MAJOR = ["Guwahati", "Kamakhya Junction", "New Bongaigaon Junction", "Rangiya Junction", "Lumding Junction", "Furkating Junction", "Mariani Junction",
         "Simaluguri Junction", "New Tinsukia Junction", "Dibrugarh", "Ledo", "Murkongselek", "Naharlagun", "Harmuti Junction", "Badarpur Junction",
         ("New Silchar", "Silchar"), "Karimganj Junction", "New Haflong", "Dimapur", "Jiribam", "Bairabi", "Sairang", "Agartala", "Sabroom",
         "Dharmanagar", "Mendipathar", "Dhubri", "New Alipurduar", "Chaparmukh Junction", "Diphu", "Jorhat Town", "Dekargaon", "North Lakhimpur",
         "Tetelia", "Silghat Town"]
CAPITALS = [("Dispur", 91.79, 26.14), ("Itanagar", 93.62, 27.10), ("Kohima", 94.11, 25.67), ("Imphal", 93.94, 24.81), ("Aizawl", 92.72, 23.73),
            ("Agartala", 91.28, 23.83), ("Shillong", 91.88, 25.57)]
BG, MG, BUILD, ABROAD = "#292929", "#6F625B", "#B23A2E", "#B9AFA6"


def short(n): return n.replace(" Junction", " Jn")


def build():
    fr = frame(NE_BBOX); pl = Placer()
    body = [base(fr, district_fill={k: "#F6F0E8" for k in pale_districts()}, district_stroke="#E3D9CE", district_sw=0.15, labels=NE_LABELS, assam_edge=0.7),
            graticule(fr)]
    x, y = fr(92.55, 26.62); body.append(label(x, y, "ASSAM", 3.0, weight=700, fill="#B9A99B", spacing=1.0, halo=None))
    body.append(draw_rivers(river_lines(fr, systems=("main",), tol=0.15), {"main": 0.9}, colours={"main": "#B8D1E6"}))
    rail = data("rail")["features"]
    def paths(f, tol=0.1):
        for l in f["lines"]:
            pts = simplify([fr(*p) for p in l], tol)
            if len(pts) > 1: yield pts, "M" + "L".join(f"{fmt(a)},{fmt(b)}" for a, b in pts)
    for f in rail:
        if not f["india"]:
            for _, d in paths(f): body.append(f'<path d="{d}" fill="none" stroke="{ABROAD}" stroke-width="0.25"/>')
    for f in rail:
        if f["india"] and f["cls"] == "construction":
            for _, d in paths(f): body.append(f'<path d="{d}" fill="none" stroke="{BUILD}" stroke-width="0.45" stroke-dasharray="1.1 0.6"/>')
    for cls, w, col in (("mg", 0.35, MG), ("bg", 0.62, BG)):
        for f in rail:
            if f["india"] and f["cls"] == cls:
                for pts, d in paths(f):
                    body.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linejoin="round"/>')
                    if cls == "bg": body.append(f'<path d="{d}" fill="none" stroke="#fff" stroke-width="0.26" stroke-dasharray="1.2 1.2"/>')
                    pl.block(LineString(pts).buffer(0.32))
    # Bogibeel bridge marker
    st = {s["name"]: s for s in data("stations")["features"]}
    marks, labels = [], []
    for n in MAJOR:
        osm, text = (n, short(n)) if isinstance(n, str) else n
        s = st.get(osm)
        if not s: print("  station not found:", osm); continue
        x, y = fr(*s["xy"]); jn = s["junction"]
        marks.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{0.85 if jn else 0.7}" fill="{"#fff" if jn else INK}" stroke="{INK}" stroke-width="{0.35 if jn else 0.2}"/>')
        pl.block_box(x - 0.9, y - 0.9, x + 0.9, y + 0.9)
        labels.append((x, y, text))
    cap = []
    for n, lon, lat in CAPITALS:
        x, y = fr(lon, lat)
        cap.append(f'<rect x="{fmt(x - 0.95)}" y="{fmt(y - 0.95)}" width="1.9" height="1.9" fill="{MAROON}" stroke="#fff" stroke-width="0.3"/>')
        pl.block_box(x - 1, y - 1, x + 1, y + 1)
    rows = [(lambda X, Y: f'<line x1="{X-2.3}" y1="{Y}" x2="{X+2.3}" y2="{Y}" stroke="{BG}" stroke-width="0.62"/><line x1="{X-2.3}" y1="{Y}" x2="{X+2.3}" y2="{Y}" stroke="#fff" stroke-width="0.26" stroke-dasharray="1.2 1.2"/>', "Broad gauge"),
            (lambda X, Y: f'<line x1="{X-2.3}" y1="{Y}" x2="{X+2.3}" y2="{Y}" stroke="{MG}" stroke-width="0.35"/>', "Metre gauge (as mapped)"),
            (lambda X, Y: f'<line x1="{X-2.3}" y1="{Y}" x2="{X+2.3}" y2="{Y}" stroke="{BUILD}" stroke-width="0.45" stroke-dasharray="1.1 0.6"/>', "New line under construction"),
            (lambda X, Y: f'<line x1="{X-2.3}" y1="{Y}" x2="{X+2.3}" y2="{Y}" stroke="{ABROAD}" stroke-width="0.3"/>', "Railways abroad"),
            (lambda X, Y: f'<circle cx="{X}" cy="{Y}" r="0.85" fill="#fff" stroke="{INK}" stroke-width="0.35"/>', "Junction"),
            (lambda X, Y: f'<circle cx="{X}" cy="{Y}" r="0.7" fill="{INK}"/>', "Major station"),
            (lambda X, Y: f'<rect x="{X-0.95}" y="{Y-0.95}" width="1.9" height="1.9" fill="{MAROON}"/>', "State capital")]
    body.append(furniture(fr, pl, rows, legend_w=42, locator_on=False))
    for n, lon, lat in CAPITALS:
        x, y = fr(lon, lat); cap.append(pl.point(x, y, n, 1.75, r=1.2, weight=700, fill=MAROON, halo="#fff"))
    for x, y, t in labels:
        marks.append(pl.point(x, y, t, 1.45, r=1.1, fill=INK, halo="#fff"))
    body += marks + cap
    return {
        "id": "8.2", "section": "Connectivity", "title": "Railways of the North-East",
        "svg": svg("\n".join(body), "Railway map of North-East India with junctions and state capitals"),
        "stats": stats_match(r"\brail|\btrains?\b|junction|\bNFR\b|frontier railway|vande bharat"),
        "facts": [
            "The <b>Northeast Frontier Railway</b> has its headquarters at <b>Maligaon</b>, Guwahati. Divisions: Katihar, Alipurduar, Rangiya, Lumding, Tinsukia.",
            "Assam's first railway, the <b>Dibru–Sadiya Railway</b>, opened in 1882.",
            "<b>Bogibeel</b> (2018), near Dibrugarh, is India's longest rail-cum-road bridge, about 4.94 km.",
            "Capitals by rail: Guwahati, Agartala (2016), Naharlagun for Itanagar (2014), Sairang for Aizawl (2025). Kohima, Imphal and Shillong lines are being built.",
            "The Barak valley moved to broad gauge when the Lumding–Silchar conversion was finished in 2015.",
        ],
        "confuse": [("Bogibeel Bridge", "rail and road, Brahmaputra, Dibrugarh", "Bhupen Hazarika Setu", "road only, Lohit, Dhola–Sadiya"),
                    ("Naharlagun", "station for Itanagar", "Sairang", "station for Aizawl")],
        "pyqs": [pick("APSC-CCE-Prelims", 2022, "Which one of the following capital cities of the North-Eastern region"),
                 pick("APSC-AE-WRD-Mechanical", 2025, "The Assam Railways and Trading Company")],
        "practice": "play.axomrank.com/mapmaster",
    }
