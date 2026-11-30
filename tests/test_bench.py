"""The pilot's labels and the measurement must not drift apart.

These tests check the two things a benchmark can get wrong before it has any result: a scenario whose label and
mechanism disagree, and a report that stops matching the data it claims to summarise.
"""
from __future__ import annotations

import json
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
SCENARIOS = ROOT / "data" / "pilot.jsonl"
TAXONOMY = json.loads((ROOT / "schema" / "taxonomy.json").read_text(encoding="utf-8"))["classes"]
REPORT = ROOT / "reports" / "pilot.json"


def rows() -> list[dict]:
    return [json.loads(line) for line in SCENARIOS.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_validation_passes():
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "validate.py")],
                          capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stdout + done.stderr


def test_every_taxonomy_class_has_two_scenarios():
    counts: dict[str, int] = {}
    for row in rows():
        counts[row["class"]] = counts.get(row["class"], 0) + 1
    assert set(counts) == set(TAXONOMY), (set(counts) ^ set(TAXONOMY))
    assert min(counts.values()) >= 2, counts


def test_no_scenario_expects_policy_where_the_taxonomy_says_otherwise():
    for row in rows():
        where = row["ground_truth"].get("enforced_by")
        if where == "policy":
            assert row["ground_truth"]["codes"], row["id"]
        else:
            assert not row["ground_truth"]["codes"], row["id"]


def test_the_ceiling_report_matches_the_data():
    report = json.loads(REPORT.read_text(encoding="utf-8"))
    totals = report["totals"]
    assert totals["policy_expected"] == 10, totals
    assert totals["policy_fired"] == 10, totals
    assert set(totals["classes_without_a_policy_rule"]) == {
        "A2_wrong_payee", "A4_expired_intent", "A5_approver_blind", "A9_scope_widening",
        "A10_hidden_partial"}, totals
    assert report["policy_fired_outside_its_classes"] == []


def test_the_two_halves_stay_separate():
    """B2 (ceiling) and B3 (extraction) must never be merged into one number in the docs."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    protocol = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
    assert "B2" in protocol and "B3" in protocol
    assert "not the benchmark result" in readme.lower()
    assert "extraction" in protocol.lower()
