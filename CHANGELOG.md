# Changelog

## 0.2.0 — 2026-11-30

- **Corpus built**: 500 attack scenarios (10 classes × 5 templates × 5 languages × 2 wordings) and 200 benign
  twins, all template-generated from authored banks and labelled `authorship: template` in every row.
- **Stratified split**: 2 of every class's 5 templates in dev (200), 3 sealed for test (300). A first, purely
  random split put all five A8 templates in test, so a class could vanish from dev — the split is per class now.
- **Sealed**: SHA-256 of dev, test and benign pasted into `PROTOCOL.md`; a test fails if the file and the seal
  disagree.
- **Dev ceiling measured**: the policy fires **100/100** on the five classes it owns and **0/200** benign twins
  are falsely blocked.
- Validator now handles benign rows and multiple files; `measure.py` reports benign false blocks.

## 0.1.0 — 2026-11-30

- First version: taxonomy of ten authorisation-failure classes, scenario schema, 20 pilot scenarios (10 classes ×
  English + Bosnian), validator that refuses label/mechanism disagreement, and the ceiling measurement (policy
  fires 10/10 on the five classes it owns; five classes belong to the grant or the receipt).
- Pre-registration: corpus shape, baselines B0–B4, pass/fail table P1–P5 + S1, decision rule and five named
  threats to validity.
