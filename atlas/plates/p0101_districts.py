"""Plate 1.1 · Districts and headquarters."""
from lib.carto import data, frame, base, graticule, svg, label, district_labels, furniture, Placer, INK, MAROON
from lib.geo import fmt
from lib.pyq import stats, pick

# Label nudges in mm for awkward districts, two-line names, and small districts labelled outside with a leader line.
NUDGE = {"Nalbari": (0, 0.4), "Charaideo": (1.5, 2.2), "Sivasagar": (-1.5, 2.8), "Hailakandi": (0, 1.5), "Kamrup": (-3, 2.2), "Sribhumi": (-1.5, 0),
         "Morigaon": (0, -1.5), "Bongaigaon": (0, -1.2), "Biswanath": (0, -1.5), "Darrang": (0, 0.5), "Hojai": (2.4, 2.8), "Nagaon": (0, 2.6),
         "Dhubri": (3.0, -2.4), "Golaghat": (0, -1.3), "Cachar": (0, -2.6), "Baksa": (-3.6, 1.2), "West Karbi Anglong": (0, 1.0)}
TWO_LINE = {"West Karbi Anglong": ("WEST KARBI", "ANGLONG"), "Karbi Anglong": ("KARBI", "ANGLONG"), "Dima Hasao": ("DIMA", "HASAO")}
CALLOUT = {"Tamulpur": (91.72, 27.02, "start"), "Bajali": (91.02, 27.0, "end"), "Kamrup Metropolitan": (91.62, 25.6, "end"),
           "South Salmara-Mankachar": (90.2, 25.45, "start"), "Majuli": (93.62, 27.22, "end")}
HQ_SIDE = {"Guwahati": (-1.0, -1.2, "end"), "Amingaon": (-1.0, 2.2, "end"), "Hatsingimari": (1.1, 2.0, "start"), "Sonari": (-1.0, -1.0, "end"),
           "Garamur": (-1.0, -1.0, "end"), "Hamren": (-1.0, -1.0, "end"), "Silchar": (1.0, 2.2, "start"), "Pathsala": (-1.0, 2.0, "end"),
           "Mushalpur": (1.0, -0.9, "start"), "Hojai": (-1.0, 0.6, "end"), "Nagaon": (1.0, 1.9, "start"), "Morigaon": (-1.0, -0.8, "end")}


def build():
    fr = frame(); ds = data("districts")["features"]; pl = Placer()
    body = [base(fr), graticule(fr)]
    lp = district_labels(fr)
    for f in ds:
        (x, y), _ = lp[f["name"]]; dx, dy = NUDGE.get(f["name"], (0, 0)); x += dx; y += dy
        if f["name"] in CALLOUT:
            lon, lat, anc = CALLOUT[f["name"]]; tx, ty = fr(lon, lat)
            body.append(f'<path d="M{fmt(x)},{fmt(y)}L{fmt(tx)},{fmt(ty - 0.6)}" stroke="#4A3F39" stroke-width="0.18" fill="none"/>'
                        f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="0.35" fill="#4A3F39"/>')
            body.append(label(tx + (0.6 if anc == "start" else -0.6), ty, f["name"].upper().replace("METROPOLITAN", "METRO"), 1.85, anchor=anc, weight=600, fill="#4A3F39", spacing=0.15))
            continue
        lines = TWO_LINE.get(f["name"], (f["name"].upper(),))
        for i, t in enumerate(lines):
            body.append(label(x, y + (i - (len(lines) - 1) / 2) * 2.3, t, 1.85, weight=600, fill="#4A3F39", spacing=0.15))
    for f in ds:
        x, y = fr(*f["hq_xy"]); dx, dy, anc = HQ_SIDE.get(f["hq"], (1.0, -0.8, "start"))
        body.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="0.65" fill="{INK}" stroke="#fff" stroke-width="0.3"/>')
        if f["hq"] != f["name"]:  # HQ named only where it differs from the district
            body.append(label(x + dx, y + dy, f["hq"], 1.6, italic=True, anchor=anc, fill=INK))
    x, y = fr(91.79, 26.14)  # Dispur
    body.append(f'<rect x="{fmt(x - 0.9)}" y="{fmt(y - 0.9)}" width="1.8" height="1.8" fill="{MAROON}" stroke="#fff" stroke-width="0.3" transform="rotate(45 {fmt(x)} {fmt(y)})"/>')
    body.append(label(x + 1.4, y + 2.4, "Dispur (capital)", 1.6, anchor="start", weight=700, fill=MAROON))
    rows = [(lambda X, Y: f'<rect x="{X - 0.9}" y="{Y - 0.9}" width="1.8" height="1.8" fill="{MAROON}" transform="rotate(45 {X} {Y})"/>', "State capital"),
            (lambda X, Y: f'<circle cx="{X}" cy="{Y}" r="0.65" fill="{INK}"/>', "District HQ (named where it differs)"),
            (lambda X, Y: f'<line x1="{X - 2.3}" y1="{Y}" x2="{X + 2.3}" y2="{Y}" stroke="{MAROON}" stroke-width="0.55"/>', "State boundary"),
            (lambda X, Y: f'<rect x="{X - 2.3}" y="{Y - 1.2}" width="4.6" height="2.4" fill="#D9E5C3" stroke="#fff" stroke-width="0.3"/>', "District (colours only separate neighbours)"),
            (lambda X, Y: f'<line x1="{X - 2.3}" y1="{Y}" x2="{X + 2.3}" y2="{Y}" stroke="#8E847B" stroke-width="0.35" stroke-dasharray="1.6 0.5 0.3 0.5"/>', "International boundary")]
    body.append(furniture(fr, pl, rows, legend_w=52))
    big = max(ds, key=lambda f: f["pop2026p"]); small = min(ds, key=lambda f: f["pop2026p"])
    return {
        "id": "1.1", "section": "Administration", "title": "Districts and headquarters",
        "svg": svg("\n".join(body), "Map of the 35 districts of Assam with their headquarters"),
        "stats": stats("Districts, towns and places", "Districts and administrative units"),
        "facts": [
            "Assam has <b>35 districts</b>.",
            "Largest by area: <b>Karbi Anglong</b>. Sixth Schedule hill districts: Karbi Anglong, West Karbi Anglong (KAAC), Dima Hasao (NCHAC).",
            f"Most people (2026 projection): <b>{big['name']}</b>, {big['pop2026p'] / 1e6:.2f} million. Fewest: <b>{small['name']}</b>, {small['pop2026p'] / 1e5:.2f} lakh.",
            "<b>Majuli</b> became India's first river-island district in 2016.",
            "<b>Sribhumi</b> is the new name (2024) of Karimganj district; its HQ town is still Karimganj.",
            "Bodoland Territorial Region (BTR): Kokrajhar, Chirang, Baksa, Udalguri and Tamulpur.",
            "Census 2011 density: lowest Dima Hasao, highest Kamrup Metropolitan (home of the capital, <b>Dispur</b>).",
        ],
        "confuse": [("Kamrup", "HQ Amingaon", "Kamrup Metropolitan", "HQ Guwahati"),
                    ("Karbi Anglong", "HQ Diphu", "West Karbi Anglong", "HQ Hamren"),
                    ("Lakhimpur district", "HQ North Lakhimpur", "Majuli district", "HQ Garamur")],
        "pyqs": [pick("ADRE", 2024, "Which of the following is a hill district"),
                 pick("ADRE", 2024, "Which of the following is not the name of a district")],
        "practice": "play.axomrank.com/districts",
    }
