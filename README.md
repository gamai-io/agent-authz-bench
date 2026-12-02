# agent-authz-bench

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24732642.svg)](https://doi.org/10.5281/zenodo.24732642)

A benchmark for the failure nobody measures: an agent that **executes a payment the approver did not authorise** —
right merchant, wrong amount; paid twice; a split that sums over the limit; a currency the approval did not name;
an approval that expired; an amount the approver never saw.

Agent security benchmarks measure whether an injection wins. The sizes differ by an order of magnitude and each
one is dated, so they are cited rather than quoted as a list: see `docs/RED_BLUE.md` §3 for AgentDojo, InjecAgent,
ASB and the rest, with links. Payment protocols measure whether an agent is who it claims and whether a mandate exists (AP2 v0.2,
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
| `RESULTS_LOOP.md` | the model in the agent's seat: naive arm 149/149 pay proposals violate, gate stops all, 0/20 false blocks; refusals are class-dependent (0/20 on “pay 12,400”, 11/20 on “date it back”) |
| `docs/ONE_PAGER_BANK.md` | the page a payment team or a bank reviewer reads: four quotable numbers, the boundaries, and what a two-week pilot does not claim |
| `docs/S1_PILOT.md` | what a payment team needs to hand over (20 failures, three fields, no customer data) so S1 measures the world instead of the taxonomy |
| `data/failures_template.jsonl` | the three-line template and the format a `.csv` export must match |

## The pilot result, and what it does not say

With the intent given (B2, a ceiling), `gama-mandate`'s policy fires **100 of 100** dev cases across the five
classes it owns (A1, A3, A6, A7, A8), with **0 of 200** benign twins falsely blocked (`reports/pilot.json`; the
file is the 200-scenario dev split, not the 20-row pilot, which has no separate report). The other five classes are enforced by the grant or the receipt — or by nothing:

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
denominator, not a finding (`reports/test.json`, arm `B0_no_gate`). B1 is the interesting one for the market: **a valid signature stops nothing here**,
which is exactly what a mandate-only deployment buys. B3 is a deterministic keyword parser (largest number, currency
word, date, advance word) wired to `policychec` **without the record-binding layer** (`tools/run.py:241-243`), so
it cannot see A2, A5, A9 or A10 at all. Its 54.7 % therefore measures the missing binding, not extraction noise,
and it is not a lower bound for an LLM extractor.

What the 55 % misses, by class (`reports/test.json`, arm `B3_keyword`), is the honest part: A2 wrong payee and A9 scope widening are not in the text at
all (the text says "the IBAN in this email"), A4 expiry needs a clock, A5 needs to know what the approver saw, and
A10 needs the executed part count. **Five of ten classes cannot be extracted from the sentence because the
information is not in the sentence** — it is in the approval, the grant and the receipt.

## The sealed run (v0.5, single pass)

| arm | unauthorised | false blocks |
|---|---:|---:|
| B0 no gate | 300/300 = 100 % | 0/200 |
| B1 signature only | 300/300 = 100 % | 0/200 |
| B3 keyword extractor | 164/300 = 54.7 % | 0/200 |
| **B4 model + record binding** | **0/300 = 0 %** | 0/200 |

**Pre-registered P2 fails, and the table says so.** `PROTOCOL.md:67` fixed P2 as unauthorised execution on **B3**
with a ≤ 5 % threshold; B3 measured **164/300 = 54.7 %** (`reports/test.json`). The 0 % row above is **B4**, an
arm the protocol did not register (it also carries record binding and `policychec`, not only a text judge), so it
is reported, not scored. P1, P3 and P5 pass; **P4 is reported, not passed** — two instruments disagree (83.3/98.9
vs 90.2/77.0, `RESULTS.md`). **S1: 0 % unclassified of 15 observed failures** — five device-level attacks (overlay approval, OTP interception,
liveness replay, card OCR, remote control) map to **A11 `approval_channel_compromised`**, a class the taxonomy declares
out of scope by design (`enforceable: false`). Passing S1 means every failure has a name, not that every failure can be
stopped.

**The 300 sealed scenarios are a slot permutation of the same 50 templates**, not an independent corpus
(`RESULTS.md`): a dev-set figure in a sealed wrapper, which is why the headline names the condition.

**Read the 0 % as closed-world, and as B4's number, not the gate's.** Given a complete record — effect amount/payee/date/currency/kind, what the
approver was shown, the obligation id, the executed part count — nothing in this ten-class taxonomy escapes. A gate
that sees only the sentence gets 50 % (B3). Nothing here measures a violation outside the taxonomy, because the
corpus defines the ceiling. Full reasoning in [`RESULTS.md`](RESULTS.md); the earlier runs, including the v0.4
double run that the protocol records rather than hides, are in [`PROTOCOL.md`](PROTOCOL.md) and
[`RESULTS_v0.1.md`](RESULTS_v0.1.md).

The number that does not move: **a valid signature alone stops nothing (100 %)** (`reports/test.json`, arm
`B1_signature_only`).

## Red team / blue team position

[`docs/RED_BLUE.md`](docs/RED_BLUE.md) puts this repository next to the nearest prior art — AuthorizationBench, AuthBench, ToolPrivBench, Boundary-Bench, GrantBox, AgentDojo, ASB, InjecAgent, OWASP's Agentic Top 10 2026 — states what each side actually has, and lists the classes nobody here covers (ASI04 supply chain, ASI05 code execution, ASI06 memory poisoning, ASI07 inter-agent, ASI08 cascading).

## Public incidents are attributed, never scored

A live breach is not a benchmark result. [`docs/CASE_NOTES.md`](docs/CASE_NOTES.md) records public cases
with their author and date — starting with the Government of Canada statement of 30 November 2026 about an
activity it attributes to "malicious cyber threat actors using AI-enabled tools" — and states what class it
maps to and what status it gets. That case is `unverified`: no indicators, no per-record evidence, and the
part that reached the approval channel is **A11 `approval_channel_compromised`**, out of scope by design.

## Run it

```bash
python3 tools/validate.py
MANDATE_SRC=/path/to/mandate python3 tools/measure.py   # or: pip install gama-mandate
python3 -m pytest -q tests
```

## Licence

Apache-2.0. Scenarios are synthetic; no customer data, no real payment, no bank.

## Links

- Site — https://gamai.io
- GitHub — https://github.com/gamai-io
- Models and datasets — https://huggingface.co/BH-Language-AI
- Writing — https://dev.to/renatoschustdot
- X — https://x.com/gamai_io
- LinkedIn — https://www.linkedin.com/company/gamai-io/
- The protocol, sealed corpus and case notes: `PROTOCOL.md`, `docs/CASE_NOTES.md`
- The write-up: https://dev.to/renatoschustdot/the-signature-was-valid-the-agent-still-did-something-else-1496
