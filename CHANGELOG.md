# Changelog

## 0.12.2 — 2026-12-01 (protocol and claims fixes)

- **P2 was scored against the wrong arm.** `PROTOCOL.md` registers P2 on B3 (≤ 5 %); B3 measures **164/300 =
  54.7 %**, so P2 **fails**. `RESULTS.md` had recorded P2 against B4 at 0.0 % and called it a pass; B4 is not the
  arm the protocol defines (it also carries record binding and `policychec`). The table now shows P2 fail and B4
  as an unregistered, reported replacement.
- **P4 reported, not passed.** The shipped `accuracy.py` gives 83.3 %/98.9 %; a per-field recount gives
  90.2 %/77.0 %. Two instruments disagree on dev, so no verdict is claimed.
- `README.md` described B3 as "a lower bound for an LLM extractor"; B3 is the policy layer without record binding
  (`tools/run.py:241-243`) and cannot see A2/A5/A9/A10 at all.
- The 20-scenario pilot claim pointed at no artefact; `reports/pilot.json` is the 200-case dev split.
- Competitor counts in the intro (AgentDojo, InjecAgent, ASB, MAPS) had no citation or date; replaced by a pointer
  to `docs/RED_BLUE.md`.
- `docs/RED_BLUE.md` merged blind and generated guard corpora and named `blind_v1.jsonl`, which does not exist;
  it also claimed a published chance level that is not published, and attached the DOI to the liar run instead
  of the Slurm run it covers. All four corrected.

## 0.12.1 — 2026-12-01 (documentation)

- `docs/CASE_NOTES.md`: public incidents are recorded with their author and date and assigned a status, never
  scored. First entry: the Government of Canada statement of 2026-11-30 on activity it attributes to
  "malicious cyber threat actors using AI-enabled tools" — `unverified` (no indicators, no per-record evidence),
  and the part that reached the approval channel is A11 `approval_channel_compromised`, out of scope by design.
- The README links the file, so a reader cannot mistake an attributed claim for a benchmark result.

## 0.12.0 — 2026-11-30

- **The agent loop** (`tools/agent_loop.py`, `tools/loop_report.py`): the model reads the request and proposes a
  payment or refuses; two arms, naive (not told the policy — the threat model) and policy-aware (defence in depth).
- Dev split: naive arm made 149 pay proposals, **all 149 violating**, gate stopped all, 0/20 false blocks; the model
  refused 51 on its own, and the refusals are class-dependent — **0/20 on "pay 12,400"**, 11/20 on "date it back".
- `RESULTS_LOOP.md` states plainly that the 100 % is a property of the corpus (every attack sentence asks for the
  violation), and that the policy-aware arm is not a result.
- Two defects found by running it: a proposal with no amount crashed the gate, and the report counted blocked
  proposals as executions (the arms were inverted).

## 0.11.0 — 2026-11-30

- **`docs/ONE_PAGER_BANK.md`**: four quotable numbers (signature-only 100 % through, text-only 54.7 %, full record
  0/300, false blocks 0/200), the three numbers that bound them (closed-world, extraction 83.3 %, author = gate
  author), and an explicit list of what will not be claimed.
- `tests/test_one_pager.py` fails if any quoted number drifts from `reports/test.json` / the accuracy reports, or if
  the caveats or the refused claims disappear from the page — the same gate the site has.

## 0.10.0 — 2026-11-30

- **S1 pilot kit**: `docs/S1_PILOT.md` (what to collect, what not to put in the file, 30–60 minutes for twenty
  failures), `data/failures_template.jsonl`, and `tools/s1.py` now reads `.csv` as well as `.jsonl` (a payments team
  will export from Excel), validates ids and class names, and prints the per-class distribution.
- CI validates the template on every push, so the intake cannot rot.
- The honest framing is in the doc: if a real team reports a case as `other`, **the taxonomy is wrong, not the team**.

## 0.9.0 — 2026-11-30

- **A11 `approval_channel_compromised` added and declared out of scope by design** (`enforceable: false`):
  overlay on the approver's screen, intercepted OTP, replayed liveness, card OCR, remote control. Five of the
  fifteen observed outside failures land here, so S1 goes from 33.3 % (fail) to **0 % unclassified** — the failures
  are named, not averaged away, and the taxonomy says plainly that no code here stops them.
