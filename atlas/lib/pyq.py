"""Exam layer: PYQ counts, priority tiers and hand-picked questions from our dataset."""
import csv, collections
from functools import lru_cache
from pathlib import Path

import os
# The question bank is private and is not kept with the atlas: point ATLAS_PYQ_CSV at it, or keep assam-exam-pyq beside this folder.
DATASET = Path(os.environ.get("ATLAS_PYQ_CSV") or Path(__file__).resolve().parents[2] / "assam-exam-pyq/dataset/analysis/classified.csv")
EXAM_NAME = {"APSC-CCE-Prelims": "APSC CCE", "ADRE": "ADRE", "TET-cum-Recruitment": "TET", "TET": "TET", "HS-TET": "TET",
             "Assam-Police-SI": "Police SI", "Assam-Police-Constable": "Police", "Assam-Police-Written-Test": "Police"}


@lru_cache(None)
def rows():
    return list(csv.DictReader(open(DATASET, encoding="utf-8")))


def stats(*subtopics):
    rs = [r for r in rows() if r["subtopic"] in subtopics]
    years = sorted({int(r["cycle"]) for r in rs if r["cycle"].isdigit()})
    fam = collections.Counter(EXAM_NAME.get(r["exam"], "APSC other posts" if r["exam"].startswith("APSC") else "Other") for r in rs)
    n = len(rs)
    tier = 3 if n >= 100 else 2 if n >= 40 else 1
    return {"n": n, "first": years[0] if years else None, "last": years[-1] if years else None, "papers": len({(r['exam'], r['cycle'], r['paper']) for r in rs}),
            "families": fam.most_common(4), "tier": tier, "recent": sum(1 for r in rs if r["cycle"].isdigit() and int(r["cycle"]) >= 2023)}


def pick(exam, cycle, starts):
    """One question by exam, year and the start of its text. Fails loudly so the plate never prints a wrong item."""
    hits = [r for r in rows() if r["exam"] == exam and r["cycle"] == str(cycle) and r["question"].strip().startswith(starts)]
    assert hits, f"PYQ not found: {exam} {cycle} {starts!r}"
    r = hits[0]
    opts = [(k.upper(), r[k].strip()) for k in "abcd" if r[k].strip()]
    return {"id": r["id"], "exam": EXAM_NAME.get(exam, exam.replace("-", " ")), "year": r["cycle"],
            "q": " ".join(r["question"].split()), "opts": opts, "ans": r["answer"].strip().upper()}


def stats_match(pattern, context=r"assam|north.?east|guwahati|brahmaputra|NFR|frontier|dibrugarh|silchar|lohit|agartala|tinsukia"):
    """Badge numbers for a topic that is not one subtopic: questions whose text matches `pattern` and an Assam/NE context."""
    import re
    rs = [r for r in rows() if re.search(pattern, r["question"], re.I) and re.search(context, " ".join(r[k] for k in ("question", "a", "b", "c", "d")), re.I)
          and r["subject"] not in ("Science", "Mathematics", "Reasoning", "English")]
    years = sorted({int(r["cycle"]) for r in rs if r["cycle"].isdigit()})
    fam = collections.Counter(EXAM_NAME.get(r["exam"], "APSC other posts" if r["exam"].startswith("APSC") else "Other") for r in rs)
    n = len(rs)
    return {"n": n, "first": years[0] if years else None, "last": years[-1] if years else None, "papers": len({(r['exam'], r['cycle'], r['paper']) for r in rs}),
            "families": fam.most_common(4), "tier": 3 if n >= 100 else 2 if n >= 40 else 1, "recent": sum(1 for r in rs if r["cycle"].isdigit() and int(r["cycle"]) >= 2023)}
