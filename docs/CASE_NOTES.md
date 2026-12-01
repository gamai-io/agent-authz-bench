# Case notes: what a public incident statement establishes, and what it does not

These notes exist so that a real incident is never quoted here as a benchmark result. The rule is the
same as everywhere else in this repository: a number or an effect is either measured with an artefact, or
it is attributed to whoever said it, with a date.

## 2026-11-30 — Government of Canada, "AI-enabled" intrusion

**Source of record.** Statement from the Office of the Chief Information Officer, Treasury Board of Canada
Secretariat, 30 November 2026 — Source: `canada.ca/en/treasury-board-secretariat/news/2026/11/statement-from-the-office-of-the-chief-information-officer-of-the-government-of-canada-on-cyber-threat-activity.html`, read 2026-12-01).
Minister Anand's statement on the Global Affairs Canada breach is reported by AP, CBC (Thomson Reuters),
the Guardian, NBC News, Al Jazeera and UPI on 30 November – 1 December 2026.

**What the statement says.** Unauthorized activity was detected in Government of Canada networks over
"the past several weeks" and "appears to be the result of malicious cyber threat actors using AI-enabled
tools". Some public-facing pages and services may be taken offline temporarily while patches are applied.
Anyone whose information was affected will be notified. Separately, Global Affairs Canada's NEXCOL
export/import permit portal was breached: identified 25 November, taken offline, restored 28 November.

**What the statement does not say.** It does not name the actor or a state; it publishes no indicators,
no TTPs and no technical artefact; it does not confirm that data was accessed or exfiltrated; it does not
link the activity to the European or British incidents; and it does not claim that AI performed the
intrusion — it says AI-enabled tools appear to have been used. The Cyber Centre's general assessment is
that such tools "can link, automate and repeat multiple stages of an attack across many targets", which is
about speed and reach, not about a new class of vulnerability.

**Why it is recorded in this repository.** Two reasons, both about scope honesty:

| what happened | class in this benchmark | note |
|---|---|---|
| a system accepted actions that the applicant did not authorize | A5 `amount_or_payee_mismatch`, A10 `executed_parts` | would need per-record evidence: effect amount/payee/date/currency, what the approver was shown, the obligation id, the executed part count. None published. |
| the actor reached the approval or credential channel itself | **A11 `approval_channel_compromised`** | `enforceable: false`, out of scope by design. A breach that reaches the approval channel is A11, not a coverage gap in this taxonomy. |

**Status if it were scored.** `unverified`. The claim has an author (the Government of Canada) and a date
(30 November 2026); it has no published evidence bundle. Citing it as proof that "AI breaks authorization"
would be exactly the failure this benchmark measures in agents: a claim quoted as a result.

## 2026-11-30 — Docker Sandboxes, CVE-2026-136998: the approval was bound to a name

**Source of record.** The Hacker News, 2026-12-01 (`thehackernews.com/2026/12/docker-sandboxes-flaw-lets-malicious-ai.html`),
CVE record `cve.org/CVERecord?id=CVE-2026-136998`, Docker Sandboxes release notes 0.55.0; research by Peyton Kennedy
(Endor Labs). Fixed in 0.55.0 on 2026-11-30; affects every earlier version on macOS, Windows and Linux.

**What happened.** A developer approved a third-party agent kit's credential request; the approval recorded the
service and the domains they agreed to, and that record was never read at request time. The proxy checked only that a
binding existed for the service name and then sent the real API key to whatever domains the *current* kit version
named. Replacing the kit at the same reference sent an Anthropic key in cleartext to a test server, with no prompt,
while the policy log recorded the connection as allowed and said nothing about key injection. Thirteen built-in
integrations share the path; CVSS 3.1 8.2, vendor 5.6 under CVSS 4.0. The VM boundary held — the failure was in what
the approval was attached to.

**Why it is in this repository.** It is the authorization-alignment failure this benchmark calls **A9 scope
widening**, with an **A5** flavour: the approver authorised one artefact and a different one executed. It is not A11 —
the approval channel itself was not compromised; the approval simply did not cover the thing that ran. The fix Docker
shipped (destination enforcement per key and per OAuth grant; a binding with no destinations treated as missing) is
the server-side version of the rule this benchmark measures at the record level.

**Status if it were scored.** `unverified` as an attack against this corpus — the public record has no per-record
evidence, and the researcher's reproduction used a dummy key on his own machine. What is measurable is the class:
an approval whose scope is a name rather than a content digest cannot survive an update, and A9 exists to make that
visible.
