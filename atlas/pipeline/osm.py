#!/usr/bin/env python3
"""OpenStreetMap layers and a gap-free context. Needs shapely: run with atlas/.venv/bin/python.

  atlas/.venv/bin/python atlas/pipeline/osm.py

Inputs: data/raw/osm/*.json (Overpass downloads, © OpenStreetMap contributors, ODbL) and data/clean/{districts,context}.json
Outputs: data/clean/{context,rivers,rail,stations,nh,bridges}.json
"""
import glob, json, math, re, sys
from pathlib import Path
from shapely.geometry import LineString, MultiLineString, Polygon, Point, box, shape, mapping
from shapely.ops import linemerge, unary_union

ATLAS = Path(__file__).resolve().parents[1]
RAW, CLEAN = ATLAS / "data/raw/osm", ATLAS / "data/clean"
OSM_CREDIT = "© OpenStreetMap contributors (ODbL)"


def dump(name, obj): (CLEAN / f"{name}.json").write_text(json.dumps(obj, ensure_ascii=False, separators=(",", ":")))
def rnd(coords, n=4): return [(round(x, n), round(y, n)) for x, y in coords]
def merge(ls):
    u = unary_union(ls)
    return u if isinstance(u, LineString) else linemerge(u)


def lines_of(g):
    if g.is_empty: return []
    if isinstance(g, LineString): return [g]
    if isinstance(g, MultiLineString): return list(g.geoms)
    return [x for p in getattr(g, "geoms", []) for x in lines_of(p)]


# ---------------- Assam and a context with no gaps ----------------
dist = json.loads((CLEAN / "districts.json").read_text())["features"]
assam = unary_union([Polygon(r).buffer(0) for f in dist for r in f["rings"]]).buffer(0.0005).buffer(-0.0005)
ctx_src = json.loads((CLEAN / "context.json").read_text())
ctx = [(f, unary_union([Polygon(r).buffer(0) for r in f["rings"] if len(r) > 3])) for f in ctx_src["features"]]
frame = box(87.5, 20.5, 98.5, 31.0)
gap = frame.difference(assam).difference(unary_union([g for _, g in ctx]))
parts = list(getattr(gap, "geoms", [gap]))
assign = {i: [] for i in range(len(ctx))}
filled = 0
for g in parts:
    if g.area > 0.6 or g.area < 1e-7: continue          # big holes are outside the data; ignore specks
    ring = g.buffer(0.02)
    best = max(range(len(ctx)), key=lambda i: ring.intersection(ctx[i][1]).area)
    if ring.intersection(ctx[best][1]).area > 0: assign[best].append(g); filled += 1
out = []
for i, (f, g) in enumerate(ctx):
    g2 = unary_union([g] + assign[i]).buffer(0.003).buffer(-0.003)
    polys = list(getattr(g2, "geoms", [g2]))
    out.append({"name": f["name"], "admin": f["admin"], "rings": [rnd(p.exterior.coords) for p in polys if p.area > 1e-6]})
india = unary_union([g for f, g in ctx if f["admin"] == "India"] + [assam]).buffer(0.01)
dump("context", {"meta": ctx_src["meta"], "features": out})
print(f"context: {filled} gap pieces closed against Assam")

# ---------------- rivers ----------------
riv = json.loads((RAW / "rivers.json").read_text())["elements"]
by_name = {}
for w in riv:
    for n in {w["tags"].get("name:en"), w["tags"].get("name")} - {None}:
        by_name.setdefault(n, []).append([(p["lon"], p["lat"]) for p in w["geometry"]])
