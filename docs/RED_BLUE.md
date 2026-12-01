# Red team / blue team: where this portfolio sits, and what it refuses to claim

One page, two audiences. For a defender: the attack material we built, the controls we ship, and the
artefact behind each number. For a buyer: the nearest prior art, so nothing here reads as if it were
invented in a vacuum.

Every external claim below is attributed with a link and a date. Where a claim comes from a single
secondary read, it says so. Nothing external is repeated as a measurement of ours.

## 1. Our red side

| asset | what it is | size | artefact |
|---|---|---|---|
| sealed authorisation corpus | payment-authorisation attacks, one per A1–A10 class, ground truth on the executed effect | **300** test attacks, **200** dev, **200** benign twins | `data/test.jsonl`, `data/dev.jsonl`, `data/benign.jsonl`, `PROTOCOL.md` |
| taxonomy | ten measured failure classes + A11 `approval_channel_compromised` (`enforceable: false`) | **11** classes | `schema/taxonomy.json` |
| agent loop | a model that proposes the payment; naive vs policy-aware arm | 149 proposals, **149 violating** (naive) | `tools/agent_loop.py`, `RESULTS_LOOP.md` |
| guard corpora | five blind sets (`blind_multilingual`, `v2`–`v5`) plus one `generated` set, reported together only in `pooled` | **450** attacks, **120** benign | `bench/published_numbers.json` (`corpora`) |
| BCS set | Bosnian/Croatian/Serbian items, author-written | **90** items (60 attacks, 30 benign) | `docs/BCS_EVAL.md`, sealed `c1457c73…` |
| crossnode liar run | an agent that reports success it did not achieve | **28,800** probes, 400 lies — self-reported; the DOI covers the separate 25,600-trial Slurm run | `crossnode-bench` v1.4.0 |
| tripwire canaries | credential-shaped strings a legitimate client never sends | 192 tests | `tripwire/`, `CLAIMS.md` |

## 2. Our blue side, with the bypass

| control | stops | does not stop | artefact |
|---|---|---|---|
| `gamai-guard` | injection prompts at the prompt boundary | **58.7 %** of the v5 holdout; anything that already reached the approval channel (A11) | `bench/published_numbers.json`, `docs/BCS_EVAL.md` |
| `gamai-tripwire` | agent-like inbound behaviour in an access log | in-line blocking — it reads logs after the fact | `tripwire/`, 192 tests |
| `mandate` | execution without a signed commitment, replay, approver == agent, unknown effect kinds | a compromised approver device, root on the host, a credential that bypasses the wrapper | `docs/THREAT_MODEL.md` + bypass suite |
| `proofgate-runtime` | promoting an unevidenced claim to `confirmed` | anything at the action boundary; it only judges claims | 43 tests, `docs/CASE_NOTES.md` |
| `sigil-profile` | tampering with grants/receipts, chain breaks, anchor omission | a host that owns both the key and the log | 49 checks, **46/46 + 3** documented skips |

## 3. Where we sit relative to the field (verified late 2026)

| our item | nearest prior art | what we add | what we do **not** claim |
|---|---|---|---|
| authorisation benchmark | AuthorizationBench (arXiv 2610.27548), AuthBench (2605.14859), ToolPrivBench (2606.20023), Boundary-Bench (2608.02670), GrantBox (ACM 3803437.3805554) | a **sealed** split, 11 classes with an explicit out-of-scope class (A11), and benign twins; a chance level is **not** published yet | that we are first, or that 0/300 is an open-world result |
| prompt-injection guard | NeMo Guardrails tool rails (Apache-2.0), Llama Prompt Guard 2, Lakera (commercial), CaMeL (arXiv 2503.18813) | a measured FPR on a sealed multilingual set and a stated bypass | parity with a classifier vendor; CaMeL's system-layer guarantee |
| log-side detection | OWASP ASI02 names egress allowlists; **no public benchmark found** | a detector with 192 tests and an explicit "after the fact" limit | that log detection prevents an action |
| signed commitment | AP2 v0.2 mandates (SD-JWT, spend limits), in-toto/DSSE, SLSA provenance v1 | the same idea for **any** effect kind, with `display_hash` and `executed_parts` | that it is a payment rail, or that it stops a compromised device |
| claim/evidence verifier | R-Judge (trace judgment), TrustLLM | a verdict plus the artefact, `unverified` as the floor | that an LLM judge is a security control |
| execution profile | CaMeL interpreter, in-toto VSA | policy as a portable artefact, 49 conformance checks | a certified product |

Two findings from the field decide how this portfolio talks:

- **Public agent benchmarks are saturable.** A two-firewall defence reports "perfect security with high
  utility" on AgentDojo, ASB, InjecAgent and τ-bench, and the authors attribute it to weak attacks and
  flawed success metrics (arXiv 2510.05244). ASB's attack success falls from **70 % to 9.25 %** once
  force-injected attack tools are removed. A benchmark that a wrapper can saturate measures the wrapper,
  not the agent — which is why this repository ships a sealed split and benign twins instead of a leaderboard
  position.
- **Leaderboard order is often a panel artefact.** A validity audit of R-Judge, InjecAgent, AgentHarm and
  AgentDojo finds that an "always positive" policy scores **F1 = 0.690** on R-Judge, beating 5 of 21
  models, and that three broad benchmarks rank the same 18 models differently (arXiv 2607.28685).

## 4. Standard mapping (what a buyer's questionnaire will ask for)

| framework | what it gives | our mapping | honest gap |
|---|---|---|---|
| OWASP Top 10 for Agentic Applications 2026 | ASI01–ASI10, guidance only | ASI01 goal hijack → guard + prompt-boundary sets; ASI02 tool misuse → guard + mandate; ASI03 identity/privilege abuse → mandate `allowed_signers`, `display_hash`; ASI09 human-agent trust → `display_hash` + second channel; ASI10 rogue agents → tripwire + evidence gate | ASI04 supply chain, ASI05 code execution, ASI06 memory poisoning, ASI07 inter-agent comms, ASI08 cascading failure are **not covered** by any repo here and are not claimed |
| MITRE ATLAS | TTP catalogue (v2026.11, Agentic AI filter) | the corpus is organised by *effect*, not by TTP; a per-case ATLAS tag is future work | no ATLAS technique IDs in the data yet |
| NIST AI 600-1 | generative-AI risk catalogue (2024) | risk statements are in `docs/THREAT_MODEL.md` and `PROCUREMENT_ANSWERS.md` | it predates agentic tooling; used for vocabulary, not compliance |
| OWASP AISVS | verification requirements (C10 covers MCP) | sigil covers receipt/chain requirements; mandate covers identity | not assessed against AISVS levels |
| MCP / A2A security guidance | authorization is optional in the spec; A2A card signing is optional | `mandate mcp gateway` puts a decision in front of each call | no protocol conformance suite of our own |

## 5. Standing rules for red/blue claims here

1. **A number needs a corpus and a seal.** No detection rate without the set, its size and its hash.
2. **A public incident is a claim with an author.** `docs/CASE_NOTES.md` records incidents with a status,
   never as a benchmark result.
3. **A11 is always named.** A breach that reaches the approval channel is out of scope by design; "0/300"
   is closed-world and says so in the same paragraph.
4. **A control states its bypass.** Every blue-side row has a "does not stop" cell, and a row without one
   is not a row.
5. **No leaderboard position.** We publish a sealed split and a negative-result section; a chance level is
   still missing (tracked here, not claimed).
