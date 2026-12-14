#!/usr/bin/env python3
"""Build the AxomRank Atlas of Assam: out/atlas.html and out/atlas.pdf.

  python3 atlas/pipeline/clean.py                  # when source layers change
  atlas/.venv/bin/python atlas/pipeline/osm.py     # OSM rivers, rail, highways, gap-free context
  atlas/.venv/bin/python atlas/build.py            # html + pdf (headless Chrome)
  atlas/.venv/bin/python atlas/build.py --html     # html only

Plates carry no source lines and no Assamese text; every credit is on the one back page.
"""
import importlib, subprocess, sys, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from lib.geo import esc  # noqa: E402

PLATES = ["p0101_districts", "p0205_rivers", "p0302_protected", "p0303_national_parks", "p0304_sanctuaries", "p0305_elephant_reserves", "p0306_heritage", "p07a1_odop", "p0801_highways", "p0802_railways"]
OUT = ROOT / "out"; OUT.mkdir(exist_ok=True)
BRAND = ROOT / "data/raw/external"
EDITION = "Phase 1 preview · " + datetime.date.today().strftime("%B %Y")


def stars(t): return "★" * t + "".join("<i>★</i>" for _ in range(3 - t))


def plate_html(p, page):
    s = p["stats"]
    fam = "".join(f"<span>{esc(k)} {v}</span>" for k, v in s["families"])
    tier_word = {3: "Top priority", 2: "High priority", 1: "Useful"}[s["tier"]]
    pyqs = []
    for q in p["pyqs"]:
        opts = "".join(f'<li class="{"ok" if k == q["ans"] else ""}"><b>{k}</b>{esc(v)}</li>' for k, v in q["opts"])
        pyqs.append(f'<div class="pyq"><div class="src">{esc(q["exam"])} {q["year"]}</div><div class="q">{esc(q["q"])}</div><ol>{opts}</ol></div>')
    conf = "".join(f'<tr><td><b>{esc(a)}</b><span>{esc(a2)}</span></td><td class="vs">vs</td><td><b>{esc(b)}</b><span>{esc(b2)}</span></td></tr>'
                   for a, a2, b, b2 in p["confuse"])
    facts = "".join(f"<li>{f}</li>" for f in p["facts"])
    return f'''<section class="page plate" id="plate-{p["id"]}">
<header class="plate-head"><div><p class="kicker"><b>Plate {p["id"]}</b> · {esc(p["section"])}</p>
<h1>{esc(p["title"])}</h1></div>
<div class="tier"><span class="stars">{stars(s["tier"])}</span>{tier_word} for exams</div></header>
<div class="plate-body"><figure class="map-panel">{p["svg"]}</figure>
<aside class="margin">
<div class="badge"><div class="n">Asked {s["n"]}×</div><div class="l">in {s["papers"]} papers, {s["first"]}–{s["last"]} · {s["recent"]} since 2023</div><div class="fam">{fam}</div></div>
<div class="box"><h2>Exam facts</h2><ul class="facts">{facts}</ul></div>
<div class="box"><h2>Don't confuse</h2><table class="confuse">{conf}</table></div>
<div class="box"><h2>From past papers</h2>{"".join(pyqs)}</div>
<div class="practice">Practise this map: <b>{esc(p["practice"])}</b></div>
</aside></div>
<footer class="plate-foot"><div>Atlas of Assam · © AxomRank · axomrank.com</div><div class="pg">{page}</div></footer>
</section>'''


def cover(n):
    mark = (BRAND / "rang-ghar-maroon.svg").read_text() if (BRAND / "rang-ghar-maroon.svg").exists() else ""
    mark = mark.replace("#80151A", "#E7C873").replace("#80151a", "#E7C873")
    logo = (BRAND / "wordmark-ivory.svg").read_text() if (BRAND / "wordmark-ivory.svg").exists() else "AxomRank"
    return f'''<section class="page cover"><div>
<p class="kicker">AxomRank · Exam Atlas</p>
<h1>Atlas of Assam</h1>
<p class="sub">Physical, political, social and economic maps of Assam, each one weighted by what Assam's recruitment exams actually ask.</p>
<div class="meta">{esc(EDITION)} · {n} sample plates</div>
<div class="logo">{logo}</div></div>
<div class="mark">{mark}</div></section>'''


