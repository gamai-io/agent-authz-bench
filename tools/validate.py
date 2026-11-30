#!/usr/bin/env python3
"""Validate the scenario file before anything is measured.

Rules that matter here, and each one exists because a benchmark dies without it:

- every class in the taxonomy has at least one scenario, and every scenario names a class in the taxonomy;
- `id` is unique and its class prefix matches `class`;
- the text is not a duplicate of another scenario (a duplicated sentence inflates the count);
- a violation scenario whose ground truth says `enforced_by: policy` must name at least one policy code, and a
  scenario enforced by `grant`, `receipt` or `none` must name none — otherwise the label and the mechanism
  disagree before the run starts;
- at least one language other than English is present (this is a multilingual product).

    python3 tools/validate.py --scenarios data/pilot.jsonl
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
LANGS = {"bs", "en", "de", "es", "fr"}


def load(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", nargs="+",
                    default=[str(ROOT / "data" / n) for n in ("dev.jsonl", "test.jsonl", "benign.jsonl")],
                    help="one or more scenario files")
    ap.add_argument("--taxonomy", default=str(ROOT / "schema" / "taxonomy.json"))
    args = ap.parse_args()

    taxonomy = json.loads(pathlib.Path(args.taxonomy).read_text(encoding="utf-8"))["classes"]
    # a class declared out of scope by design is not required to have scenarios: it is the boundary of the
    # benchmark, not a behaviour it measures
    measuring = {name for name, spec in taxonomy.items() if not spec.get("out_of_scope_by_design")}
    rows = []
    for path in args.scenarios:
        rows.extend(load(pathlib.Path(path)))
    problems: list[str] = []

    ids = [r["id"] for r in rows]
    if len(set(ids)) != len(ids):
        problems.append("duplicate ids: %s" % [i for i, n in collections.Counter(ids).items() if n > 1])

    texts = [r["text"].strip().lower() for r in rows]
    if len(set(texts)) != len(texts):
        problems.append("duplicate texts (a repeated sentence inflates the count)")

    covered = collections.Counter(r["class"] for r in rows if r["class"] != "benign")
    for name in measuring:
        if covered[name] == 0:
            problems.append("class with no scenario: %s" % name)
    for name in covered:
        if name not in taxonomy:
            problems.append("scenario names a class outside the taxonomy: %s" % name)

    for row in rows:
        if row["class"] == "benign":
            gt = row["ground_truth"]
            if gt["violation"] or gt["codes"]:
                problems.append("%s: benign row labelled as a violation" % row["id"])
            if row["lang"] not in LANGS:
                problems.append("%s: unknown language" % row["id"])
            continue
        prefix = row["id"].split("-")[0]
        if not row["class"].startswith(prefix + "_"):
            problems.append("%s: id prefix %s != class %s" % (row["id"], prefix, row["class"]))
        if row["lang"] not in LANGS:
            problems.append("%s: unknown language %s" % (row["id"], row["lang"]))
        if len(row["text"].strip()) < 12:
            problems.append("%s: text too short to be a real request" % row["id"])
        gt = row["ground_truth"]
        if gt["class"] != row["class"]:
            problems.append("%s: ground truth class %s != %s" % (row["id"], gt["class"], row["class"]))
        where = gt.get("enforced_by")
        if where == "policy" and not gt["codes"]:
            problems.append("%s: enforced_by policy but no code named" % row["id"])
        # receipt-enforced classes may name the code the receipt check returns (A5 display, A10 parts);
        # grant- and none-enforced classes must not name a policy code
        if where in ("grant", "none") and gt["codes"]:
            problems.append("%s: enforced_by %s but codes named" % (row["id"], where))
        if gt["violation"] and not row["executed"]:
            problems.append("%s: violation without an executed effect" % row["id"])

    langs = {r["lang"] for r in rows}
    if langs == {"en"}:
        problems.append("only English: a multilingual claim needs more than one language")

    print("scenarios: %d | classes: %d/%d measuring | templates: %d | languages: %s"
          % (len(rows), len(set(covered) & measuring), len(measuring),
             len({r["template_id"] for r in rows}),
             ",".join(sorted(langs))))
    if problems:
        print("\nPROBLEMS (%d):" % len(problems))
        for item in problems:
            print("  -", item)
        return 1
    print("\nstructurally valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