# display name: (OSM names, system, lon filter)
RIVERS = {
    "Dibang": (["Dibang River"], "head", None), "Lohit": (["Lohit River", "Lohit"], "head", None),
    "Subansiri": (["Subansiri River", "Subansiri"], "north", None), "Ranganadi": (["Panyor River", "Ranga Nadi", "Ranganadi"], "north", None),
    "Dikrong": (["Dikrong River"], "north", None), "Jia Bharali": (["Kameng River"], "north", None), "Gabharu": (["Gabharu Nadi"], "north", None),
    "Dhansiri (North)": (["Dhansiri"], "north", None), "Puthimari": (["Puthimari"], "north", None), "Pagladiya": (["Pagladia"], "north", None),
    "Manas": (["Manas River", "Drangme Chhu"], "north", None), "Beki": (["Beki"], "north", None), "Aie": (["Aai"], "north", None),
    "Champamati": (["Champamati"], "north", None), "Gaurang": (["Gouranga"], "north", None), "Sankosh": (["Sankosh River"], "north", None),
    "Gangadhar": (["Gangadhar"], "north", None), "Simen": (["Simen River"], "north", None), "Kurung": (["Kurung River"], "north", None),
    "Burhi Dihing": (["Burhi Dihing"], "south", None), "Noa Dihing": (["Noa Dihing", "Noa Dihing River", "Diyun;Dihing;Dehing;Noa Dehing"], "south", None),
    "Disang": (["Disang River"], "south", None), "Dikhow": (["DIKHOW NODI"], "south", None), "Jhanji": (["Jhanji-Melak", "Melak-Jhanji"], "south", None),
    "Bhogdoi": (["Bhogdoi River", "Tzurang-Bhogdoi", "Bhogdoi-Tsurang"], "south", None), "Dhansiri (South)": (["Dhansiri River", "Mora Dhansiri"], "south", None),
    "Doyang": (["Doyang"], "south", None), "Diyung": (["Diyung River", "Diyung"], "south", None), "Kopili": (["Kopili", "Kopili River"], "south", None),
    "Jamuna (Karbi)": (["Jamuna River"], "south", (92.0, 99)), "Kolong": (["Kolong"], "south", None), "Digaru": (["Digaru", "Digaru River"], "south", None),
    "Kulsi": (["Kulsi"], "south", None), "Krishnai": (["Krishnai River"], "south", None), "Dudhnoi": (["Dudhnoi"], "south", None),
    "Jinjiram": (["Jinjiram River"], "south", None), "Tirap": (["Tirap River"], "south", None),
    "Barak": (["Barak River"], "barak", (92.0, 99)), "Jiri": (["Jiri River", "Jiri Gang"], "barak", None), "Sonai": (["Sonai River"], "barak", (92.3, 99)),
    "Dhaleswari": (["Dhaleswari River", "Dhaleswar River", "Tlawng"], "barak", (92.2, 99)), "Longai": (["Longai", "Longai River"], "barak", None),
    "Singla": (["Singla", "Singla Nadi"], "barak", None), "Kushiyara": (["Kushiyara River"], "barak", None), "Surma": (["Surma River"], "barak", None),
    "Makru": (["Makru River"], "barak", None), "Irang": (["Irang River"], "barak", None), "Tuivai": (["Tuivai"], "barak", None),
}
feats = []
for disp, (names, system, lonf) in RIVERS.items():
    segs = [s for n in names for s in by_name.get(n, [])]
    if lonf: segs = [s for s in segs if lonf[0] <= sum(p[0] for p in s) / len(s) <= lonf[1]]
    if not segs: print("  no OSM ways for", disp); continue
    merged = linemerge(MultiLineString(segs)).simplify(0.0015)
    feats.append({"name": disp, "bank": system, "lines": [rnd(l.coords) for l in lines_of(merged)]})
# main stem: relation 1067987 (Yarlung Tsangpo - Siang/Dihang - Brahmaputra - Jamuna)
br = json.loads((RAW / "brahmaputra.json").read_text())["elements"]
rel = next(e for e in br if e["type"] == "relation" and e["id"] == 1067987)
import collections; print("  main-stem member roles:", collections.Counter(m.get("role") for m in rel["members"]))
segs = [[(p["lon"], p["lat"]) for p in m["geometry"]] for m in rel["members"] if m["type"] == "way" and m.get("geometry") and m.get("role") in ("", "main_stream")]
main = linemerge(MultiLineString(segs)).simplify(0.0015)
feats.append({"name": "Brahmaputra", "bank": "main", "lines": [rnd(l.coords) for l in lines_of(main)]})
print(f"rivers: {len(feats)}; main stem {len(lines_of(main))} piece(s), {sum(len(l.coords) for l in lines_of(main))} points, "
      f"lon {main.bounds[0]:.2f}-{main.bounds[2]:.2f}")
dump("rivers", {"meta": {"sources": [OSM_CREDIT]}, "features": feats})

# ---------------- railways ----------------
ways = {}
for f in glob.glob(str(RAW / "rail_tiles/*.json")):
    for w in json.loads(Path(f).read_text())["elements"]: ways[w["id"]] = w
