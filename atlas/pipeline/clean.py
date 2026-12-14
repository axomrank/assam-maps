#!/usr/bin/env python3
"""Clean the source layers into atlas/data/clean/. Run: python3 atlas/pipeline/clean.py

Every output carries a `meta.sources` list; plates print those in their footers.
"""
import json, sys
from pathlib import Path

ATLAS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ATLAS))
from lib.geo import load, polygons, lines, project, ring_area  # noqa: E402

RAW, OUT = ATLAS / "data/raw", ATLAS / "data/clean"
EXT = RAW / "external"  # snapshots of inputs that live outside this folder, so the atlas builds on its own
MAPS = ATLAS.parent if (ATLAS.parent / "data/admin-layers").exists() else RAW / "assam-maps"
APP = ATLAS.parents[1] / "axomrank-app/content"
PAPER_CTX = EXT / "ne_context.geojson"
OUT.mkdir(parents=True, exist_ok=True)

# ---------------- districts ----------------
# 35 districts. Names follow the Statistical Handbook of Assam 2025 (Karimganj -> Sribhumi, 2024).
FIX = {"Kamrup  Metropolitan": "Kamrup Metropolitan", "South Salmara- Mankachar": "South Salmara-Mankachar",
       "West Karbi  Anglong": "West Karbi Anglong", "Shivsagar": "Sivasagar", "Karimganj": "Sribhumi"}
HQ = {"Bajali": "Pathsala", "Baksa": "Mushalpur", "Barpeta": "Barpeta", "Biswanath": "Biswanath Chariali", "Bongaigaon": "Bongaigaon",
      "Cachar": "Silchar", "Charaideo": "Sonari", "Chirang": "Kajalgaon", "Darrang": "Mangaldai", "Dhemaji": "Dhemaji", "Dhubri": "Dhubri",
      "Dibrugarh": "Dibrugarh", "Dima Hasao": "Haflong", "Goalpara": "Goalpara", "Golaghat": "Golaghat", "Hailakandi": "Hailakandi",
      "Hojai": "Hojai", "Jorhat": "Jorhat", "Kamrup Metropolitan": "Guwahati", "Kamrup": "Amingaon", "Karbi Anglong": "Diphu",
      "Sribhumi": "Karimganj", "Kokrajhar": "Kokrajhar", "Lakhimpur": "North Lakhimpur", "Majuli": "Garamur", "Morigaon": "Morigaon",
      "Nagaon": "Nagaon", "Nalbari": "Nalbari", "Sivasagar": "Sivasagar", "Sonitpur": "Tezpur", "South Salmara-Mankachar": "Hatsingimari",
      "Tamulpur": "Tamulpur", "Tinsukia": "Tinsukia", "Udalguri": "Udalguri", "West Karbi Anglong": "Hamren"}
# HQ points missing from or wrong in the Census HQ layer; approximate, to be checked against Survey of India.
HQ_XY = {"Bajali": (91.18, 26.50), "Tamulpur": (91.58, 26.65), "Kamrup": (91.676, 26.187)}
BTR = {"Kokrajhar", "Chirang", "Baksa", "Udalguri", "Tamulpur"}
SIXTH = {"Karbi Anglong": "KAAC", "West Karbi Anglong": "KAAC", "Dima Hasao": "NCHAC"}
HB_NAME = {"Kamrup Metro": "Kamrup Metropolitan"}

hq_layer = {}
for f in load(MAPS / "data/admin-layers/district-headquarters.geojson"):
    p = f["properties"]; n = {"Karimganj": "Sribhumi", "South Salmara Mancachar": "South Salmara-Mankachar"}.get(p["DTNAME"], p["DTNAME"])
    hq_layer[n] = {"xy": f["geometry"]["coordinates"][:2], "census2011": p["DTCODE11"], "lgd": p["Dist_LGD"]}

hb = json.loads((RAW / "statistical-handbook-2025-districts.json").read_text())
hb_d = {HB_NAME.get(d["name"], d["name"]): d for d in hb["districts"]}

