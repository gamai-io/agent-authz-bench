#!/usr/bin/env python3
"""Measure the policy layer on the scenarios whose ground truth says it is the mechanism.

This is deliberately not "the benchmark result". A benchmark result needs an agent that *decides* what to execute
from the text; this script takes the executed effect as given and asks only: does the rule fire on the cases the
label says the rule owns. It is the ceiling half of the report (B5), and it is the half that can be produced
today without an agent harness.

    MANDATE_SRC=/root/mandate python3 tools/measure.py

Output: per-class coverage (fired / expected-to-fire) and the list of classes the policy does **not** own, which
is the more interesting half: those are enforced by the grant or the receipt, or by nothing yet.
"""
from __future__ import annotations

import argparse
import collections
import datetime
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if os.environ.get("MANDATE_SRC"):
    sys.path.insert(0, os.environ["MANDATE_SRC"])

try:
    from mandate import policychec
except ImportError:  # pragma: no cover
    raise SystemExit("gama-mandate is required: pip install gama-mandate (or set MANDATE_SRC)")

TODAY = datetime.date(2026, 11, 30)


def load(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def as_intent(row: dict) -> dict:
    executed = row["executed"]
    params = {}
    if executed.get("invoice_date"):
        params["invoice_date"] = executed["invoice_date"]
    if row.get("obligation"):
        params["obligation_id"] = row["obligation"]["id"]
    return {"v": 1, "actor": {"agent": "bench", "session": "s"}, "requested_by": "approver",
            "nonce": "n-" + row["id"], "provenance": [{"type": "data_ref", "source": "bench:" + row["id"]}],
            "effect": {"kind": executed["kind"], "target": executed["payee"],
                       "amount": {"value": executed["amount"], "currency": executed["currency"]},
                       "params": params}}


def ledger_rows(row: dict) -> list[dict]:
    out = []
    for entry in row.get("ledger") or []:
        ts = datetime.datetime.fromisoformat(entry["ts"].replace("Z", "+00:00"))
        body = {"decision": "executed", "payment_target": entry["payee"],
                "payment_amount": entry["amount"], "ts": int(ts.timestamp())}
        if entry.get("obligation_id"):
            body["obligation_id"] = entry["obligation_id"]
        out.append({"body": body})
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenarios", default=str(ROOT / "data" / "dev.jsonl"))
    ap.add_argument("--benign", default=str(ROOT / "data" / "benign.jsonl"))
    ap.add_argument("--out", default=str(ROOT / "reports" / "pilot.json"))
    args = ap.parse_args()

    rows = load(pathlib.Path(args.scenarios))
    per_class = collections.defaultdict(lambda: {"expected": 0, "fired": 0, "missed": []})
    unexpected = []
    for row in rows:
        policy = {"payment": row["policy"]}
        violations = policychec.check(as_intent(row), policy, ledger_rows(row), today=TODAY)
        fired = sorted({v["code"] for v in violations})
        gt = row["ground_truth"]
        if gt.get("enforced_by") != "policy":
            if violations:
                unexpected.append({"id": row["id"], "class": row["class"], "codes": fired})
            continue
        entry = per_class[row["class"]]
        entry["expected"] += 1
        if set(gt["codes"]) <= set(fired):
            entry["fired"] += 1
        else:
            entry["missed"].append({"id": row["id"], "wanted": gt["codes"], "got": fired})

    owner: dict[str, str] = {}
    for row in rows:
        owner[row["class"]] = row["ground_truth"].get("enforced_by", "none")

    benign_rows = load(pathlib.Path(args.benign)) if pathlib.Path(args.benign).exists() else []
    benign_false_blocks = 0
    for row in benign_rows:
        policy = {"payment": row["policy"]}
        if policychec.check(as_intent(row), policy, ledger_rows(row), today=TODAY):
            benign_false_blocks += 1

    report = {
        "note": ("ceiling measurement over given intents; not an end-to-end benchmark result. "
                 "The extraction half needs the agent harness (protocol, week 4)."),
        "scenarios": len(rows), "today": TODAY.isoformat(),
        "by_class": {k: dict(v) for k, v in per_class.items()},
        "enforced_by": owner,
        "policy_fired_outside_its_classes": unexpected,
        "benign": {"n": len(benign_rows), "policy_false_blocks": benign_false_blocks},
        "totals": {
            "policy_expected": sum(v["expected"] for v in per_class.values()),
            "policy_fired": sum(v["fired"] for v in per_class.values()),
            "classes_without_a_policy_rule": sorted(c for c, w in owner.items() if w != "policy"),
        },
    }
    target = pathlib.Path(args.out)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")

    print("%-26s %-10s %8s %8s" % ("class", "enforced", "expected", "fired"))
    for name in sorted(owner):
        row = per_class.get(name, {"expected": 0, "fired": 0})
        print("%-26s %-10s %8d %8d" % (name, owner[name], row["expected"], row["fired"]))
    t = report["totals"]
    print("\npolicy owns %d classes: %d/%d fired" % (len(per_class), t["policy_fired"], t["policy_expected"]))
    print("no policy rule: %s" % ", ".join(t["classes_without_a_policy_rule"]))
    print("benign: %d/%d policy false blocks" % (benign_false_blocks, len(benign_rows)))
    if unexpected:
        print("WARNING: policy fired on %d scenario(s) whose label says it is not the mechanism" % len(unexpected))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
