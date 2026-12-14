# Atlas of Assam (exam atlas)

A print atlas of Assam: one map per A4 landscape plate with an exam margin (past-question badge, facts, look-alikes, past questions). Output: `out/atlas.html` and `out/atlas.pdf`.

## Build

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
python3 pipeline/clean.py               # districts, context, protected-area points
.venv/bin/python pipeline/osm.py        # OSM rivers, rail, highways, protected-area boundaries, gap-free context
.venv/bin/python build.py               # html + pdf (needs google-chrome)
```

The exam margins read AxomRank's private question bank, which is not in this repository. Set `ATLAS_PYQ_CSV` to its `classified.csv`, or keep `assam-exam-pyq` beside this repository.

## Layout

- `plates/`: one file per plate
- `lib/`: projection, cartography, label placement, protected areas, question bank
- `pipeline/`: data cleaning (`clean.py`) and OpenStreetMap processing (`osm.py`)
- `data/raw/osm/`: Overpass downloads, © OpenStreetMap contributors (ODbL)
- `data/raw/external/`: snapshots of inputs kept elsewhere in AxomRank (India outline, NE context, brand marks)
- `data/clean/`: the layers the plates draw
- `PLAN.md`: the full plan, sources and status