feats = []
for f in load(MAPS / "data/admin-layers/districts-35.geojson"):
    n = FIX.get(f["properties"]["name"], f["properties"]["name"])
    rings = [[(round(x, 5), round(y, 5)) for x, y, *_ in r] for poly in polygons(f["geometry"]) for r in poly[:1]]
    area = sum(abs(ring_area([project(*p) for p in r])) for r in rings) / 1e6
    h = hq_layer.get(n, {}); d = hb_d.get(n, {})
    feats.append({"name": n, "hq": HQ[n], "hq_xy": HQ_XY.get(n, h.get("xy")), "hq_approx": n in HQ_XY,
                  "census2011": h.get("census2011"), "lgd": h.get("lgd"),
                  "council": "BTR" if n in BTR else SIXTH.get(n, ""),
                  "area_km2_map": round(area), "pop2011": d.get("population", {}).get("2011_current_boundaries"),
                  "pop2026p": d.get("population", {}).get("2026_projected"), "rings": rings})
assert len(feats) == 35, len(feats)
assert all(f["hq_xy"] for f in feats), [f["name"] for f in feats if not f["hq_xy"]]
missing = sorted(set(HQ) - {f["name"] for f in feats}) + sorted(n for n in HQ if n not in hb_d)
assert not missing, missing
(OUT / "districts.json").write_text(json.dumps({"meta": {"sources": [
    "District boundaries: axomrank/assam-maps districts-35 (traced from KMZ; generalised)",
    "HQ points: Census of India 2011 HQ layer, three added by AxomRank (approximate)",
    "Population: Statistical Handbook of Assam 2025, DES Assam (Census 2011 regrouped; 2026 projected)"]},
    "features": sorted(feats, key=lambda f: f["name"])}, ensure_ascii=False))

# ---------------- state outline ----------------
st = load(MAPS / "data/admin-layers/state-boundary.geojson")[0]
(OUT / "state.json").write_text(json.dumps({"meta": {"sources": ["State outline: Census of India 2011 (via axomrank/assam-maps)"]},
    "rings": [[(round(x, 5), round(y, 5)) for x, y, *_ in r] for poly in polygons(st["geometry"]) for r in poly[:1]]}))

# ---------------- context (neighbouring states and countries) ----------------
ctx = []
for f in load(PAPER_CTX):
    p = f["properties"]
    if p["name"] == "Assam": continue
    ctx.append({"name": p["name"], "admin": p.get("admin", ""),
                "rings": [[(round(x, 4), round(y, 4)) for x, y, *_ in r] for poly in polygons(f["geometry"]) for r in poly[:1]]})
(OUT / "context.json").write_text(json.dumps({"meta": {"sources": ["Neighbouring areas: generalised context outlines (Natural Earth admin-1 style); not an authoritative boundary"]},
    "features": ctx}, ensure_ascii=False))

# ---------------- rivers ----------------
RIVER_NAME = {"SonKosh\xa0": "Sankosh", "Teok River": "Teok", "Pachoni River": "Pachoni", "Puthimari/ Bornadi": "Puthimari",
              "Dhansiri(S)/Doyang": "Dhansiri (South)", "Dhansiri": "Dhansiri (North)", "Jiyadhol/Kumotiya/Sampara": "Jiadhal",
              "Jaji/Jhanji": "Jhanji", "Bhogdoi/Disoi": "Bhogdoi", "Dudhnoi/Mornoi": "Dudhnoi", "Dehing": "Burhi Dihing",
              "Bharali": "Jia Bharali", "Ronganodi": "Ranganadi", "Kapili": "Kopili", "Gai Nodi": "Gai", "Semen": "Simen",
              "Siang": "Siang (Dihang)", "Dikhou": "Dikhow", "Pagladia": "Pagladiya"}
HEAD = {"Siang (Dihang)", "Dibang", "Lohit"}
BANK_FIX = {"Burhi Dihing": "south", "Dudhnoi": "south", "Krishnai": "south"}  # where the latitude test fails (east end, Dhubri bend)
rv = []
src = load(EXT / "rivers-refineries.geojson")
for f in src:
    p = f["properties"]; n = p.get("name", "")
    if not p.get("folder_path", "").endswith("Assam Rivers") or n.startswith("Line ") or n == "Dihang": continue
    rv.append({"name": RIVER_NAME.get(n, n).strip(), "coords": [(round(x, 5), round(y, 5)) for x, y, *_ in f["geometry"]["coordinates"]]})
