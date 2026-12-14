"""Plate 3.2 · National parks, sanctuaries and heritage sites."""
from lib.carto import data, frame, base, graticule, svg, label, legend, furniture, Placer, pale_districts, river_lines, draw_rivers, MAP_W, MAP_H
from lib.geo import fmt
from lib.pyq import stats, pick

NP, WS, TIGER, WHS, BIO, RAMSAR = "#24603A", "#7FAF68", "#CF4A2A", "#B8902F", "#2F7D5B", "#2F6A9E"
SIDE = {  # label placement: (dx, dy, anchor)
    "Kaziranga": (0, -3.6, "middle"), "Manas": (0, -3.6, "middle"), "Nameri": (0, -3.4, "middle"), "Orang": (-2.6, 0.6, "end"),
    "Dibru-Saikhowa": (2.8, -1.2, "start"), "Dehing Patkai": (2.8, 1.4, "start"), "Raimona": (0, -3.2, "middle"), "Sikhna Jwhwlao": (0, 4.4, "middle"),
    "Burachapori": (0, 3.4, "middle"), "Laokhowa": (-2, 1.8, "end"), "Pobitora": (2.2, -0.4, "start"), "Amchang": (2.2, 1.8, "start"),
    "Bherjan-Borajan-Padumoni": (-2, -1.6, "end"), "Pani Dihing": (-2, 0.6, "end"), "Hoollongapar Gibbon": (-2, 0.6, "end"),
    "Sonai Rupai": (0, -2.4, "middle"), "Bornadi": (0, -2.4, "middle"), "Nambor": (2, -0.6, "start"), "Nambor-Doigrung": (2, 1.2, "start"),
    "Garampani": (2, -0.4, "start"), "Charaideo Moidams": (2.4, 0.8, "start"), "Deepor Beel": (-2, 2.2, "end"), "Chakrashila": (0, -2.4, "middle"),
}


def sym(p, x, y):
    k, t = p["kind"], p["tags"]; s = []
    if "bio" in t: s.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="3.3" fill="none" stroke="{BIO}" stroke-width="0.3" stroke-dasharray="0.7 0.5"/>')
    if "whs" in t and k != "whs-c": s.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="2.65" fill="none" stroke="{WHS}" stroke-width="0.7"/>')
    if "tiger" in t: s.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="1.95" fill="none" stroke="{TIGER}" stroke-width="0.45"/>')
    if k == "np": s.append(f'<rect x="{fmt(x - 1.2)}" y="{fmt(y - 1.2)}" width="2.4" height="2.4" fill="{NP}" stroke="#fff" stroke-width="0.3"/>')
    elif k == "ws": s.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="0.95" fill="{WS}" stroke="#fff" stroke-width="0.25"/>')
    elif k == "ramsar": s.append(f'<rect x="{fmt(x - 1)}" y="{fmt(y - 1)}" width="2" height="2" fill="{RAMSAR}" stroke="#fff" stroke-width="0.25" transform="rotate(45 {fmt(x)} {fmt(y)})"/>')
    elif k == "whs-c": s.append(f'<path d="M{fmt(x)},{fmt(y - 1.6)} L{fmt(x + 1.5)},{fmt(y + 1.1)} L{fmt(x - 1.5)},{fmt(y + 1.1)} Z" fill="{WHS}" stroke="#fff" stroke-width="0.25"/>')
    return "".join(s)


