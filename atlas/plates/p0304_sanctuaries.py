"""Plate 3.4 · Wildlife sanctuaries."""
from lib.carto import svg, frame, furniture, Placer, data, label
from lib.geo import fmt
from lib.pa import shapes, draw, label_area, block, base_layers, sym_patch, NP, WS, NEIGHBOUR
from lib.pyq import stats, pick

WS_INK = "#3E5F35"


def build():
    fr = frame(); pl = Placer()
    body = base_layers(fr, pl)
    nps = shapes(fr, kinds=("np",)); wss = shapes(fr, kinds=("ws",))
    body.append(draw(nps, "#C8D9BC", "#fff", 0.2))
    body.append(draw(wss, WS, WS_INK, 0.25))
    block(pl, nps + wss)
    have = {f["name"] for f, _ in wss}
    pts = [p for p in data("protected")["features"] if p["kind"] == "ws" and p["name"] not in have]
    marks = []
    for p in pts:  # sanctuaries with no mapped boundary yet: a dot
        x, y = fr(*p["xy"])
        marks.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="0.9" fill="{WS}" stroke="{WS_INK}" stroke-width="0.25"/>')
        pl.block_box(x - 1, y - 1, x + 1, y + 1)
    rows = [(sym_patch(WS, WS_INK), "Wildlife sanctuary"),
            (lambda X, Y: f'<circle cx="{X}" cy="{Y}" r="0.9" fill="{WS}" stroke="{WS_INK}" stroke-width="0.25"/>', "Sanctuary, location only"),
            (sym_patch("#C8D9BC", "#fff"), "National park (plate 3.3)"),
            (sym_patch(NEIGHBOUR, "#AEBFA2"), "Protected areas of neighbours")]
    body.append(furniture(fr, pl, rows, legend_w=46))
    body += marks
    for f, g in sorted(wss, key=lambda t: -t[1].area):
        body.append(label_area(pl, g, f["name"], 1.6, WS_INK, weight=600))
    for p in pts:
        x, y = fr(*p["xy"]); body.append(pl.point(x, y, p["name"], 1.6, r=1.3, weight=600, fill=WS_INK, halo="#fff"))
    return {
        "id": "3.4", "section": "Environment", "title": "Wildlife sanctuaries",
        "svg": svg("\n".join(body), "Map of the wildlife sanctuaries of Assam"),
        "stats": stats("Protected areas of Assam"),
        "facts": [
            "<b>Marat Longri</b> (Karbi Anglong) is the largest wildlife sanctuary; <b>Garampani</b>, with its hot springs, is among the smallest.",
            "<b>Pobitora</b> (Morigaon) has the densest population of one-horned rhinos.",
            "<b>Hoollongapar Gibbon</b> (Jorhat): the hoolock gibbon, India's only ape.",
            "<b>Chakrashila</b> (Kokrajhar–Dhubri): golden langur. <b>Bornadi</b> (Udalguri–Baksa): pygmy hog and hispid hare.",
            "<b>Deepor Beel</b> sanctuary in Guwahati is Assam's only Ramsar site.",
            "<b>Pani Dihing</b> (Sivasagar) is a bird sanctuary on the Brahmaputra floodplain.",
        ],
        "confuse": [("Nambor", "Karbi Anglong", "Nambor-Doigrung", "Golaghat"),
                    ("Laokhowa", "Nagaon", "Burachapori", "Sonitpur, across the river")],
        "pyqs": [pick("APSC-CCE-Prelims", 2018, "Which of the following Wildlife Sanctuaries is located in Udalguri"),
                 pick("ADRE", 2022, "Which of the following is true about Pobitora")],
        "practice": "play.axomrank.com/mapmaster",
    }