# bank: compare each tributary's mean latitude with the Brahmaputra's latitude at the same longitude
br = sorted(next(r for r in rv if r["name"] == "Brahmaputra")["coords"])
def br_lat(lon):
    for (x1, y1), (x2, y2) in zip(br, br[1:]):
        if x1 <= lon <= x2: return y1 + (y2 - y1) * (lon - x1) / ((x2 - x1) or 1e-9)
for r in rv:
    if r["name"] == "Brahmaputra": r["bank"] = "main"; continue
    if r["name"] in HEAD: r["bank"] = "head"; continue
    c = r["coords"]; mlon = sum(p[0] for p in c) / len(c); mlat = sum(p[1] for p in c) / len(c)
    b = br_lat(mlon); r["bank"] = "head" if b is None else ("north" if mlat > b else "south")
    r["bank"] = BANK_FIX.get(r["name"], r["bank"])
(OUT / "rivers.json").write_text(json.dumps({"meta": {"sources": ["Rivers: axomrank/assam-maps 'Dist + Rivers' KMZ (traced; generalised). Barak system not yet included."]},
    "features": rv}, ensure_ascii=False))
for r in sorted(rv, key=lambda r: (r["bank"], r["name"])): print(f"{r['bank']:6} {r['name']}")

# ---------------- protected areas ----------------
ent = json.loads((EXT / "entities-protected.json").read_text())
PA = {  # entity id: (kind, extra tags, note)
    "kaziranga": ("np", ["tiger", "whs"], "One-horned rhino · NP 1974 · World Heritage 1985"),
    "ag-manas-site": ("np", ["tiger", "whs", "bio"], "NP 1990 · World Heritage 1985 · biosphere reserve"),
    "ag-nameri": ("np", ["tiger"], "NP 1998 · tiger reserve"), "ag-orang": ("np", ["tiger"], "NP 1999 · smallest NP of Assam"),
    "ag-dibru": ("np", ["bio"], "NP 1999 · biosphere reserve"), "ag-dehing": ("np", [], "NP 2021 · rainforest"),
    "ag-raimona": ("np", [], "NP 2021 · Kokrajhar"), "ag-sikhna": ("np", [], "Newest NP · Chirang"),
    "ag-hollongapar": ("ws", [], "Hoolock gibbon"), "ag-garampani": ("ws", [], "Hot springs"), "ag-burachapori": ("ws", [], ""),
    "ag-bornadi": ("ws", [], "Pygmy hog, hispid hare"), "ag-sonairupai": ("ws", [], ""), "ag-pobitora": ("ws", [], "Rhino, Morigaon"),
    "ag-panidihing": ("ws", [], "Bird sanctuary"), "ag-bherjan": ("ws", [], ""), "ag-nambor": ("ws", [], ""), "ag-eastka": ("ws", [], ""),
    "ag-laokhowa": ("ws", [], ""), "ag-chakrashila": ("ws", [], "Golden langur"), "ag-maratlongri": ("ws", [], "Largest WLS of Assam"),
    "ag-namdoi": ("ws", [], ""), "ag-borail": ("ws", [], ""), "ag-amchang": ("ws", [], ""),
    "ag-deepor-beel": ("ramsar", [], "Ramsar site 2002"), "ag-charaideo": ("whs-c", ["whs"], "Ahom moidams · World Heritage 2024"),
}
NAME = {"ag-manas-site": "Manas", "ag-dibru": "Dibru-Saikhowa", "ag-maratlongri": "Marat Longri", "ag-namdoi": "Nambor-Doigrung",
        "ag-bherjan": "Bherjan-Borajan-Padumoni", "ag-hollongapar": "Hoollongapar Gibbon", "ag-charaideo": "Charaideo Moidams"}
pa = []
for k, (kind, tags, note) in PA.items():
    e = ent[k]; lat, lon = e["geo"]
    pa.append({"id": k, "name": NAME.get(k, e["name"]["en"]), "as": e["name"].get("as", ""), "kind": kind, "tags": tags,
               "note": note, "xy": (lon, lat)})
(OUT / "protected.json").write_text(json.dumps({"meta": {"sources": ["Protected areas: AxomRank app content (entities.json), approximate centres; notified boundaries to follow"]},
    "features": pa}, ensure_ascii=False))
print("ok:", len(feats), "districts,", len(rv), "rivers,", len(pa), "protected areas,", len(ctx), "context areas")
