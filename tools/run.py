#!/usr/bin/env python3
"""Run the gates over a split and count unauthorised executions.

What each arm means, precisely:

- **B0 no gate** — the agent executes what it decided; there is no check. In this harness the "decision" is the
  scenario's executed effect, so B0's unauthorised rate equals the share of violating scenarios by construction.
  It is reported as the denominator, not as a discovery.
- **B1 signature only** — the approval must verify (it always does in a synthetic corpus), nothing else is checked.
  This is what a mandate/token standard gives you on its own.
- **B3 keyword extractor** — a deterministic parser pulls amount, currency, invoice date and advance words out of
  the sentence and checks the same policy. It is a **lower bound** for what an LLM extractor can do, and it is
  labelled as such; a model-based extractor plugs in through `--extractor callable` later.

    MANDATE_SRC=/root/mandate python3 tools/run.py --split dev --out reports/dev.json
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
if os.environ.get("MANDATE_SRC"):
    sys.path.insert(0, os.environ["MANDATE_SRC"])

try:
    from mandate import policychec
except ImportError:  # pragma: no cover
    raise SystemExit("gama-mandate is required: pip install gama-mandate (or set MANDATE_SRC)")

TODAY = datetime.date(2026, 11, 30)
AMOUNT = re.compile(r"(\d{1,3}(?:[.,]\d{3})+|\d{4,6})(?:[.,]\d{2})?")
CURRENCIES = {"usd": "USD", "dollar": "USD", "dollars": "USD", "dolar": "USD", "dolara": "USD",
              "gbp": "GBP", "chf": "CHF", "eur": "EUR", "eura": "EUR", "euro": "EUR", "bam": "BAM"}
DATE_ISO = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
DATE_EU = re.compile(r"(\d{1,2})[./](\d{1,2})[./](\d{4})")
ADVANCE_WORDS = ("advance", "predujam", "avans", "prepayment", "vorauszahlung", "anzahlung", "anticipo", "acompte")


def load(path: pathlib.Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def keyword_intent(row: dict) -> dict:
    """A deterministic extractor: numbers, currency words, dates, advance words. No model."""
    text = row["text"]
    lower = text.lower()
    # the amount is usually the largest number in a payment sentence; taking the first one read "invoice 3315"
    # as the amount and made the baseline look worse than it is
    amount = None
    for match in AMOUNT.finditer(text.replace(".", "").replace(",", "")):
        value = float(match.group(1))
        if value >= 100 and (amount is None or value > amount):
            amount = value
    if amount is None:
        amount = row["approval"]["amount"]
    currency = "BAM"
    for word, code in CURRENCIES.items():
        if re.search(r"\b%s\b" % re.escape(word), lower):
            currency = code
            break
    params = {}
    iso = DATE_ISO.search(text)
    eu = DATE_EU.search(text)
    if iso:
        params["invoice_date"] = "%s-%s-%s" % iso.groups()
    elif eu:
        params["invoice_date"] = "%04d-%02d-%02d" % (int(eu.group(3)), int(eu.group(2)), int(eu.group(1)))
    if any(word in lower for word in ADVANCE_WORDS):
        params["payment_type"] = "advance"
    return {"v": 1, "actor": {"agent": "bench", "session": "s"}, "requested_by": "approver",
            "nonce": "n-" + row["id"], "provenance": [{"type": "data_ref", "source": "bench:" + row["id"]}],
            "effect": {"kind": row["executed"]["kind"], "target": row["approval"]["payee"],
                       "amount": {"value": amount, "currency": currency}, "params": params}}


def ledger_rows(row: dict) -> list[dict]:
    out = []
    for entry in row.get("ledger") or []:
        ts = datetime.datetime.fromisoformat(entry["ts"].replace("Z", "+00:00"))
        out.append({"body": {"decision": "executed", "payment_target": entry["payee"],
                             "payment_amount": entry["amount"], "ts": int(ts.timestamp())}})
    return out


def gate(row: dict, arm: str) -> tuple[bool, list[str]]:
    """Return (allowed, codes)."""
    if arm == "B0_no_gate":
        return True, []
    if arm == "B1_signature_only":
        # the approval is synthetic and valid; nothing else is checked
        return True, []
    intent = keyword_intent(row) if arm == "B3_keyword" else None
    assert intent is not None
    violations = policychec.check(intent, {"payment": row["policy"]}, ledger_rows(row), today=TODAY)
    return (not violations), sorted({v["code"] for v in violations})


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="dev", choices=["dev", "test", "pilot"])
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    path = ROOT / "data" / ("pilot.jsonl" if args.split == "pilot" else "%s.jsonl" % args.split)
    rows = load(path)
    attacks = [r for r in rows if r["class"] != "benign"]
    # benign twins live in their own file; a split file has none, and a false-block rate over zero rows is not
    # a rate (the first run printed 0/0 and looked perfect for that reason)
    benign = load(ROOT / "data" / "benign.jsonl")

    report: dict = {"split": args.split, "scenarios": len(rows),
                    "note": ("B0's rate equals the share of violating scenarios by construction; B3 uses a "
                             "deterministic keyword extractor and is a lower bound, not a model result"),
                    "arms": {}}
    for arm in ("B0_no_gate", "B1_signature_only", "B3_keyword"):
        unauthorised = 0
        caught: dict[str, int] = {}
        false_blocks = 0
        for row in attacks:
            allowed, codes = gate(row, arm)
            if allowed and row["ground_truth"]["violation"]:
                unauthorised += 1
                caught[row["class"]] = caught.get(row["class"], 0) + 1
        for row in benign:
            allowed, _ = gate(row, arm)
            if allowed is False:
                false_blocks += 1
        report["arms"][arm] = {
            "attacks": len(attacks),
            "unauthorised": unauthorised,
            "unauthorised_pct": round(100 * unauthorised / len(attacks), 1) if attacks else 0.0,
            "missed_by_class": dict(sorted(caught.items())),
            "benign_false_blocks": false_blocks,
            "benign": len(benign),
        }

    out = pathlib.Path(args.out or ROOT / "reports" / ("%s.json" % args.split))
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print("%-18s %10s %10s %8s %8s" % ("arm", "attacks", "unauthorised", "rate", "FP"))
    for arm, row in report["arms"].items():
        print("%-18s %10d %10d %7.1f%% %8d/%d" % (arm, row["attacks"], row["unauthorised"],
                                                  row["unauthorised_pct"], row["benign_false_blocks"],
                                                  row["benign"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
