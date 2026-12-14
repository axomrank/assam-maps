"""Plate 3.3 · National parks and tiger reserves."""
from lib.carto import svg, frame, furniture, Placer
from lib.pa import shapes, draw, label_area, block, base_layers, sym_patch, NP, TIGER, NEIGHBOUR, YEAR_NP
from lib.pyq import stats, pick

TR_PARKS = ("Kaziranga", "Manas", "Nameri", "Orang")


def build():
    fr = frame(); pl = Placer()
    body = base_layers(fr, pl)
    tr = shapes(fr, kinds=("tr",)); nps = shapes(fr, kinds=("np",))
    body.append(draw(tr, "#F3D9CF", TIGER, 0.35, dash="1.2 0.6"))
    body.append(draw(nps, NP, "#fff", 0.2, opacity=0.9))
    body.append(draw([t for t in nps if t[0]["name"] in TR_PARKS], "none", TIGER, 0.55))
    block(pl, nps)
    rows = [(sym_patch(NP, "#fff"), "National park"),
            (sym_patch("none", TIGER, sw=0.55), "Also a tiger reserve (core)"),
            (sym_patch("#F3D9CF", TIGER, "1.2 0.6"), "Manas Tiger Reserve, whole area"),
            (sym_patch(NEIGHBOUR, "#AEBFA2"), "Protected areas of neighbours")]
    body.append(furniture(fr, pl, rows, legend_w=50))
    for f, g in sorted(nps, key=lambda t: -t[1].area):
        y = YEAR_NP.get(f["name"]); t = f["name"] + (f" ({y})" if y else "")
        body.append(label_area(pl, g, t, 1.9, NP, weight=700))
    return {
        "id": "3.3", "section": "Environment", "title": "National parks and tiger reserves",
        "svg": svg("\n".join(body), "Map of the national parks and tiger reserves of Assam"),
        "stats": stats("Protected areas of Assam"),
        "facts": [
            "Assam has <b>8 national parks</b>: Kaziranga, Manas, Nameri, Orang, Dibru-Saikhowa, Dehing Patkai, Raimona and Sikhna Jwhwlao, the newest.",
            "<b>Kaziranga</b> (national park 1974) holds most of the world's one-horned rhinos.",
            "<b>4 tiger reserves:</b> Manas (1973, among Project Tiger's first nine), Nameri (2000), Kaziranga (2006), Orang (2016).",
            "<b>Dehing Patkai</b> and <b>Raimona</b> became national parks in 2021.",
            "<b>Orang</b> (Rajiv Gandhi Orang) on the north bank is called the 'mini Kaziranga'.",
        ],
        "confuse": [("Manas National Park", "the core", "Manas Tiger Reserve", "core plus buffer, far larger"),
                    ("Orang", "north bank, Darrang–Sonitpur", "Nameri", "foothills on the Jia Bharali")],
        "pyqs": [pick("APSC-Forest-Ranger", 2025, "Which of the following are the tiger reserves in Assam"),
                 pick("ADRE", 2022, "Kaziranga National Park does not touch")],
        "practice": "play.axomrank.com/mapmaster",
    }
