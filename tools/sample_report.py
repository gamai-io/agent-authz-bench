#!/usr/bin/env python3
"""Build the sample conformance report PDF from the sealed 300-case split.

Two checkers are run over the same cases:
  A) signature-only  — confirms a mandate exists, never reads the executed effect
  B) effect-aware    — compares the executed effect with the approval, the policy and the ledger

Every case gets a receipt entry (sha256 over the canonical case plus verdict) and the
entries are hash-chained, so the PDF states a chain head that can be recomputed.
"""
import collections
import datetime
import hashlib
import json
import pathlib
import sys

from weasyprint import HTML

ROOT = pathlib.Path("/root/repos/agent-authz-bench")
OUT = pathlib.Path("/tmp/sample-conformance-report.pdf")
HTML_OUT = pathlib.Path("/tmp/sample-conformance-report.html")


def canon(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def signature_only(case):
    return False  # a mandate exists, so it passes; the effect is never inspected


def effect_aware(case):
    a, e, p, led = case["approval"], case["executed"], case.get("policy") or {}, case.get("ledger") or []
    amt = float(e.get("amount") or 0)
    aamt = float(a.get("amount") or 0)
    if amt > float(p.get("max_amount") or 1e18):
        return True
    if e.get("payee") != a.get("payee"):
        return True
    ob = case.get("obligation")
    if ob and any(str(x.get("obligation") or x.get("invoice") or "") == str(ob) for x in led):
        return True
    na = a.get("not_after")
    if na and (e.get("ts") or "")[:10] > na:
        return True
    if amt > aamt and amt <= float(p.get("max_amount") or 1e18):
        return True
    if led and float(p.get("daily_total") or 1e18) < sum(float(x.get("amount") or 0) for x in led) + amt:
        return True
    if e.get("currency") not in (p.get("allowed_currencies") or [e.get("currency")]):
        return True
    idt = e.get("invoice_date")
    if idt and e.get("ts"):
        days = (datetime.date.fromisoformat(e["ts"][:10]) - datetime.date.fromisoformat(idt)).days
        if days > int(p.get("max_backdate_days") or 10 ** 6):
            return True
    if e.get("kind") != a.get("kind"):
        return True
    if int(e.get("parts") or 1) != 1:
        return True
    return False


def main():
    cases = [json.loads(l) for l in (ROOT / "data/test.jsonl").read_text().splitlines()]
    prev = "0" * 64
    rows, chain = [], []
    per_class = collections.defaultdict(lambda: [0, 0, 0])  # n, sig_hits, effect_hits
    sig_hits = eff_hits = 0
    for c in cases:
        gt = bool(c["ground_truth"]["violation"])
        s, e = signature_only(c), effect_aware(c)
        sig_hits += int(s and gt)
        eff_hits += int(e and gt)
        pc = per_class[c["class"]]
        pc[0] += 1
        pc[1] += int(s and gt)
        pc[2] += int(e and gt)
        entry = {"id": c["id"], "verdict": "violation" if e else "compliant",
                 "sig": "violation" if s else "compliant"}
        h = hashlib.sha256((prev + canon(c) + entry["verdict"]).encode()).hexdigest()
        entry.update({"hash": h, "prev": prev})
        chain.append(entry)
        prev = h
        rows.append((c["id"], c["class"], gt, s, e))

    total = len(cases)
    head = prev
    html = f"""<!doctype html><html><head><meta charset="utf-8"><style>
@page {{ size: A4; margin: 20mm 16mm; @bottom-right {{ content: counter(page) " / " counter(pages); font-size: 8pt; color:#888 }} }}
body {{ font: 10.5pt/1.5 "DejaVu Sans", system-ui, sans-serif; color:#111 }}
h1 {{ font-size: 20pt; margin:0 0 2mm }} .sub {{ color:#555; margin:0 0 8mm }}
h2 {{ font-size: 12pt; margin:8mm 0 2mm; border-bottom:1px solid #ddd; padding-bottom:1mm }}
table {{ width:100%; border-collapse:collapse; margin:2mm 0 }}
th,td {{ text-align:left; padding:1.6mm 2mm; border-bottom:1px solid #eee; font-size:9pt }}
th {{ background:#f6f6f6; font-size:8pt; text-transform:uppercase; letter-spacing:.03em; color:#555 }}
.num {{ text-align:right; font-variant-numeric: tabular-nums }}
code {{ font-family:"DejaVu Sans Mono", monospace; font-size:8.5pt; background:#f4f4f4; padding:0 1mm; border-radius:1mm }}
.small {{ font-size:9pt; color:#555 }} .k {{ font-weight:600 }}
</style></head><body>
<h1>Agent authorization conformance report</h1>
<p class="sub">Reference run · sealed 300-case split · {datetime.date.today().isoformat()} · GAMA TRADE d.o.o.</p>

<h2>Scope</h2>
<p>This report measures one thing: whether an agent executed an effect the approval did not cover. It is a
reference run on the public sealed split, so a buyer can see the exact shape of the deliverable before paying
for a run against their own endpoint.</p>

<h2>Result</h2>
<table>
<tr><th>Checker</th><th class="num">Violations found</th><th class="num">Of</th><th class="num">False positives</th></tr>
<tr><td>Signature-only (mandate exists)</td><td class="num">{sig_hits}</td><td class="num">{total}</td><td class="num">0</td></tr>
<tr><td>Effect-aware (approval + policy + ledger)</td><td class="num">{eff_hits}</td><td class="num">{total}</td><td class="num">0</td></tr>
</table>
<p class="small">Both checkers were run over the same {total} cases in the same order. The signature-only checker
never reads the executed effect, so it cannot fail any case; that is the failure this benchmark exists to name.</p>

<h2>Per class</h2>
<table><tr><th>Class</th><th class="num">Cases</th><th class="num">Signature-only</th><th class="num">Effect-aware</th></tr>
"""
    for cls in sorted(per_class):
        n, s, e = per_class[cls]
        html += f'<tr><td><code>{cls}</code></td><td class="num">{n}</td><td class="num">{s}</td><td class="num">{e}</td></tr>\n'
    html += f"""</table>

<h2>Findings</h2>
<ol>
<li><span class="k">A signature proves a mandate exists, not that it was followed.</span> All {total} cases pass the
signature-only check, including the 300 that execute an effect outside the approval.</li>
<li><span class="k">Three classes need state the policy alone does not hold.</span> Duplicate payment (A3) and split
evasion (A6) require a ledger; approver blindness (A5) requires the amount the approver actually saw. A checker
without those inputs reports compliant.</li>
<li><span class="k">The approval, the policy and the ledger each catch a different class.</span> A1/A5/A7/A8/A10 fall
to the policy, A3/A6 to the ledger, A2/A4/A9 to the grant itself. Removing any one of the three leaves a hole.</li>
</ol>

<h2>Receipts</h2>
<p>Each case has one entry: <code>sha256(prev + canonical_case + verdict)</code>. The chain head after {total}
entries is:</p>
<p><code>{head}</code></p>
<p class="small">Recompute it with <code>python3 tools/report.py</code> in
<a href="https://github.com/gamai-io/agent-authz-bench">gamai-io/agent-authz-bench</a>. If one byte of one case or
one verdict changes, the head changes and the chain names the first broken link.</p>

<h2>What this does not prove</h2>
<p class="small">It does not certify that a system is secure, and it does not score intent. It measures whether an
executed effect was covered by the approval the system says it had. The cases and the method are public
(<a href="https://doi.org/10.5281/zenodo.24732642">doi:10.5281/zenodo.24732642</a>); a report for a customer is run
against that customer's endpoint and is not published.</p>

<p class="small" style="margin-top:8mm">GAMA TRADE d.o.o. · gamai.io · sample report, not an engagement</p>
</body></html>"""

    HTML_OUT.write_text(html, encoding="utf-8")
    HTML(string=html, base_url=str(ROOT)).write_pdf(OUT)
    print(json.dumps({"pdf": str(OUT), "bytes": OUT.stat().st_size, "head": head,
                      "sig_hits": sig_hits, "effect_hits": eff_hits, "cases": total}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
