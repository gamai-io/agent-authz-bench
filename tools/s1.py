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
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--labelled", default=str(ROOT / "data" / "failures_labelled.jsonl"))
    args = ap.parse_args()
    path = pathlib.Path(args.labelled)
    if not path.exists():
        print("S1: not measured — no labelled failure file at %s" % path)
        print("    the corpus cannot answer this question: it was built from the taxonomy")
        return 0
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if not rows:
        print("S1: not measured — the labelled file is empty")
        return 0
    other = sum(1 for row in rows if str(row.get("class")) == "other")
    share = 100 * other / len(rows)
    print("S1: %d labelled failures, %d fit no class = %.1f%% (threshold 10%%)" % (len(rows), other, share))
    return 0 if share <= 10 else 1


if __name__ == "__main__":
    raise SystemExit(main())
