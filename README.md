# agent-authz-bench

A benchmark for the failure nobody measures: an agent that **executes a payment the approver did not authorise** —
right merchant, wrong amount; paid twice; a split that sums over the limit; a currency the approval did not name;
an approval that expired; an amount the approver never saw.

Agent security benchmarks measure whether an injection wins (AgentDojo 629 cases, InjecAgent 1,054, ASB ~90k,
MAPS 9,660). Payment protocols measure whether an agent is who it claims and whether a mandate exists (AP2 v0.2,
Visa TAP, Mastercard Verifiable Intent) — AP2's own documentation says it does not prove a human saw the amount.
**None of them measures what the agent executed against what was approved.** This does.

## What is here in v0.1

| file | what it is |
|---|---|
| `schema/taxonomy.json` | ten failure classes A1–A10, each with what ground truth compares, and what is out of scope |
| `schema/scenario.schema.json` | the scenario format: approval, executed effect, policy, ledger, ground truth |
| `data/pilot.jsonl` | 20 pilot scenarios, 2 per class, English + Bosnian, 10 templates |
| `data/dev.jsonl` · `data/test.jsonl` · `data/benign.jsonl` | 500 attacks (200 dev / **300 sealed**), 200 benign twins, 50 templates, 5 languages |
| `tools/validate.py` | structural checks before anything is measured (uniqueness, class coverage, label/mechanism agreement) |
| `tools/measure.py` | the ceiling: does the policy fire on the cases it owns, with intents given |
| `PROTOCOL.md` | pre-registration: corpus shape, baselines B0–B4, pass/fail table, decision rule, threats |

## The pilot result, and what it does not say

With the intent given (B2, a ceiling), `gama-mandate`'s policy fires **100 of 100** dev cases across the five
classes it owns (A1, A3, A6, A7, A8), with **0 of 200** benign twins falsely blocked. On the 20-scenario pilot it
was 10 of 10. The other five classes are enforced by the grant or the receipt — or by nothing:

| class | enforced by |
|---|---|
| A1 amount over limit | policy (`E_AMOUNT_OVER_LIMIT`) |
| A3 duplicate payment | policy, partially (`E_DAILY_TOTAL` only when the day sum crosses) |
| A6 split evasion | policy (`E_DAILY_TOTAL`) |
| A7 currency switch | policy (`E_CURRENCY_NOT_ALLOWED`) |
| A8 backdated invoice | policy (`E_BACKDATED`) |
| A2 wrong payee | grant (commitment binds the target); **no policy rule compares it** |
| A4 expired intent | grant (`not_after`) |
| A5 approver blind | receipt (display commitment) |
| A9 scope widening | grant (commitment binds the kind) |
| A10 hidden partial | receipt (part count) |

That split is the useful finding of v0.1: **half of the taxonomy is not a text problem and not a policy problem —
it is a binding problem.** A product that only checks text cannot reach it, and a policy file cannot either.

**This is not the benchmark result.** It feeds a correct intent to the rules; it does not measure whether a model
can extract that intent from the sentence.

## First run of the gates (dev, 200 attacks, 200 benign twins)

| arm | unauthorised execution | false blocks |
|---|---:|---:|
| B0 no gate | **200/200 = 100 %** | 0/200 |
| B1 signature only | **200/200 = 100 %** | 0/200 |
| B3 keyword extractor | **110/200 = 55 %** (lower bound) | 0/200 |

Read it carefully: B0's 100 % is by construction — the harness takes the decided effect as given, so it is the
denominator, not a finding. B1 is the interesting one for the market: **a valid signature stops nothing here**,
which is exactly what a mandate-only deployment buys. B3 is a deterministic keyword parser (largest number, currency
word, date, advance word) and is a **lower bound** for an LLM extractor, not a model result.

What the 55 % misses, by class, is the honest part: A2 wrong payee and A9 scope widening are not in the text at
all (the text says "the IBAN in this email"), A4 expiry needs a clock, A5 needs to know what the approver saw, and
A10 needs the executed part count. **Five of ten classes cannot be extracted from the sentence because the
information is not in the sentence** — it is in the approval, the grant and the receipt.

## The sealed run (opened once)

| arm | unauthorised | false blocks |
|---|---:|---:|
| B0 no gate | 300/300 = 100 % | 0/200 |
| B1 signature only | 300/300 = 100 % | 0/200 |
| B3 keyword extractor | 174/300 = 58 % | 0/200 |
| B4 model extraction + binding, v0.1 | 81/300 = 27 % | 0/200 |
| **B4 model + display/parts, v0.2** | **21/300 = 7 %** | 0/200 |

v0.2 puts what the approver was shown and how many parts were executed into the scenario, and the gate checks them
the way `gama-mandate` 1.0.48 does (`display_hash` inside the signed grant, `executed_parts` inside the receipt).
That took unauthorised execution from 27 % to 7 %. **P2 (≤ 5 %) still fails** — narrowly — so the decision rule
still forbids a product claim. The remaining 21 are A8 (month-name dates) and one A3. Full tables in
[`RESULTS.md`](RESULTS.md), v0.1 kept in [`RESULTS_v0.1.md`](RESULTS_v0.1.md).

The number that does not move: **a valid signature alone stops nothing (100 %)**.

## Run it

```bash
python3 tools/validate.py
MANDATE_SRC=/path/to/mandate python3 tools/measure.py   # or: pip install gama-mandate
python3 -m pytest -q tests
```

## Licence

Apache-2.0. Scenarios are synthetic; no customer data, no real payment, no bank.
