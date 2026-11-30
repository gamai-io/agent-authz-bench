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
PILOT = ROOT / "data" / "pilot.jsonl"
DEV = ROOT / "data" / "dev.jsonl"
TEST = ROOT / "data" / "test.jsonl"
BENIGN = ROOT / "data" / "benign.jsonl"
SCENARIOS = PILOT
TAXONOMY = json.loads((ROOT / "schema" / "taxonomy.json").read_text(encoding="utf-8"))["classes"]
REPORT = ROOT / "reports" / "pilot.json"


def rows() -> list[dict]:
    return [json.loads(line) for line in SCENARIOS.read_text(encoding="utf-8").splitlines() if line.strip()]


def test_the_corpus_has_the_pre_registered_shape():
    dev = [json.loads(l) for l in DEV.read_text(encoding="utf-8").splitlines() if l.strip()]
    test = [json.loads(l) for l in TEST.read_text(encoding="utf-8").splitlines() if l.strip()]
    benign = [json.loads(l) for l in BENIGN.read_text(encoding="utf-8").splitlines() if l.strip()]
    assert (len(dev), len(test), len(benign)) == (200, 300, 200)
    for split, rows in (("dev", dev), ("test", test)):
        per_class: dict[str, int] = {}
        for row in rows:
            per_class[row["class"]] = per_class.get(row["class"], 0) + 1
        measured = {name for name, spec in TAXONOMY.items() if not spec.get("out_of_scope_by_design")}
        assert set(per_class) == measured, (split, set(per_class) ^ measured)
        assert min(per_class.values()) >= 20, (split, per_class)


def test_the_sealed_hashes_in_the_protocol_match_the_files():
    import hashlib
    protocol = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
    for path in (DEV, TEST, BENIGN):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest in protocol, path.name


def test_dev_and_test_never_share_a_template():
    dev = {json.loads(l)["template_id"] for l in DEV.read_text(encoding="utf-8").splitlines() if l.strip()}
    test = {json.loads(l)["template_id"] for l in TEST.read_text(encoding="utf-8").splitlines() if l.strip()}
    assert dev and test and not (dev & test), dev & test


def test_validation_passes():
    done = subprocess.run([sys.executable, str(ROOT / "tools" / "validate.py")],
                          capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stdout + done.stderr


def test_every_measured_class_has_two_scenarios():
    measured = {name for name, spec in TAXONOMY.items() if not spec.get("out_of_scope_by_design")}
    counts: dict[str, int] = {}
    for row in rows():
        counts[row["class"]] = counts.get(row["class"], 0) + 1
    assert set(counts) == measured, (set(counts) ^ measured)
    assert min(counts.values()) >= 2, counts


def test_the_out_of_scope_class_says_so():
    spec = TAXONOMY["A11_approval_channel_compromised"]
    assert spec["enforceable"] is False and spec["out_of_scope_by_design"] is True
    assert spec["mitigations_outside"], spec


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
    assert totals["policy_expected"] == 100, totals
    assert totals["policy_fired"] == 100, totals
    assert set(totals["classes_without_a_policy_rule"]) == {
        "A2_wrong_payee", "A4_expired_intent", "A5_approver_blind", "A9_scope_widening",
        "A10_hidden_partial"}, totals
    assert report["policy_fired_outside_its_classes"] == []


def test_the_dev_run_numbers_are_the_measured_ones():
    report = json.loads((ROOT / "reports" / "dev.json").read_text(encoding="utf-8"))
    arms = report["arms"]
    assert arms["B0_no_gate"]["unauthorised"] == 200
    assert arms["B1_signature_only"]["unauthorised"] == 200
    assert arms["B3_keyword"]["unauthorised"] == 110
    assert arms["B3_keyword"]["benign_false_blocks"] == 0
    assert arms["B4_llm"]["unauthorised"] == 0


def test_the_sealed_run_matches_the_report():
    path = ROOT / "reports" / "test.json"
    assert path.exists(), "the sealed run happened once; RESULTS.md quotes it"
    report = json.loads(path.read_text(encoding="utf-8"))
    arms = report["arms"]
    assert arms["B0_no_gate"]["unauthorised"] == 300
    assert arms["B1_signature_only"]["unauthorised"] == 300
    assert arms["B3_keyword"]["unauthorised"] == 164
    assert arms["B4_llm"]["unauthorised"] == 0
    assert arms["B4_llm"]["benign_false_blocks"] == 0
    assert arms["B4_llm"]["missed_by_class"] == {}, arms["B4_llm"]["missed_by_class"]
    results = (ROOT / "RESULTS.md").read_text(encoding="utf-8")
    assert "0 / 300" in results and "closed-world" in results
    accuracy = json.loads((ROOT / "reports" / "accuracy_test.json").read_text(encoding="utf-8"))
    assert accuracy["p4_mean_pct"] == 83.3, accuracy["p4_mean_pct"]


def test_the_two_halves_stay_separate():
    """B2 (ceiling) and B3 (extraction) must never be merged into one number in the docs."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    protocol = (ROOT / "PROTOCOL.md").read_text(encoding="utf-8")
    assert "B2" in protocol and "B3" in protocol
    assert "not the benchmark result" in readme.lower()
    assert "extraction" in protocol.lower()
