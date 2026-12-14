"""Plate 7a.1 · One District One Product."""
import csv
from pathlib import Path
from lib.carto import data, frame, base, graticule, svg, label, district_labels, furniture, Placer
from lib.geo import fmt
from lib.pyq import stats_match, pick
from plates.p0101_districts import NUDGE, CALLOUT as _CALLOUT

CALLOUT = {**_CALLOUT, "Kamrup Metropolitan": (91.6, 25.36, "end")}  # below the MEGHALAYA label on this plate

SRC = Path(__file__).resolve().parents[1] / "data/raw/odop-assam-eodb-2025.csv"
NAME = {"Karimganj": "Sribhumi", "Kamrup (M)": "Kamrup Metropolitan", "Kamrup (R)": "Kamrup", "South Salamara-Mankachar": "South Salmara-Mankachar"}
SHORT = {  # product names as printed on the map; the margin and the CSV keep the official wording
    "Scented and Glutonious Rice": "Scented rice", "Home Furnishing made of Eri, Muga & Assam Silk, etc.": "Silk furnishing",
    "Plates and Bowls made of Arecanut Leaf Sheath": "Areca-leaf plates", "Parboiled Rice, Steam Rice & all Rice products": "Rice products",
    "Orthodox Tea (black) and Green Tea": "Tea", "Handloom Products of Silk & Cotton": "Handloom",
    "Agarwood & Its Derivatives": "Agarwood", "Rice & Rice Products": "Rice products", "Processed cashew nuts": "Cashew",
    "Bell Metal Products": "Bell metal", "Chilly": "Chilli", "Mustard Seeds": "Mustard", "Bhoot Jholokia": "Bhoot jolokia"}
GROUP = [  # (name, fill, test on the primary product)
    ("Rice", "#F1DDB5", lambda p, s: "rice" in p.lower()),
    ("Tea", "#C9DDB0", lambda p, s: "tea" in p.lower()),
    ("Ginger and chillies", "#F2C3AE", lambda p, s: any(w in p.lower() for w in ("ginger", "chil", "jholokia"))),
    ("Fruit and vegetables", "#F4E39A", lambda p, s: any(w in p.lower() for w in ("lemon", "banana", "vegetable"))),
    ("Other farm produce", "#D4DCEB", lambda p, s: s == "Agriculture"),
    ("Crafts, handloom and processed goods", "#E3CFE6", lambda p, s: True)]


def load():
    rows = list(csv.DictReader(SRC.open()))
    for r in rows: r["district"] = NAME.get(r["district"], r["district"])
    return rows


def build():
    fr = frame(); pl = Placer(); ds = data("districts")["features"]; rows = load()
    prim = {r["district"]: r for r in rows if r["category"] == "Primary"}
    sec = [r for r in rows if r["category"] == "Secondary"]
    assert set(prim) == {f["name"] for f in ds}, set(prim) ^ {f["name"] for f in ds}
    fill = {n: next(c for _, c, t in GROUP if t(r["product"], r["sector"])) for n, r in prim.items()}
    body = [base(fr, district_fill=fill), graticule(fr)]
    lp = district_labels(fr)
    for f in ds:
        n = f["name"]; prod = SHORT.get(prim[n]["product"], prim[n]["product"])
        (x, y), _ = lp[n]; dx, dy = NUDGE.get(n, (0, 0)); x += dx; y += dy
        if n in CALLOUT:
            lon, lat, anc = CALLOUT[n]; tx, ty = fr(lon, lat)
            body.append(f'<path d="M{fmt(x)},{fmt(y)}L{fmt(tx)},{fmt(ty - 0.6)}" stroke="#4A3F39" stroke-width="0.18" fill="none"/>'
                        f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="0.35" fill="#4A3F39"/>')
            ox = 0.6 if anc == "start" else -0.6
            body.append(label(tx + ox, ty - 1.0, n.upper().replace("METROPOLITAN", "METRO"), 1.4, anchor=anc, fill="#6F625B", spacing=0.12, halo=None))
            body.append(label(tx + ox, ty + 1.1, prod, 1.75, anchor=anc, weight=700, fill="#4A2A20", halo=None))
            continue
        body.append(label(x, y - 1.0, n.upper().replace("WEST KARBI ANGLONG", "W. KARBI ANGLONG"), 1.35, fill="#6F625B", spacing=0.12, halo=None))
        body.append(label(x, y + 1.15, prod, 1.75, weight=700, fill="#4A2A20", halo=None))
    rows_l = [(lambda X, Y, c=c: f'<rect x="{X - 2.3}" y="{Y - 1.3}" width="4.6" height="2.6" fill="{c}" stroke="#fff" stroke-width="0.3"/>', g)
              for g, c, _ in GROUP]
    body.append(furniture(fr, pl, rows_l, legend_w=56))
    return {
        "id": "7a.1", "section": "Products of Assam", "title": "One District One Product",
        "svg": svg("\n".join(body), "Map of the One District One Product item of each district of Assam"),
        "stats": stats_match(r"one district one product|\bODOP\b", context=r"."),
        "facts": [
            "All <b>35 districts</b> have an ODOP product; the map shows each one's main product.",
            "<b>Ginger:</b> Karbi Anglong, West Karbi Anglong, Dima Hasao. <b>Honey:</b> Baksa, Tamulpur. <b>Banana:</b> Goalpara, Kamrup.",
            "<b>Crafts:</b> Barpeta bell metal, Nagaon pearl, Golaghat agarwood, Kamrup Metropolitan silk furnishing.",
            "Second products include Barpeta mustard, Golaghat orthodox tea and Udalguri eri.",
        ],
        "confuse": [("Dhubri", "chilli", "Jorhat", "bhoot jolokia"),
                    ("Kamrup", "banana", "Kamrup Metropolitan", "silk home furnishing")],
        "pyqs": [pick("APSC-CDPO", 2023, "One District One Product"),
                 pick("APSC-Soil-Conservation-Ranger", 2025, "Which of the following products under the 'One district One product")],
        "practice": "play.axomrank.com/districts",
    }
