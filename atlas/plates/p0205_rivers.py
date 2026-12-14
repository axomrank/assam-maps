"""Plate 2.5 · Rivers of Assam: the Brahmaputra and Barak systems."""
from lib.carto import (frame, base, graticule, svg, label, furniture, Placer, pale_districts, river_lines, draw_rivers, label_rivers, block_rivers,
                       RIVER_COL, INK)
from lib.geo import fmt
from shapely.geometry import LineString
from lib.pyq import stats, pick

WIDTH = {"main": 1.5, "head": 0.6, "north": 0.38, "south": 0.38, "barak": 0.38,
         "Subansiri": 0.6, "Jia Bharali": 0.55, "Manas": 0.55, "Burhi Dihing": 0.55, "Kopili": 0.55, "Dhansiri (South)": 0.5, "Barak": 0.85}
TOWNS = [("Sadiya", 95.67, 27.83), ("Dhubri", 89.98, 26.02), ("Guwahati", 91.75, 26.18), ("Tezpur", 92.79, 26.65), ("Dibrugarh", 94.91, 27.47),
         ("Silchar", 92.78, 24.83), ("Silghat", 92.93, 26.61), ("Jorhat", 94.21, 26.76)]


def build():
    fr = frame(); pl = Placer()
    body = [base(fr, district_fill=pale_districts(), district_stroke="#D9CFC4", district_sw=0.18), graticule(fr)]
    rl = river_lines(fr)
    body.append(draw_rivers(rl, WIDTH, casing=True))
    block_rivers(pl, rl, WIDTH)
    rows = [(lambda X, Y, k=k, w=w: f'<line x1="{X - 2.3}" y1="{Y}" x2="{X + 2.3}" y2="{Y}" stroke="{RIVER_COL[k]}" stroke-width="{w}" stroke-linecap="round"/>', t)
            for k, t, w in [("main", "Brahmaputra (Siang/Dihang upstream)", 1.4), ("head", "Headstreams: Dibang, Lohit", 0.6),
                            ("north", "North-bank tributaries", 0.5), ("south", "South-bank tributaries", 0.5), ("barak", "Barak system", 0.5)]]
    rows.append((lambda X, Y: f'<circle cx="{X}" cy="{Y}" r="0.55" fill="{INK}"/>', "Town"))
    body.append(furniture(fr, pl, rows, legend_w=50))
    marks = []
    x, y = fr(91.65, 26.12)  # Deepor Beel
    marks.append(f'<ellipse cx="{fmt(x)}" cy="{fmt(y)}" rx="1.0" ry="0.55" fill="#7FB0D6" stroke="#1F5C99" stroke-width="0.12"/>')
    pl.block_box(x - 1.1, y - 0.6, x + 1.1, y + 0.6); beel = (x, y)
    for t, lon, lat in TOWNS:
        x, y = fr(lon, lat)
        marks.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="0.55" fill="{INK}" stroke="#fff" stroke-width="0.25"/>')
        pl.block_box(x - 0.6, y - 0.6, x + 0.6, y + 0.6)
    for t, lon, lat in TOWNS:
        x, y = fr(lon, lat); marks.append(pl.point(x, y, t, 1.55, r=0.9, fill=INK, halo="#fff"))
    names = (("BRAHMAPUTRA", tuple(i / 100 for i in range(50, 84, 2)) + tuple(i / 100 for i in range(48, 30, -2))),
             ("SIANG (DIHANG)", tuple(i / 200 for i in range(2, 40)), 1.6, 2.5))
    body.append(label_rivers(pl, rl, WIDTH, size=1.3, main_names=names))
    marks.append(pl.point(*beel, "Deepor Beel", 1.3, r=1.2, italic=True, fill="#1F5C99", halo=None))
    x, y = fr(94.12, 26.94)  # Majuli is too narrow to hold its name: leader line to the first free spot
    for lon, lat, anc in ((93.72, 27.0, "end"), (94.55, 27.12, "start"), (94.45, 26.78, "start"), (93.86, 27.0, "end"), (93.9, 26.78, "end"), (94.3, 27.25, "start")):
        tx, ty = fr(lon, lat); bx = pl.text_box(tx, ty, "MAJULI", 1.45, anc, spacing=0.3)
        if pl.free(bx) and not LineString([(x, y), (tx, ty)]).buffer(0.1).intersection(LineString([(x, y), (tx, ty)]).buffer(0.1)).is_empty:
            pl.take(bx); break
    marks.append(f'<path d="M{fmt(x)},{fmt(y)}L{fmt(tx)},{fmt(ty)}" stroke="#6F625B" stroke-width="0.15"/><circle cx="{fmt(x)}" cy="{fmt(y)}" r="0.3" fill="#6F625B"/>')
    marks.append(label(tx + (0.4 if anc == "start" else -0.4), ty + 0.5, "MAJULI", 1.45, anchor=anc, weight=700, fill="#6F625B", spacing=0.3, halo=None))
    body += marks
    return {
        "id": "2.5", "section": "Physical", "title": "Rivers of Assam: the Brahmaputra and Barak systems",
        "svg": svg("\n".join(body), "Map of the Brahmaputra and Barak river systems in Assam"),
        "stats": stats("Rivers and wetlands of Assam"),
        "facts": [
            "The Brahmaputra is formed near <b>Sadiya</b> where the <b>Siang (Dihang)</b> meets the <b>Dibang</b> and the <b>Lohit</b>.",
            "Its names: <b>Yarlung Tsangpo</b> in Tibet, <b>Siang/Dihang</b> in Arunachal Pradesh, <b>Jamuna</b> in Bangladesh.",
            "North bank, from the Himalaya: Subansiri, Jia Bharali, Manas, Pagladiya, Beki. South bank: Burhi Dihing, Disang, Dhansiri (South), Kopili.",
            "<b>Subansiri</b> is the largest tributary. The <b>Jia Bharali</b> is called the Kameng in Arunachal Pradesh.",
            "The <b>Barak</b> rises in the Manipur hills, drains Cachar, Hailakandi and Sribhumi, and splits into the Surma and Kushiyara in Bangladesh.",
        ],
        "confuse": [("Dhansiri (North)", "from Bhutan, Udalguri", "Dhansiri (South)", "from Nagaland, Golaghat"),
                    ("Siang / Dihang", "main stream, enters India", "Burhi Dihing", "south-bank tributary")],
        "pyqs": [pick("Assam-Police-SI", 2020, "By which name does the Brahmaputra"),
                 pick("APSC-AE-WRD-Mechanical", 2025, "Which waterbody of Assam is believed")],
        "practice": "play.axomrank.com/mapmaster",
    }