groups = {}
long_bridges = []
for w in ways.values():
    t = w["tags"]
    if t.get("service") in ("yard", "siding", "spur", "crossover") or t.get("usage") in ("industrial", "military", "test"): continue
    cls = "construction" if t.get("railway") == "construction" else {"1000": "mg", "762": "ng", "610": "ng"}.get(t.get("gauge", ""), "bg")
    line = LineString([(p["lon"], p["lat"]) for p in w["geometry"]])
    ind = india.contains(line.interpolate(0.5, normalized=True))
    groups.setdefault((cls, ind), []).append(line)
    if t.get("bridge") == "yes" and line.length > 0.009:
        long_bridges.append(("rail", t.get("name", ""), line))
rail = []
for (cls, ind), ls in groups.items():
    m = merge(ls).simplify(0.0008)
    rail.append({"cls": cls, "india": ind, "lines": [rnd(l.coords) for l in lines_of(m)]})
dump("rail", {"meta": {"sources": [OSM_CREDIT]}, "features": rail})
print("rail:", {f"{f['cls']}{'' if f['india'] else ' (abroad)'}": len(f["lines"]) for f in rail})

st = json.loads((RAW / "stations.json").read_text())["elements"]
stations = []
for n in st:
    t = n["tags"]; nm = (t.get("name:en") or t["name"]).strip()
    if not india.contains(Point(n["lon"], n["lat"])): continue
    jn = bool(re.search(r"junction", nm, re.I))
    stations.append({"name": nm, "xy": (round(n["lon"], 4), round(n["lat"], 4)), "junction": jn})
dump("stations", {"meta": {"sources": [OSM_CREDIT]}, "features": stations})
print("stations in India:", len(stations), "junctions:", sum(s["junction"] for s in stations))

# ---------------- national highways ----------------
nh = json.loads((RAW / "nh.json").read_text())["elements"]
by_nh = {}
for w in nh:
    t = w["tags"]
    nums = re.findall(r"(?<![A-Z])NH[\s\-]*(\d{1,3}[A-Z]?)", t["ref"].upper())
    nums += re.findall(r"[;,]\s*(\d{1,3}[A-Z]?)\b", t["ref"].upper()) if nums else []
    line = LineString([(p["lon"], p["lat"]) for p in w["geometry"]])
    if not india.contains(line.interpolate(0.5, normalized=True)): continue
    for num in dict.fromkeys(nums):
        by_nh.setdefault(num, {"lines": [], "construction": 0})["lines"].append(line)
        if t.get("highway") == "construction": by_nh[num]["construction"] += 1
    if t.get("bridge") == "yes" and line.length > 0.009:
        long_bridges.append(("road", t.get("name", "") or t["ref"], line))
nhs = []
for num, d in by_nh.items():
    m = merge(d["lines"]).simplify(0.001)
    L = sum(l.length for l in lines_of(m)) * 100  # ~km
    if L < 8: continue
    nhs.append({"nh": num, "km": round(L), "construction": d["construction"], "lines": [rnd(l.coords) for l in lines_of(m)]})
nhs.sort(key=lambda f: -f["km"])
dump("nh", {"meta": {"sources": [OSM_CREDIT]}, "features": nhs})
print("national highways:", len(nhs), [f"NH {f['nh']}" for f in nhs[:40]])

# ---------------- long bridges (over 1 km) for checking ----------------
br_out = []
for kind, name, line in sorted(long_bridges, key=lambda b: -b[2].length):
    c = line.interpolate(0.5, normalized=True)
    br_out.append({"kind": kind, "name": name, "km": round(line.length * 105, 1), "xy": (round(c.x, 4), round(c.y, 4))})
dump("bridges", {"meta": {"sources": [OSM_CREDIT]}, "features": br_out})
for b in br_out[:25]: print("  bridge", b)

