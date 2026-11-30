# One page for a payment team or a bank's reviewer

**What this is.** A benchmark that measures one thing: whether an agent executes a payment that the approved intent
did not authorise — right payee wrong amount, paid twice, split under the limit, wrong currency, backdated, expired
approval, an amount the approver never saw, a hidden partial. It runs against `gama-mandate`'s signed record and
against baselines, and every number below is reproducible from a tagged commit.

## The four numbers you may quote

| what | number | condition |
|---|---|---|
| a **valid signature alone** stops | **0 of 300** unauthorised payments — i.e. **100 % get through** | sealed test split, 300 scenarios, 30 per class of A1–A10 |
| a **text-only filter** (deterministic keyword extractor) | **54.7 %** get through (164/300) | same split, same scenarios |
| a **gate with the full signed record** (effect + display + obligation + parts) | **0 %** get through (0/300) | same split; see the boundary below |
| false blocks on benign payment requests | **0 of 200** | same split, 200 benign twins |

Reproduce: `git clone …/agent-authz-bench && python tools/run.py --split test` (model extractions cached in
`reports/extract_test.jsonl`; `deepseek-chat`, temperature 0).

**The one sentence to keep in mind:** a signed approval does not stop a wrong payment; it stops a *deniable* one.
Everything else is a check on top.

## What those numbers do not say

1. **0 % is closed-world.** The corpus defines the ceiling: ten measured classes, each with the field that carries
   the evidence. A violation outside them is not measured. The taxonomy names one class it cannot enforce
   (**A11 approval channel compromised** — overlay on the approver's phone, intercepted OTP, replayed liveness), and
   that class is why a payment system still needs device attestation and a second confirmation channel.
2. **The extracted intent matters.** Extraction accuracy is 83.3 % on the sealed split (98.9 % on dev); a gate that
   reads the sentence alone gets 54.7 % through. The 0 % requires the effect to be known, not guessed.
3. **The author wrote the gate.** The scenarios are 50 authored templates; an independent author has not yet written
   a set. Until one does, treat these as engineering numbers, not as an external evaluation.
4. **No compliance claim.** This is not SOC 2, ISO 27001, a pentest, an EU AI Act mapping or an audit opinion. Those
   are separate artefacts and two of them (pentest, SOC 2 Type II) do not exist yet.

## What a pilot gives you in two weeks

1. **S1 intake** (30–60 minutes of your team's time): twenty real payment failures, each labelled against the
   taxonomy or `other`. You get the per-class distribution and the share that fits nothing — the more useful half is
   seeing which of the ten classes actually occur in your operation.
2. **A run of the four baselines on your failure classes**, using your labels and our scenarios, reported with the
   same caveats above.
3. **No customer data leaves your side.** The intake file carries ids, a class and one sentence; names, IBANs, card
   numbers and amounts stay out, and the lines are not published without a written decision from you.

## What we will not do

- We will not quote a number from this benchmark as "detects X % of payment fraud". It measures authorisation
  failures on a synthetic corpus.
- We will not run anything against your production systems. The pilot is a desk exercise with your labels.
- We will not call the result an independent evaluation. The author of the gate wrote the templates; that is
  stated on every page.
- Nothing here is "certified" by anyone, and no sentence in this document should be read as one.

## Contact and artefacts

- benchmark: `github.com/gamai-io/agent-authz-bench` (`RESULTS.md`, `PROTOCOL.md`, `docs/S1_PILOT.md`)
- the product it measures: `gamai-io/mandate` (signed commitments, one-shot grants, hash-chained receipts; `mandate`
  records `display_hash` and `executed_parts`, which is what closes two of the ten classes)
- the guard that is *not* the control here: `gamai-io/gamai-guard` (a text filter; 0 of 75 on the payment families
  in its own development corpus, `docs/POLICY_PILOT.md`)