def build():
    fr = frame(); pl = Placer()
    body = [base(fr, district_fill=pale_districts(), district_stroke="#D9CFC4", district_sw=0.18), graticule(fr)]
    body.append(draw_rivers(river_lines(fr, systems=("main", "head")), {"main": 1.1, "head": 0.4},
                            colours={"main": "#A9C8E2", "head": "#A9C8E2"}))
    pa = sorted(data("protected")["features"], key=lambda p: p["kind"] == "np")
    for p in pa:
        x, y = fr(*p["xy"]); body.append(sym(p, x, y))
    for p in pa:
        x, y = fr(*p["xy"]); dx, dy, anc = SIDE.get(p["name"], (1.8, 0.6, "start"))
        np_ = p["kind"] == "np"
        body.append(label(x + dx, y + dy, p["name"], 2.0 if np_ else 1.6, anchor=anc, weight=700 if np_ else None,
                          fill=NP if np_ else "#3E5F35" if p["kind"] == "ws" else "#6B4E12" if p["kind"] == "whs-c" else RAMSAR))
    rows = [(lambda X, Y: f'<rect x="{X - 1.2}" y="{Y - 1.2}" width="2.4" height="2.4" fill="{NP}"/>', "National park"),
            (lambda X, Y: f'<circle cx="{X}" cy="{Y}" r="0.95" fill="{WS}"/>', "Wildlife sanctuary"),
            (lambda X, Y: f'<circle cx="{X}" cy="{Y}" r="1.95" fill="none" stroke="{TIGER}" stroke-width="0.45"/>', "Tiger reserve"),
            (lambda X, Y: f'<circle cx="{X}" cy="{Y}" r="2.2" fill="none" stroke="{WHS}" stroke-width="0.7"/>', "World Heritage Site (natural)"),
            (lambda X, Y: f'<path d="M{X},{Y - 1.6} L{X + 1.5},{Y + 1.1} L{X - 1.5},{Y + 1.1} Z" fill="{WHS}"/>', "World Heritage Site (cultural)"),
            (lambda X, Y: f'<circle cx="{X}" cy="{Y}" r="2.4" fill="none" stroke="{BIO}" stroke-width="0.3" stroke-dasharray="0.7 0.5"/>', "Biosphere reserve"),
            (lambda X, Y: f'<rect x="{X - 1}" y="{Y - 1}" width="2" height="2" fill="{RAMSAR}" transform="rotate(45 {X} {Y})"/>', "Ramsar site")]
    body.append(furniture(fr, pl, rows, legend_w=46))
    n_np = sum(p["kind"] == "np" for p in pa); n_ws = sum(p["kind"] == "ws" for p in pa)
    return {
        "id": "3.2", "section": "Environment", "title": "National parks, sanctuaries and heritage sites",
        "svg": svg("\n".join(body), "Map of national parks, wildlife sanctuaries and World Heritage Sites of Assam"),
        "stats": stats("Protected areas of Assam"),
        "facts": [
            f"<b>{n_np} national parks</b> are shown. Kaziranga (1974) is the oldest; Sikhna Jwhwlao is the newest.",
            "<b>World Heritage Sites:</b> Kaziranga and Manas (natural, 1985); Charaideo Moidams (cultural, 2024).",
            "<b>Tiger reserves:</b> Kaziranga, Manas, Nameri and Orang.",
            "<b>Biosphere reserves:</b> Manas and Dibru-Saikhowa.",
            "<b>Orang</b> is the smallest national park; <b>Marat Longri</b> is the largest wildlife sanctuary.",
            "<b>Dehing Patkai</b> is called the 'Amazon of Assam'; <b>Dibru-Saikhowa</b> has feral horses.",
            "<b>Raimona</b> has the Sankosh river on its west and Bhutan on its north.",
            "Hoollongapar: hoolock gibbon. Chakrashila: golden langur. Bornadi: pygmy hog.",
        ],
        "confuse": [
            ("Orang", "north bank, Darrang–Sonitpur", "Nameri", "foothills on the Jia Bharali"),
            ("Dibru-Saikhowa", "NP and biosphere reserve", "Dehing Patkai", "rainforest NP, 2021"),
        ],
        "pyqs": [pick("APSC-Assistant-Research-Officer", 2022, "Which of the following two forests"),
                 pick("APSC-JE-WRD-Civil", 2025, "A region of Assam is regarded as Amazon")],
        "practice": "play.axomrank.com/mapmaster",
    }
