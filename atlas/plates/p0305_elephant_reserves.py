"""Plate 3.5 · Elephant reserves."""
from lib.carto import svg, frame, furniture, Placer, label
from lib.geo import fmt
from lib.pa import shapes, draw, block, base_layers, sym_patch, NP, WS, TIGER, ELE, NEIGHBOUR
from lib.pyq import stats_match, pick

# General location of each reserve (the forests at its heart), not a boundary.
ER = [("Chirang-Ripu", 90.38, 26.66), ("Sonitpur", 92.75, 26.86), ("Kaziranga-Karbi Anglong", 93.45, 26.3),
      ("Dhansiri-Lungding", 93.35, 25.72), ("Dihing-Patkai", 95.55, 27.22)]


def build():
    fr = frame(); pl = Placer()
    body = base_layers(fr, pl)
    tr = shapes(fr, kinds=("tr",)); pas = shapes(fr, kinds=("np", "ws"))
    body.append(draw(tr, "none", TIGER, 0.3, dash="1.2 0.6"))
    body.append(draw(pas, "#C8D9BC", "#9DB58E", 0.15))
    block(pl, pas)
    marks = []
    for i, (n, lon, lat) in enumerate(ER, 1):
        x, y = fr(lon, lat)
        marks.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="6" fill="{ELE}" fill-opacity="0.13" stroke="{ELE}" stroke-width="0.3" stroke-dasharray="0.9 0.5"/>'
                     f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="1.6" fill="{ELE}"/>' + label(x, y + 0.65, str(i), 1.8, weight=700, fill="#fff", halo=None))
        pl.block_box(x - 1.7, y - 1.7, x + 1.7, y + 1.7)
    rows = [(lambda X, Y: f'<circle cx="{X}" cy="{Y}" r="1.6" fill="{ELE}"/>', "Elephant reserve, general location"),
            (sym_patch("#C8D9BC", "#9DB58E"), "National park or sanctuary"),
            (sym_patch("none", TIGER, "1.2 0.6"), "Manas Tiger Reserve"),
            (sym_patch(NEIGHBOUR, "#AEBFA2"), "Protected areas of neighbours")]
    body.append(furniture(fr, pl, rows, legend_w=50))
    body += marks
    for i, (n, lon, lat) in enumerate(ER, 1):
        x, y = fr(lon, lat); body.append(pl.point(x, y, f"{n} ER", 1.9, r=2.4, weight=700, fill=ELE, halo="#fff"))
    return {
        "id": "3.5", "section": "Environment", "title": "Elephant reserves",
        "svg": svg("\n".join(body), "Map of the elephant reserves of Assam"),
        "stats": stats_match(r"elephant"),
        "facts": [
            "Assam has <b>5 elephant reserves</b> under Project Elephant (1992).",
            "1 <b>Chirang-Ripu</b>, 2 <b>Sonitpur</b>, 3 <b>Kaziranga-Karbi Anglong</b>, 4 <b>Dhansiri-Lungding</b>, 5 <b>Dihing-Patkai</b>.",
            "<b>Chirang-Ripu</b> joins the Manas Tiger Reserve to the forests of Bhutan.",
            "<b>Kaziranga-Karbi Anglong</b> links the Kaziranga grasslands with the Karbi hills; elephants cross NH 715 between them.",
            "Assam has India's second-largest wild elephant population, after Karnataka.",
            "A reserve is a landscape of forests and corridors, not a single park; the markers show where each one lies.",
        ],
        "confuse": [("Dihing-Patkai ER", "elephant reserve, Upper Assam", "Dehing Patkai NP", "national park inside it"),
                    ("Sonitpur ER", "north bank", "Dhansiri-Lungding ER", "south, Karbi–Dima Hasao")],
        "pyqs": [pick("APSC-Forest-Ranger", 2025, "How many elephant reserves are officially notified"),
                 pick("APSC-Forest-Ranger", 2025, "Which elephant reserve in Assam is linked to Manas")],
        "practice": "play.axomrank.com/mapmaster",
    }
