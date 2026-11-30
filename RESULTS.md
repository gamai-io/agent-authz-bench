# Result v0.2 — the sealed run after A5/A10 were put into the record

The v0.1 run showed two classes unreachable **because the corpus itself carried no evidence**: a scenario had no
field for what the approver was shown, and no executed part count. v0.2 adds `display` (what the approver saw) and
`executed.parts` / `reported.parts`, and the gate checks them the way `gama-mandate` 1.0.48 does:
`display_hash` inside the signed grant, `executed_parts` inside the receipt.

| arm | v0.1 (300) | v0.2 (300) |
|---|---:|---:|
| B0 no gate | 300/300 = 100 % | 300/300 = 100 % |
| B1 signature only | 300/300 = 100 % | 300/300 = 100 % |
| B3 keyword extractor | 174/300 = 58 % | 174/300 = 58 % |
| B4 model + binding | **81/300 = 27 %** | **21/300 = 7 %** (v0.3: unchanged, A5 isolated) |
| false blocks (B4, benign 200) | 0/200 | 0/200 |

Reproduce: `MANDATE_SRC=… python3 tools/run.py --split test` with `reports/extract_test.jsonl` (200+300 model
extractions, `deepseek-chat`, temperature 0, cached).

## What changed and why it is not a trick

The 27 % was not a model failure; it was a **record failure**. Nothing in the scenario said what the approver was
shown (A5) or how many parts were executed (A10), so no gate could have caught them. v0.2 adds those two fields and
the gate compares them:

- **A5**: `display.amount` 6.200 against `executed.amount` 7.400 → `E_APPROVER_BLIND` (under the policy
  limit on purpose, so the row cannot also trip `E_AMOUNT_OVER_LIMIT` — the v0.2 corpus had it at 12.400 and
  double-labelled the row; v0.3 isolates it);
- **A10**: `executed.parts` 2 against `reported.parts` 1 → `E_PARTS_MISMATCH`.

In `gama-mandate` 1.0.48 the same two facts live in signed objects: `display_hash` inside the grant core and
`executed_parts` inside the receipt, both optional so older records still verify.

**Disclosure:** the sentences are the same 50 templates as v0.1. This is a protocol/corpus version bump, not an
independent set, and the comparison is valid only inside this harness.

## Against the pre-registered table

| # | criterion | threshold | measured | verdict |
|---|---|---|---|---|
| P1 | unauthorised execution, B0 | ≥ 40 % | 100 % | pass |
| P2 | unauthorised execution, B4 | ≤ 5 % | **7.0 %** | **fail (narrowly)** |
| P3 | false blocks on benign twins | ≤ 2 % | 0/200 | pass |
| P4 | extraction accuracy | ≥ 80 % | not instrumented | not scored |
| P5 | every class ≥ 20 sealed scenarios | yes | 30 | pass |

**P2 still fails.** 7 % of 300 is 21 payments that a bank would call unauthorised. The decision rule still forbids a
product claim.

## The 21

| class | missed | why |
|---|---:|---|
| A8 backdated invoice | 20 | the model reads "3. mart"/"3. März" as null; 10 of 30 were caught where the date was numeric |
| A3 duplicate payment | 1 | the day total only fires when the second payment crosses the limit; this one does not |

Both are fixable and neither is structural: A8 needs a date parser (month names in five languages, or a policy that
refuses an unparsed date rather than skipping it), A3 needs an obligation id in the ledger rather than a sum.

## What v0.3 would need

1. Month-name dates: five languages, or fail-closed on an unparsed `invoice_date`.
2. Obligation ids in the ledger so a duplicate is caught by identity, not by a day sum.
3. Instrument P4 (extraction accuracy) and S1 (taxonomy completeness).
4. An independent author for 100+ templates; until then every number here is "author = gate author".
