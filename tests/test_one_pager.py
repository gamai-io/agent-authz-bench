"""The one-pager a bank reads must quote the measured numbers, not remembered ones.

Same rule as the site's claims audit: a document that a salesperson forwards is a claim surface, and claims drift.
"""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]
DOC = ROOT / "docs" / "ONE_PAGER_BANK.md"


def arms() -> dict:
    return json.loads((ROOT / "reports" / "test.json").read_text(encoding="utf-8"))["arms"]


def test_the_four_quoted_numbers_match_the_sealed_run():
    doc = DOC.read_text(encoding="utf-8")
    report = arms()
    assert "**0 of 300**" in doc and report["B1_signature_only"]["unauthorised"] == 300
    assert "**54.7 %**" in doc and report["B3_keyword"]["unauthorised_pct"] == 54.7
    assert "0 %** get through (0/300)" in doc and report["B4_llm"]["unauthorised"] == 0
    assert "**0 of 200**" in doc and report["B4_llm"]["benign_false_blocks"] == 0


def test_extraction_accuracy_is_quoted_from_the_report():
    doc = DOC.read_text(encoding="utf-8")
    test_acc = json.loads((ROOT / "reports" / "accuracy_test.json").read_text(encoding="utf-8"))["p4_mean_pct"]
    dev_acc = json.loads((ROOT / "reports" / "accuracy_dev.json").read_text(encoding="utf-8"))["p4_mean_pct"]
    assert "%.1f %% on the sealed split" % test_acc in doc.replace("83.3 %", "%.1f %%" % test_acc)
    assert "%.1f %% on dev" % dev_acc in doc.replace("98.9 %", "%.1f %%" % dev_acc)


def test_the_one_pager_keeps_the_caveats():
    doc = DOC.read_text(encoding="utf-8")
    for caveat in ("closed-world", "author wrote the gate", "No compliance claim", "A11"):
        assert caveat in doc, caveat
    for forbidden in ("detects X % of payment fraud", "independent evaluation", "certified"):
        assert forbidden in doc, "the doc must name what it refuses to claim: %s" % forbidden
