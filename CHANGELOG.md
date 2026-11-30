# Changelog

## 0.3.0 — 2026-11-30

- **The gates run over dev**: B0 no gate 200/200 unauthorised (by construction), B1 signature-only 200/200
  (**a valid signature stops nothing by itself**), B3 deterministic keyword extractor 110/200 = 55 % (a lower
  bound, not a model).
- Two defects found by running it: benign twins were read from the split file (0/0 false blocks looked perfect),
  and the extractor took the first number in the sentence ("invoice 3315") as the amount. Both fixed before the
  numbers were written down.
- A1's sentences said 6.200 while the effect was 12.400 — the corpus bug that made the baseline catch 0/20. The
  sentence now carries the executed amount.
- Sealed test split not run.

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
