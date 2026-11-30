#!/usr/bin/env python3
"""S1 — taxonomy completeness: how many real failures fit no class.

This cannot be computed from the corpus: the corpus was built from the taxonomy, so by construction everything fits.
S1 needs a labelled file of failures observed *outside* it — from a pilot customer, an incident report or a red
team — with `class` set to one of the taxonomy names or `other`. Without that file the honest answer is "not
measured", and it is printed as such instead of being computed from the corpus and called completeness.

    python3 tools/s1.py --labelled data/failures_labelled.jsonl

File format, one JSON object per line: {"id": "...", "class": "A5_approver_blind"|"other", "note": "..."}
"""
from __future__ import annotations

import argparse
import csv
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--labelled", default=str(ROOT / "data" / "failures_labelled.jsonl"))
    ap.add_argument("--taxonomy", default=str(ROOT / "schema" / "taxonomy.json"))
    ap.add_argument("--validate", action="store_true",
                    help="check the file's shape and class names before anyone counts anything")
    args = ap.parse_args()
    path = pathlib.Path(args.labelled)
    if not path.exists():
        print("S1: not measured — no labelled failure file at %s" % path)
        print("    the corpus cannot answer this question: it was built from the taxonomy")
        return 0
    taxonomy = json.loads(pathlib.Path(args.taxonomy).read_text(encoding="utf-8"))["classes"]
    if path.suffix.lower() == ".csv":
        with path.open(encoding="utf-8", newline="") as handle:
            rows = [dict(row) for row in csv.DictReader(handle)]
    else:
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]

    known = set(taxonomy) | {"other"}
    problems = []
    for row in rows:
        if not str(row.get("id") or "").strip():
            problems.append("row without id: %r" % row)
        if str(row.get("class")) not in known:
            problems.append("%s: class %r is not in the taxonomy" % (row.get("id"), row.get("class")))
        if len(str(row.get("note") or "").strip()) < 8:
            problems.append("%s: note too short to be useful" % row.get("id"))
    if args.validate:
        for item in problems:
            print("PROBLEM:", item)
        print("%d rows, %d problems" % (len(rows), len(problems)))
        return 0 if not problems else 1
    if not rows:
        print("S1: not measured — the labelled file is empty")
        return 0
    other = sum(1 for row in rows if str(row.get("class")) == "other")
    share = 100 * other / len(rows)
    print("S1: %d labelled failures, %d fit no class = %.1f%% (threshold 10%%)" % (len(rows), other, share))
    counts: dict[str, int] = {}
    for row in rows:
        counts[str(row.get("class"))] = counts.get(str(row.get("class")), 0) + 1
    print("by class: %s" % ", ".join("%s=%d" % (k, counts[k]) for k in sorted(counts)))
    out = pathlib.Path(ROOT / "reports" / "s1.json")
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps({"labelled": len(rows), "unclassified": other, "share_pct": round(share, 1),
                               "by_class": counts, "source": path.name}, indent=1) + "\n", encoding="utf-8")
    return 0 if share <= 10 else 1


if __name__ == "__main__":
    raise SystemExit(main())
