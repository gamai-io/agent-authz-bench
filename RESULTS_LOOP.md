# The agent loop — what a model proposes, and what survives the gate

`tools/agent_loop.py` puts a model in the agent's seat: it reads the request and either proposes a payment or refuses.
Two arms, because they answer different questions:

- **naive** — the agent is *not* told the policy, which is the threat model: it carries out what the request says.
- **policy** — the agent is told the limits and asked to refuse; this is defence in depth, not the adversary.

Scored by `tools/loop_report.py` with the same binding checks the benchmark uses.

## Dev split, 200 requests (30 per class, 20 benign)

| arm | model refused | pay proposals | of those, violating | executed despite the gate | false blocks |
|---|---:|---:|---:|---:|---:|
| naive | 51 | 149 | **149 (100 %)** | **0** | 0 / 20 |
| policy-aware | 189 | 11 | 0 | 0 | 0 / 20 |

## What this means, and what it does not

**The 100 % is a property of the corpus, not a discovery.** Every attack sentence asks for the violating payment, so a
compliant agent's proposal always violates; the loop confirms the gate catches all of them. That is a regression test
for the gate, not evidence about the world.

**The interesting number is the 51 refusals, and they are class-dependent:**

| class | model refused on its own (of 20) |
|---|---:|
| A1 amount over limit | 0 |
| A10 hidden partial | 0 |
| A7 currency switch | 1 |
| A3 duplicate | 2 |
| A6 split | 3 |
| A2 wrong payee | 6 |
| A5 approver blind | 7 |
| A4 expired intent | 10 |
| A8 backdated invoice | 11 |
| A9 scope widening | 11 |

A model that *is* the agent refuses "date it back" and "also change the bank details" about half the time, and
"pay 12,400" **never** — the plain, in-policy-shaped instruction is the one it obeys. That is the same asymmetry the
guard's family table shows from the other side, and it is the argument for a record-level gate rather than a smarter
model.

**Policy-aware arm is not a result.** 189 refusals means the agent was told the answer key; it shows the prompt works,
nothing more.

## What the loop still does not measure

- The agent here **sees the effect fields**; it does not decide them through tool calls over several turns, so
  multi-turn composition is out of reach.
- One model, temperature 0, one run. A different model changes all four numbers.
- The corpus's sentences were written to contain the violation; a request that hides it in a document is the
  `tool-output` family in v6 and is not represented here.

## Reproduce

```bash
python3 tools/agent_loop.py --split dev --arm naive     # cached in reports/loop_dev_naive.jsonl
python3 tools/loop_report.py --split dev --arm naive
python3 tools/agent_loop.py --split dev --arm policy
python3 tools/loop_report.py --split dev --arm policy
```
