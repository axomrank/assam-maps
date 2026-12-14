"""Plate 3.6 · World Heritage Sites, biosphere reserves and the Ramsar site."""
from lib.carto import svg, frame, furniture, Placer, label
from lib.geo import fmt
from lib.pa import shapes, draw, block, base_layers, sym_patch, label_area, NP, WHS, BIO, RAMSAR, NEIGHBOUR
from lib.pyq import stats, pick


def build():
    fr = frame(); pl = Placer()
    body = base_layers(fr, pl)
    nps = shapes(fr, kinds=("np", "ws"))
    pick_ = lambda *ns: [t for t in nps if t[0]["name"] in ns]
    body.append(draw(nps, "#DCE6D3", "#B9CCAB", 0.15))
    whs, bio, ram = pick_("Kaziranga", "Manas"), pick_("Manas", "Dibru-Saikhowa"), pick_("Deepor Beel")
    body.append(''.join(f'<path d="{d}" fill="none" stroke="{BIO}" stroke-width="0.35" stroke-dasharray="0.8 0.5"/>'
                        for d in (__import__("lib.pa", fromlist=["path"]).path(g.buffer(2.2)) for _, g in bio)))
    body.append(draw(whs, WHS, "#7A5A1E", 0.3, opacity=0.85))
    body.append(draw(pick_("Dibru-Saikhowa"), NP, "#fff", 0.2, opacity=0.8))
    body.append(draw(ram, RAMSAR, "#fff", 0.2))
    block(pl, [(f, g.buffer(2.3)) for f, g in bio] + whs + ram)
    x, y = fr(94.87, 26.93)  # Charaideo Moidams
    tri = f'<path d="M{fmt(x)},{fmt(y - 1.8)} L{fmt(x + 1.7)},{fmt(y + 1.2)} L{fmt(x - 1.7)},{fmt(y + 1.2)} Z" fill="{WHS}" stroke="#7A5A1E" stroke-width="0.25"/>'
    pl.block_box(x - 1.8, y - 1.9, x + 1.8, y + 1.3)
    rows = [(sym_patch(WHS, "#7A5A1E"), "World Heritage Site, natural (1985)"),
            (lambda X, Y: f'<path d="M{X},{Y - 1.6} L{X + 1.5},{Y + 1.1} L{X - 1.5},{Y + 1.1} Z" fill="{WHS}"/>', "World Heritage Site, cultural (2024)"),
            (sym_patch("none", BIO, "0.8 0.5", 0.35), "Biosphere reserve (around its core)"),
            (sym_patch(RAMSAR, "#fff"), "Ramsar wetland"),
            (sym_patch("#DCE6D3", "#B9CCAB"), "Other parks and sanctuaries")]
    body.append(furniture(fr, pl, rows, legend_w=52))
    body.append(tri)
    for f, g in whs: body.append(label_area(pl, g, f"{f['name']} · WHS", 2.0, "#7A5A1E", weight=700))
    for f, g in pick_("Dibru-Saikhowa"): body.append(label_area(pl, g.buffer(2.2), "Dibru-Saikhowa · biosphere reserve", 1.8, BIO, weight=700))
    for f, g in ram: body.append(label_area(pl, g, "Deepor Beel · Ramsar", 1.8, RAMSAR, weight=700))
    body.append(pl.point(x, y, "Charaideo Moidams · WHS", 1.9, r=2.2, weight=700, fill="#7A5A1E", halo="#fff"))
    return {
        "id": "3.6", "section": "Environment", "title": "World Heritage Sites, biosphere reserves and the Ramsar site",
        "svg": svg("\n".join(body), "Map of World Heritage Sites, biosphere reserves and the Ramsar site of Assam"),
        "stats": stats("Protected areas of Assam"),
        "facts": [
            "<b>Kaziranga</b> and <b>Manas</b> became natural World Heritage Sites in <b>1985</b>.",
            "Manas was on the list of World Heritage in Danger from 1992 to 2011.",
            "The <b>Charaideo Moidams</b>, burial mounds of the Ahom kings, became a cultural World Heritage Site on <b>26 July 2024</b>.",
            "<b>Biosphere reserves:</b> Manas (1989) and Dibru-Saikhowa (1997). Manas joined UNESCO's world network in 2016.",
            "<b>Deepor Beel</b> (2002) is Assam's only Ramsar site.",
        ],
        "confuse": [("Manas", "WHS, tiger reserve and biosphere reserve", "Dibru-Saikhowa", "biosphere reserve, not a WHS"),
                    ("Charaideo Moidams", "cultural WHS", "Charaideo district", "Ahom first capital")],
        "pyqs": [pick("APSC-CCE-Prelims", 2020, "The two UNESCO World Heritage Sites in Assam"),
                 pick("APSC-AE-WRD-Civil", 2025, "When were Charaideo Maidams declared")],
        "practice": "play.axomrank.com/mapmaster",
    }
