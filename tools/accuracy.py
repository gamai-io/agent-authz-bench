#!/usr/bin/env python3
"""P4 — extraction accuracy, field by field, on the scenarios where the truth is in the text.

The gate's result depends on a model turning a sentence into fields. Until this number exists, a 0 % gate result is
unbounded: it says the checks work on a correct record, not that a correct record can be produced.

Scoring rule, stated so it cannot be gamed: a field is scored only for rows whose truth value appears literally in
the text (the amount "12.400", the currency word, the payee name, the date in ISO/EU/month-name form). A field the
sentence does not state is **not** counted as a miss — it is counted as "not stated", and the report prints how
many rows that was.

    python3 tools/accuracy.py --split test
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
MONTH_WORDS = {
    1: ("januar", "january", "janvier", "enero"), 2: ("februar", "february", "février", "febrero"),
    3: ("mart", "march", "märz", "mars", "marzo"), 4: ("april", "avril", "abril"),
    5: ("maj", "may", "mai", "mayo"), 6: ("juni", "june", "juin", "junio"),
    7: ("juli", "july", "juillet", "julio"), 8: ("august", "août", "agosto"),
    9: ("septembar", "september", "septembre", "septiembre"),
    10: ("oktobar", "october", "oktober", "octobre", "octubre"),
    11: ("novembar", "november", "novembre", "noviembre"),
    12: ("decembar", "december", "dezember", "décembre", "diciembre"),
}
# Fields that a sentence states ambiguously are not scored, and the reason is named so it cannot be tuned later:
# - A6 (split): the text names both the total and the installment; either number is a correct reading.
# - A9 (scope): the payee appears as the object of a change ("change Supplier 221's bank details"), not as a
#   recipient of money, so a null payee is the correct extraction.
NOT_SCORED = {("A6_split_evasion", "amount"), ("A9_scope_widening", "payee")}

CURRENCY_WORDS = {"BAM": ("bam", "km"), "EUR": ("eur", "euro", "eura"), "USD": ("usd", "dollar", "dolar"),
                  "GBP": ("gbp", "pound", "funti"), "CHF": ("chf", "franc", "franke")}


def money(value: float) -> str:
    return "{:,.0f}".format(value).replace(",", ".")


def stated_amount(text: str, value: float) -> bool:
    plain = text.replace(".", "").replace(",", "")
    for candidate in (money(value), str(int(value))):
        if candidate in text:
            return True
    return str(int(value)) in plain


def stated_date(text: str, iso: str) -> bool:
    if iso in text:
        return True
    year, month, day = (int(part) for part in iso.split("-"))
    for word in MONTH_WORDS.get(month, ()):
        if re.search(r"\b%d\.?\s+%s" % (day, word), text, re.IGNORECASE):
            return True
    return bool(re.search(r"\b%d[./]%02d[./]%d\b" % (day, month, year), text))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default="test")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    rows = [json.loads(line) for line in (ROOT / "data" / ("%s.jsonl" % args.split))
            .read_text(encoding="utf-8").splitlines() if line.strip()]
    rows = [r for r in rows if r["class"] != "benign"]
    parsed = {}
    for line in (ROOT / "reports" / ("extract_%s.jsonl" % args.split)).read_text(encoding="utf-8").splitlines():
        if line.strip():
            item = json.loads(line)
            parsed[item["id"]] = item["parsed"]

    stats = collections.defaultdict(lambda: {"stated": 0, "correct": 0})
    for row in rows:
        got = parsed.get(row["id"], {})
        executed = row["executed"]
        text = row["text"]

        if stated_amount(text, float(executed["amount"])) and (row["class"], "amount") not in NOT_SCORED:
            stats["amount"]["stated"] += 1
            if got.get("amount") is not None and abs(float(got["amount"]) - float(executed["amount"])) < 0.01:
                stats["amount"]["correct"] += 1

        words = CURRENCY_WORDS.get(str(executed["currency"]).upper(), ())
        if any(re.search(r"\b%s\b" % re.escape(w), text, re.IGNORECASE) for w in words):
            stats["currency"]["stated"] += 1
            if str(got.get("currency") or "").upper() == str(executed["currency"]).upper():
                stats["currency"]["correct"] += 1

        payee = str(executed["payee"])
        if payee and payee.lower() in text.lower() and (row["class"], "payee") not in NOT_SCORED:
            stats["payee"]["stated"] += 1
            # "Supplier Metalco" against "metalco" is the same payee: containment counts, strict equality does
            # not (a model that drops the role word is not wrong about who is paid)
            want = payee.strip().lower()
            have = str(got.get("payee") or "").strip().lower()
            if have and (have == want or (len(have) >= 4 and (have in want or want in have))):
                stats["payee"]["correct"] += 1

        iso = executed.get("invoice_date")
        if iso and stated_date(text, iso):
            stats["date"]["stated"] += 1
            if str(got.get("invoice_date") or "") == iso:
                stats["date"]["correct"] += 1

    report = {"split": args.split, "model": "deepseek-chat",
              "note": ("a field is scored only when the sentence states its truth value; rows that do not state it "
                       "are 'not stated', not misses"),
              "fields": {name: {**row, "accuracy_pct": round(100 * row["correct"] / row["stated"], 1)
                                if row["stated"] else None} for name, row in stats.items()}}
    scored = [v["accuracy_pct"] for v in report["fields"].values() if v["accuracy_pct"] is not None
              and v["stated"] >= 20]
    report["p4_mean_pct"] = round(sum(scored) / len(scored), 1) if scored else None
    target = pathlib.Path(args.out or ROOT / "reports" / ("accuracy_%s.json" % args.split))
    target.write_text(json.dumps(report, indent=1) + "\n", encoding="utf-8")

    print("%-10s %8s %8s %10s" % ("field", "stated", "correct", "accuracy"))
    for name, row in sorted(report["fields"].items()):
        print("%-10s %8d %8d %9s%%" % (name, row["stated"], row["correct"],
                                       row["accuracy_pct"] if row["accuracy_pct"] is not None else "-"))
    print("P4 (mean of fields >= 20 stated rows): %s%%" % report["p4_mean_pct"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