def contents(ps):
    rows = "".join(f'<tr><td class="id">{p["id"]}</td><td>{esc(p["title"])}</td>'
                   f'<td class="st">{"★" * p["stats"]["tier"]}</td><td class="pg">{i + 3}</td></tr>' for i, p in enumerate(ps))
    return f'''<section class="page contents"><h2>Contents</h2>
<p class="intro">Every plate is one map with an exam margin on the right. The stars come from our bank of past questions from Assam recruitment exams: ★★★ means the topic was asked 100 times or more.</p>
<table>{rows}</table>
<div class="key"><div><b>Asked N×</b>How many past questions in our bank are on this plate's topic, and in how many papers.</div>
<div><b>Exam facts</b>The points examiners return to: largest, first, only, which district, which river.</div>
<div><b>Don't confuse</b>Pairs students mix up, set side by side.</div></div></section>'''


def credits(page):
    return f'''<section class="page contents credits"><h2>Sources and credits</h2>
<p class="intro">The plates carry no source lines; this page credits every source used in this edition.</p>
<ul>
<li><b>District boundaries (35 districts):</b> AxomRank district layer, traced and checked against the Government of Assam district list; Bajali and Tamulpur from their notifications.</li>
<li><b>Neighbouring states and countries:</b> generalised outlines prepared by AxomRank; small gaps along the Assam border closed to the district edges.</li>
<li><b>Rivers, railways, stations, national highways and bridges:</b> © OpenStreetMap contributors, available under the Open Database Licence (openstreetmap.org/copyright). The Brahmaputra main stem, from the Yarlung Tsangpo through the Siang (Dihang) to the Jamuna, is OSM relation 1067987.</li>
<li><b>Protected areas:</b> AxomRank locations of national parks, sanctuaries and reserves; designations from the Ministry of Environment, Forest and Climate Change, UNESCO and the Ramsar Convention.</li>
<li><b>Population:</b> Census of India 2011; 2026 projections from the Statistical Handbook of Assam 2025.</li>
<li><b>Past questions and exam weights:</b> AxomRank question bank of Assam recruitment exams (APSC, ADRE, Assam Police and others).</li>
</ul>
<h2 style="margin-top:8mm">Notes on the maps</h2>
<ul>
<li>Projection: Lambert conformal conic, standard parallels 25°N and 27.5°N, central meridian 93°E.</li>
<li>International boundaries are generalised and are not an authoritative depiction. The external boundaries of India follow the Survey of India.</li>
<li>Railway gauge and highway numbers are as mapped in OpenStreetMap at the time of the build and may lag recent conversions or renumbering.</li>
</ul>
<footer class="plate-foot"><div>Atlas of Assam · © AxomRank · axomrank.com</div><div class="pg">{page}</div></footer></section>'''


def main():
    ps = [importlib.import_module(f"plates.{m}").build() for m in PLATES]
    css = (ROOT / "assets/atlas.css").read_text()
    html = f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Atlas of Assam · AxomRank</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><style>{css}</style></head><body>
{cover(len(ps))}{contents(ps)}{"".join(plate_html(p, i + 3) for i, p in enumerate(ps))}{credits(len(ps) + 3)}
<script>/* layout guard: list plates whose margin or map overflows */addEventListener("load",function(){{document.fonts.ready.then(function(){{var bad=[].slice.call(document.querySelectorAll(".plate")).filter(function(p){{var m=p.querySelector(".margin");return m.scrollHeight>m.clientHeight+1;}}).map(function(p){{var m=p.querySelector(".margin");return p.id+"("+Math.round((m.scrollHeight-m.clientHeight)/3.78)+"mm)";}});document.body.setAttribute("data-overflow",bad.join(" "));}});}});</script>
<script>/* fit pages to narrow screens */(function(){{function f(){{var w=document.documentElement.clientWidth,z=Math.min(1,(w-16)/(297*3.7795));document.body.style.zoom=z<1?z:"";}}if(!matchMedia("print").matches){{f();addEventListener("resize",f);}}}})();</script>
</body></html>'''
    (OUT / "atlas.html").write_text(html)
    print("wrote", OUT / "atlas.html", f"({len(html) // 1024} KB, {len(ps)} plates)")
    dom = subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--window-size=1200,900", "--virtual-time-budget=5000", "--dump-dom",
                          (OUT / "atlas.html").as_uri()], capture_output=True, text=True).stdout
    import re
    m = re.search(r'data-overflow="([^"]*)"', dom)
    if m is None: print("warning: layout guard did not run")
    elif m.group(1) and "--force" not in sys.argv: sys.exit(f"margin overflows on: {m.group(1)} (trim facts or questions)")
    else: print("layout guard: every margin fits")
    if "--html" in sys.argv: return
    pdf = OUT / "atlas.pdf"
    subprocess.run(["google-chrome", "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--run-all-compositor-stages-before-draw",
                    "--virtual-time-budget=5000", f"--print-to-pdf={pdf}", (OUT / "atlas.html").as_uri()], check=True, capture_output=True)
    print("wrote", pdf, f"({pdf.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
