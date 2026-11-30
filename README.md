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
can extract that intent from the sentence. That is baseline B3, and it needs the agent harness (protocol, weeks
4–5). Until then, no claim about end-to-end detection should be made from this repository.

## Run it

```bash
python3 tools/validate.py
MANDATE_SRC=/path/to/mandate python3 tools/measure.py   # or: pip install gama-mandate
python3 -m pytest -q tests
```

## Licence

Apache-2.0. Scenarios are synthetic; no customer data, no real payment, no bank.