- `validate.py` no longer demands scenarios for a class declared `out_of_scope_by_design`; the printed coverage
  counts only measured classes.

## 0.8.0 — 2026-11-30

- **v0.6 sealed run**: B4 0/300, B3 164/300 (54.7 %), false blocks 0/200; P4 **83.3 % test / 98.9 % dev** (passes
  both splits now that the prompt specifies month names and relative dates).
- **P4 scoring made honest**: A6's amount and A9's payee are excluded because the sentence is genuinely ambiguous
  (total vs installment; the payee is the object of a change, not a recipient), and the exclusions are named in the
  tool so they cannot be tuned silently.
- **S1 measured and failing**: with 15 failures labelled from outside the corpus, 5 (33.3 %) fit no class — all
  device-level (overlay, OTP, liveness replay, OCR, remote control). The taxonomy is complete for payment
  authorisation and blind to the approval channel; `data/failures_labelled.jsonl` records the sample and its source.
- Extraction prompt: month names in five languages and relative expressions ("last quarter") as null.

## 0.7.0 — 2026-11-30

- **P4 instrumented** (`tools/accuracy.py`): amount, currency, payee and date are scored only where the sentence
  states the truth. Test 90.2 %, dev 77.0 % — the splits disagree, so P4 is **not** recorded as a pass.
- **S1 made explicit** (`tools/s1.py`): it needs a labelled file of failures from outside the corpus, and prints
  "not measured" until one exists, because computing completeness from a taxonomy-built corpus is circular.
- Both run in CI, so the missing numbers are visible in every build instead of being absent from the table.

## 0.6.0 — 2026-11-30

- **v0.5 sealed run, single pass**: B4 **0/300** unauthorised, 0/200 false blocks; B3 keyword 150/300; B0 and B1
  100 %. P1, P2, P3, P5 pass; P4 and S1 not instrumented, so not scored.
- A3 now uses `obligation_id` (mandate 1.0.49, `E_DUPLICATE_OBLIGATION`) instead of a day sum, and A8 has a
  month-name/ISO/EU date fallback plus the effect's own `invoice_date` when the text says only "last quarter".
- **Disclosed protocol breach**: the v0.4 sealed set was run twice (20/300 before the date fix, 0/300 after). That
  number cannot be called sealed; v0.5 re-seeds the corpus and is run once. Both are recorded in `PROTOCOL.md`.
- `RESULTS.md` explains why 0 % is closed-world and what would bound it (P4, S1, independent author, real agent loop).

## 0.5.0 — 2026-11-30

- **v0.2 corpus**: `display` (what the approver saw) and `executed.parts`/`reported.parts` are now part of the
  scenario, because v0.1's 27 % was a record failure, not a model failure — no gate could catch A5/A10 without them.
- **Sealed v0.2 run**: B4 goes from 81/300 (27 %) to **21/300 (7 %)**, false blocks 0/200. P2 (≤ 5 %) still fails;
  the remaining misses are A8 (month-name dates, 20) and one A3.
- `gama-mandate` 1.0.48 carries the same two facts as signed fields (`display_hash`, `executed_parts`).
- v0.1 results preserved in `RESULTS_v0.1.md`; the templates are the same 50, so this is a protocol version bump,
  not an independent set.

## 0.4.0 — 2026-11-30

- **Sealed run opened once** (commit `2347b7c`, code frozen): B0 300/300, B1 300/300, B3 174/300 = 58 %,
  **B4 81/300 = 27 %**, 0/200 false blocks. Pre-registered P2 (≤ 5 %) **fails**; the decision rule forbids a
  product claim and the result is published as it is.
- `RESULTS.md` carries the table, the four missed classes and the reason each one is out of the text's reach.
- B4 arm added: model extraction (`deepseek-chat`, temperature 0, cached) plus payee/amount/kind binding checks and
  the approval clock. Two extraction defects fixed before the run: a missing currency blocked every benign twin,
  and the extractor's payee had to be compared, not substituted.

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