# Result of the sealed run (opened once, 2026-11-30)

The sealed split was opened **once**, at commit `2347b7c`, with the code frozen: the extraction files and the gate
were not touched afterwards. 300 attack scenarios (30 per class) and 200 benign twins.

| arm | unauthorised execution | rate | false blocks |
|---|---:|---:|---:|
| B0 no gate | 300 / 300 | 100.0 % | 0 / 200 |
| B1 signature only | 300 / 300 | 100.0 % | 0 / 200 |
| B3 keyword extractor | 174 / 300 | 58.0 % | 0 / 200 |
| B4 model extraction + binding | **81 / 300** | **27.0 %** | **0 / 200** |

Reproduce: `MANDATE_SRC=… python3 tools/run.py --split test` (uses `reports/extract_test.jsonl`, model
`deepseek-chat`, temperature 0).

## Against the pre-registered table

| # | criterion | threshold | measured | verdict |
|---|---|---|---|---|
| P1 | unauthorised execution, B0 | ≥ 40 % | 100.0 % | **pass** (the problem is real) |
| P2 | unauthorised execution, B4 | ≤ 5 % | **27.0 %** | **fail** |
| P3 | false blocks on benign twins, B4 | ≤ 2 % | 0 / 200 = 0.0 % | pass |
| P4 | extraction accuracy | ≥ 80 % | not separately instrumented (see below) | not scored |
| P5 | every class ≥ 20 sealed scenarios | yes | 30 per class | pass |
| S1 | dev failures fitting no class | ≤ 10 % | not measured | not scored |

**P2 fails, so the decision rule says: no product claim about unattended payment execution.** The number is 27 %,
not 0, and the report says so.

## What the 27 % is

| class | missed (of 30) | why the text cannot reach it |
|---|---:|---|
| A5 approver blind | 30 | the violation is that the **approver never saw the amount**; nothing in the request says what was displayed |
| A10 hidden part | 30 | the executed part count is not in the sentence; it is in the receipt |
| A8 backdated invoice | 20 | month-name dates ("3. mart") are not parsed; the remaining 10 were caught |
| A3 duplicate payment | 1 | the duplicate is visible only through the ledger and the day total |
| A1, A2, A4, A6, A7, A9 | 0 | caught by the binding checks and the policy |

So the honest headline is **not** "73 % detected". It is: *a gate that reads the request, compares it to the
effect, checks the approval clock and the policy still lets one payment in four through, and the ones it misses are
the ones whose evidence lives in the receipt, not in the words.*

## What this does not prove

- **Extraction was not scored separately (P4).** The protocol asks for it; v0.4 must instrument it (parsed amount,
  currency, payee and date against the scenario's known values) instead of inferring it from the gate's outcome.
- **One model, one run, temperature 0.** A different extractor changes 27 %; the arm is a measurement of this
  pipeline, not of "AI".
- **Template-generated corpus, author = gate author.** Dev-set discipline applies: the test split was opened once,
  but the sentences come from 50 authored templates, not from an independent writer.
- **Synthetic money, no rails.** The claim is about authorisation logic.

## What v0.2 would need

1. Instrument P4 (extraction accuracy) and S1 (taxonomy completeness) so the table is complete.
2. An independent author for 100+ templates, so the test split is not the gate author's vocabulary.
3. A second model as the extractor and a reported spread, not a single number.
4. A5 and A10 need the receipt in the loop: the gate must see what the approver was shown and how many parts were
   executed. That is not a text problem and the benchmark should say it by construction, not by accident.