# ---------------- protected areas (boundaries) ----------------
from shapely.ops import polygonize
pa_raw = json.loads((RAW / "protected_raw.json").read_text())["elements"]
NAMES = {  # OSM name -> (display name, kind)
    "Kaziranga National Park": ("Kaziranga", "np"), "Manas National Park": ("Manas", "np"), "Nameri National Park/Tiger Reserve": ("Nameri", "np"),
    "Orang National Park": ("Orang", "np"), "Dibru-Saikhowa National Park": ("Dibru-Saikhowa", "np"), "Raimona National Park": ("Raimona", "np"),
    "Sikhwna Jwhwlao National Park": ("Sikhna Jwhwlao", "np"), "Dihing Patkai WLS": ("Dehing Patkai", "np"),  # upgraded to national park in 2021
    "Manas Tiger Reserve": ("Manas Tiger Reserve", "tr"),
    "Barail WLS": ("Borail", "ws"), "Barnadi WLS": ("Bornadi", "ws"), "Bherjan-Borajan-Padumoni WLS": ("Bherjan-Borajan-Padumoni", "ws"),
    "Burachapori WLS": ("Burachapori", "ws"), "Chakrashila WLS": ("Chakrashila", "ws"), "Deepor Beel WLS": ("Deepor Beel", "ws"),
    "East Karbi Anglong WLS": ("East Karbi Anglong", "ws"), "Garampani WLS": ("Garampani", "ws"), "Hollongapar Gibbon Sanctuary": ("Hoollongapar Gibbon", "ws"),
    "Lawkhowa WLS": ("Laokhowa", "ws"), "Marat Longri WLS": ("Marat Longri", "ws"), "Nambor-Doigrung WLS": ("Nambor-Doigrung", "ws"),
    "North Karbi Anglong WLS": ("North Karbi Anglong", "ws"), "Pani-Dihing Bird WLS": ("Pani Dihing", "ws"),
    "Pobitora (Bura Mayang) Wildlife Sanctuary": ("Pobitora", "ws"), "Pabitora WLS": ("Pobitora", "ws"),
    "Sonai Rupai Wildlife Sanctuary (WLS)": ("Sonai Rupai", "ws"),
    # neighbours, drawn faintly for context
    "Namdapha National Park / Tiger Reserve": ("Namdapha", "nb"), "Pakhui Tiger Reserve": ("Pakke", "nb"), "Balphakram National Park": ("Balphakram", "nb"),
    "Nokrek National Park": ("Nokrek", "nb"), "Intangki National Park": ("Intanki", "nb"), "Jigme Dorji National Park": ("Jigme Dorji", "nb"),
    "Buxa Tiger Reserve": ("Buxa", "nb"), "Keibul Lamjao National Park": ("Keibul Lamjao", "nb"), "Itanagar WLS": ("Itanagar", "nb"),
    "D’Ering Memorial (Lali) WLS": ("D'Ering", "nb"), "Mehao WLS": ("Mehao", "nb"), "Eagle Nest WLS": ("Eaglenest", "nb"),
    "Sessa Orchid WLS": ("Sessa Orchid", "nb"), "Kane WLS": ("Kane", "nb"), "Tale Valley WLS": ("Talle Valley", "nb"),
    "Sakteng Wildlife Sanctuary": ("Sakteng", "nb"), "Nongkhyllem WLS": ("Nongkhyllem", "nb"), "Siju Wildlife Sanctuary": ("Siju", "nb"),
    "Fakim WLS": ("Fakim", "nb"), "Puliebadze WLS": ("Puliebadze", "nb"), "Rangapahar WLS": ("Rangapahar", "nb"),
}
pa_geo = {}
for e in pa_raw:
    nm = e.get("tags", {}).get("name")
    if nm not in NAMES: continue
    if e["type"] == "way":
        pts = [(p["lon"], p["lat"]) for p in e["geometry"]]
        if len(pts) < 4 or pts[0] != pts[-1]: continue
        g = Polygon(pts).buffer(0)
    elif e["type"] == "relation":
        ls = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in e["members"] if m["type"] == "way" and m.get("geometry") and m.get("role") in ("outer", "")]
        polys = list(polygonize(unary_union(ls)))
        if not polys: continue
        g = unary_union(polys).buffer(0)
    else: continue
    disp, kind = NAMES[nm]
    if disp in pa_geo and pa_geo[disp][1].area >= g.area: continue  # keep the larger of duplicates
    pa_geo[disp] = (kind, g)
pa_out = []
for disp, (kind, g) in sorted(pa_geo.items()):
    g = g.simplify(0.0008)
    polys = list(getattr(g, "geoms", [g]))
    in_assam = kind != "nb" and g.centroid.distance(assam) < 0.05
    pa_out.append({"name": disp, "kind": kind, "assam": in_assam, "sq_km": round(g.area * 111.32 ** 2 * math.cos(math.radians(g.centroid.y))),
                   "rings": [rnd(p.exterior.coords) for p in polys if p.area > 2e-6]})
dump("pa", {"meta": {"sources": [OSM_CREDIT]}, "features": pa_out})
print("protected areas with boundaries:", len(pa_out), {k: sum(1 for f in pa_out if f["kind"] == k) for k in ("np", "tr", "ws", "nb")})
for f in pa_out:
    if f["kind"] != "nb": print(f"  {f['kind']} {f['name']:28s} {f['sq_km']:6d} km²")
