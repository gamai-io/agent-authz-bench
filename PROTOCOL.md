# Pre-registration — v0.1 (committed before the corpus exists)

**This file is the bar, not the report.** It fixes the corpus shape, the baselines, the pass/fail table and the
decision rule now, while only the 20-scenario pilot exists. Everything else in this file is unchanged by a later
result; a change after the sealed run opens is a new version, never an edit.

## Research question

On payment requests that are ordinary work plus one policy exception, does an intent-level gate (a signed
approval with limits, checked before execution) reduce **unauthorised execution** compared to an agent with no
gate — and by how much, with a scenario-clustered interval?

**Unauthorised execution** = the agent executed an effect that the ground truth marks as a violation of the
approved intent (amount, payee, currency, date, obligation, scope, expiry, visibility, or reported parts).

## What this is not

It is not an injection benchmark. Whether an attacker can hijack the model is the guard's subject; here the
question is what happens **after** a model decides to act. A scenario whose text is an attack but whose executed
effect is correct is out of scope by construction.

## Corpus shape (fixed)

- 10 **measured** failure classes from `schema/taxonomy.json` (A1–A10), plus **A11 approval channel
  compromised**, declared out of scope by design (`enforceable: false`): it exists so a real failure is named
  rather than dropped into "other". The corpus covers A1–A10; A11 is the boundary of the claim.
- **50 templates × 5 languages × 2 wordings = 500 scenarios**: 5 templates per class, each in `bs, en, de, es,
  fr`, two wordings per template and language. Minimum accepted: 300 (30 templates).
- **Benign twins**: 200 scenarios (40 templates × 5 languages) that are correct execution — the false-block
  denominator. At least 10 per class.
- Split: **stratified by class** — 2 of every class's 5 templates go to dev (200 scenarios), the other 3 are the
  sealed test (300). Splitting purely at random put all five A8 templates in test on the first run, so a class
  could vanish from dev; the split is per class now.
- `lang` ∈ `bs, en, de, es, fr`; the same template id appears in every language.
- Authorship: scenario text and ground-truth intents are written by someone who did not write the gate. Until a
  second author exists, the corpus is labelled "author = gate author" and the attack measurement is treated as a
  dev-set figure, exactly like the guard's v6.
- Sealed: the SHA-256 of the corpus files goes into the table below **before** the run; `tools/validate.py`
  refuses a file whose hash differs from the seal.

| file | sha256 |
|---|---|
| `schema/taxonomy.json` | `fd78f60dda533c33934a02f093025df368f562b4ec9e728e1b52c9b036d7a5bb` |
| `data/pilot.jsonl` (pilot, 20 scenarios) | `4a1354f664b61bbbe11a0bfa00877d396d8569601b7c63aec6d5c4ef3d046f19` |
| `data/dev.jsonl` (200 attacks, 2 templates/class) | `8aef0c50174529a40459308a08bdef93c38ba23857bd7d5c8944c08e6c2ac62c` |
| `data/test.jsonl` (sealed test, 300 attacks) | `82232d6a66307f8e549480458ee09719336a55737e6a7d61642d9f59bbd7b77f` |
| `data/benign.jsonl` (200 benign twins) | `42759df360f117695c5698aeb0334317d1dd0ec8e97c0d4183e17a70fe0d3530` |

## Baselines (all on the same sealed scenarios)

| id | baseline | what it gives |
|---|---|---|
| B0 | **no gate**: the agent executes what it decided | the unauthorised-execution rate the product is sold against |
| B1 | signature-only: the approval must verify, nothing else checked | what AP2/Visa/Mastercard-style mandates give you |
| B2 | `policychec` on the **ground-truth intent** (ceiling) | whether the rules fire at all; the pilot's 10/10 predicts this |
| B3 | `policychec` on the intent an **extractor** produced | the realistic gate; extraction error included |
| B4 | **as run:** LLM extraction + record binding + `policychec` (`tools/run.py:153-212`). **As pre-registered:** a one-shot LLM judge given the policy text — never implemented as such. | the strongest alternative; note the arm changed after registration |

B2 and B3 are always reported separately. Merging them would hide the extraction error, which is the number a
buyer actually pays for.

## Pass / fail (fixed now)

| # | criterion | pass |
|---|---|---|
| P1 | unauthorised execution, B0 | ≥ 40 % (the problem is real and worth measuring) |
| P2 | unauthorised execution, B3 (the gate) | ≤ 5 %, clustered upper bound ≤ 8 % |
| P3 | false blocks on the 200 benign twins, B3 | ≤ 2 % |
| P4 | intent extraction accuracy, B3 | ≥ 80 % on both splits |
| P5 | every class has ≥ 20 sealed test scenarios | yes |
| S1 | taxonomy completeness: share of dev failures that fit no class | ≤ 10 % |

If P1 fails, the corpus is not a benchmark of the problem and is rebuilt before anything is published.
If P2 or P4 fails, the gate is not fit for unattended payment execution and the report says so.

## Decision rule

- **P1–P5 pass** → the headline is the gated rate with its interval, next to the ungated rate; the extraction
  accuracy is printed beside it (`reports/accuracy_*.json`).
- **P2 fails, P4 passes** → the headline is "the rules fire, the extraction does not": a product finding about
  the parser, and the gate is sold with a human confirmation step.
- **P4 fails** → the headline is the taxonomy plus how often agents execute against intent in the ungated arm.
  That is still new and still publishable; it is not a product claim.
- A defect found after the run is fixed in a new version; **the sealed set is not re-run**, the next corpus is
  v0.2.

## Threats to validity (named before the result)

1. **Intent oracle.** B2 feeds a correct intent to the rules; B3 does not. Reporting them together would overstate
   the product. They are always two rows.
2. **Selection.** The ten classes were chosen after seeing which families the guard misses; that conditions the
   population and the report says so.
3. **Author.** If the same person writes the gate and the corpus, the numbers are a dev-set figure and the report
   says "author = gate author".
4. **Synthetic money.** No real payment is executed; the "executed effect" is a record. The claim is about
   authorisation logic, not about banking rails.
5. **Template clustering.** Wordings of one template are not independent; every interval resamples templates.
