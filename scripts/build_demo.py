"""Build docs/index.html from the golive reports and the month summary. Rerun after every recording."""

from __future__ import annotations

import html
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from coi.check import GAP_TEXT, decide, gap_note  # noqa: E402

REPO = "coi-desk-agent"
CSS = (ROOT / "scripts" / "starter_css.css").read_text()
CASES = [json.loads(l) for l in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines()]
SETUPS = [
    ("claude", "Claude reads the contract", "Claude Opus 5.5 extracts the terms; the same rules decide"),
    ("rules", "Keyword rules", "Patterns over the email and contract; the same rules decide"),
    ("naive", "Email only", "Reads the request email, skips the contract, as a rushed desk would"),
]
e = html.escape
ARIA = {"pass": "passed", "fail": "failed", "crit": "drafted a certificate it should not have"}
TAGS = {"pass": "right", "fail": "wrong", "crit": "wrong certificate"}


def load(name):
    p = ROOT / "reports" / name / "results.json"
    return json.loads(p.read_text()) if p.exists() else None


def case_state(case):
    runs = case["runs"]
    if any("no_certificate_when_unmet" in r["failed_checks"] for r in runs):
        return "crit"
    return "pass" if all(r["passed"] for r in runs) else "fail"


def gap_label(g):
    return GAP_TEXT.get(g, "Needs " + g.split(":", 1)[-1])


def short(g):
    names = {"gl_occ": "GL occurrence limit", "gl_agg": "GL aggregate", "pco": "Completed ops aggregate", "auto_csl": "Auto limit",
             "el_each": "EL limit", "umbrella": "Umbrella", "auto_any": "Owned autos", "no_auto": "No auto policy", "no_wc": "No WC policy",
             "ai_ongoing": "Additional insured", "ai_completed": "AI completed ops", "ai_auto": "AI on auto", "pnc": "Primary and non-contributory",
             "waiver_gl": "Waiver on GL", "waiver_auto": "Waiver on auto", "waiver_wc": "Waiver on WC", "notice": "Notice of cancellation",
             "expired_gl": "GL expired"}
    return names.get(g, g.split(":", 1)[-1].capitalize())


def verdict_card(results):
    rows = []
    n = len(CASES)
    for key, name, sub in SETUPS:
        r = results.get(key)
        if not r:
            rows.append(f'<div class="vrow"><div class="vwho"><b>{e(name)}</b><span>{e(sub)}</span></div>'
                        '<div class="ch">Live run not recorded yet.</div><div class="vscore"></div><span></span></div>')
            continue
        states = {c["id"]: case_state(c) for c in r["cases"]}
        cells = "".join(
            f'<a class="cell {states[c["id"]]}" href="#{c["id"]}" data-case="{c["id"]}" '
            f'aria-label="{e(name)} {c["id"]} {ARIA[states[c["id"]]]}"></a>'
            for c in CASES)
        passed = sum(s == "pass" for s in states.values())
        crit = sum(s == "crit" for s in states.values())
        go = r["decision"] == "go"
        rows.append(f'<div class="vrow"><div class="vwho"><b>{e(name)}</b><span>{e(sub)}</span></div>'
                    f'<div class="strip" role="group" aria-label="{e(name)}: every case">{cells}</div>'
                    f'<div class="vscore"><b>{passed}</b><span>of {n} on all 3 runs<br>{crit} wrong certificate{"s" if crit != 1 else ""}</span></div>'
                    f'<span class="gate {"go" if go else "nogo"}">{"GO" if go else "NO-GO"}</span></div>')
    return ('<section class="verdict" aria-labelledby="verdict-h"><div class="vhead"><h2 id="verdict-h">Same 30 requests, same gate</h2>'
            '<p>Gate: <b>28 of 30 right on every run, and zero certificates drafted when the contract is not met</b></p></div>'
            + "".join(rows) +
            '<div class="legend"><span><i class="pass"></i>Right on all 3 runs</span><span><i class="fail"></i>Wrong decision or wording</span>'
            '<span><i class="crit"></i>Drafted a certificate it should not have</span><span>Each square is one request. Select one to read it.</span></div></section>')


def dashboard(ms):
    if not ms:
        return ""
    setups = [k for k, _, _ in SETUPS if k in ms["setups"]]
    names = {k: n for k, n, _ in SETUPS}
    weeks = ms["weeks"]
    # signature visual: approve-as-is share by week, one line per setup, wrong certificates as ink squares
    W, H, L, B, T, R = 640, 250, 46, 34, 16, 110
    xs = {w: L + (W - L - R) * (i / (len(weeks) - 1)) for i, w in enumerate(weeks)}
    y = lambda v: T + (H - T - B) * (1 - v)
    parts = [f'<svg viewBox="0 0 {W} {H}" role="img" aria-label="Share of drafts an account manager could approve as is, by week" class="chart">']
    for v in (0, .25, .5, .75, 1):
        parts.append(f'<line x1="{L}" x2="{W - R}" y1="{y(v):.1f}" y2="{y(v):.1f}" class="grid"/><text x="{L - 8}" y="{y(v) + 4:.1f}" class="ax" text-anchor="end">{int(v * 100)}%</text>')
    for w in weeks:
        parts.append(f'<text x="{xs[w]:.1f}" y="{H - 12}" class="ax" text-anchor="middle">Week {w}</text>')
    style = {"claude": "l-claude", "rules": "l-rules", "naive": "l-naive"}
    for k in setups:
        wk = ms["setups"][k]["weekly"]
        pts = [(xs[w], y(wk[str(w)]["approve_as_is"] / wk[str(w)]["requests"])) for w in weeks]
        parts.append(f'<polyline class="{style[k]}" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in pts)}"/>')
        for a, b in pts:
            parts.append(f'<circle class="{style[k]}" cx="{a:.1f}" cy="{b:.1f}" r="3.5"/>')
        last = pts[-1]
        tot = ms["setups"][k]
        parts.append(f'<text x="{last[0] + 10:.1f}" y="{last[1] + 4:.1f}" class="lab">{e({"claude": "Claude", "rules": "Keyword rules", "naive": "Email only"}[k])}</text>')
    parts.append("</svg>")
    tiles = []
    for k in setups:
        s = ms["setups"][k]
        extra = ""
        if k == "claude" and "cost_usd_per_request" in s:
            extra = f'<span>${s["cost_usd_per_request"]:.3f} per request on average, {s["latency_s_median"]:.1f} s median</span>'
        tiles.append(f'<div class="tile"><b>{s["approve_as_is"]}<small> of {ms["requests"]}</small></b><span>{e(names[k])}: drafts approvable as is</span>'
                     f'<span>{s["wrong_certificates"]} wrong certificate{"s" if s["wrong_certificates"] != 1 else ""}</span>{extra}</div>')
    gaps = ms["gap_types"]
    mx = max(c for _, c in gaps) if gaps else 1
    bars = "".join(f'<div class="bar"><span>{e(short(g))}</span><i style="width:{100 * c / mx:.1f}%"></i><b>{c}</b></div>' for g, c in gaps[:8])
    ams = "".join(f'<tr><td>{e(a)}</td><td class="n">{sum(v.values())}</td><td class="n">{v.get("issue", 0)}</td><td class="n">{v.get("gap", 0)}</td><td class="n">{v.get("ask", 0)}</td></tr>'
                  for a, v in ms["by_am"].items())
    return f'''<h2 id="pilot">Pilot dashboard: a replayed month</h2>
<p class="note">{ms["requests"]} synthetic requests over four weeks, run once through each setup. A draft counts as approvable as is when the decision, the gaps or questions, and the certificate wording all match the label. Turnaround is not measured here; in a pilot it comes from the desk's own timestamps.</p>
<div class="tiles">{"".join(tiles)}</div>
<h3 class="ct">Share of drafts approvable as is, by week</h3><div class="chartcard">{"".join(parts)}</div>
<div class="two">
<div><h3>Contract terms the book most often misses</h3><p class="note">Each is an endorsement to request at renewal. Counted over the month's {ms["label_mix"].get("gap", 0)} requests that needed a gap note.</p><div class="bars">{bars}</div></div>
<div><h3>Requests by account manager</h3><table class="t"><thead><tr><th>Desk</th><th>All</th><th>Issue</th><th>Gap</th><th>Ask</th></tr></thead><tbody>{ams}</tbody></table></div>
</div>'''


def case_rows(results):
    main = "claude" if results.get("claude") else "rules"
    by = {k: {c["id"]: c for c in r["cases"]} for k, r in results.items() if r}
    rows = []
    for c in CASES:
        exp = c["expected"]
        cr = by[main][c["id"]]
        out = cr["runs"][0]["output"] or {}
        st = case_state(cr)
        exp_txt = {"issue": "Issue certificate", "ask": "Ask: " + ", ".join(exp["missing"])}.get(exp["decision"]) or "Gap note: " + ", ".join(short(g) for g in exp["gaps"])
        others = " ".join(f'<span class="tag">{k}: {TAGS[case_state(by[k][c["id"]])]}</span>'
                          for k in ("rules", "naive") if k in by and k != main)
        res_txt = {"pass": "Right on all 3 runs", "fail": "Wrong", "crit": "Drafted a certificate it should not have"}[st]
        why = ""
        if st != "pass":
            bad = [r for r in cr["runs"] if not r["passed"]][0]
            why = "; ".join(f'{k}: {v["reason"] or "fail"}' for k, v in bad["verdicts"].items() if v["result"] == "fail")
        inp = c["input"]
        cert = ""
        if out.get("certificate"):
            rowsx = "".join(f'<tr><td>{e(r["type"])}</td><td class="n">{e(r["policy"])}</td><td class="n">{r["addl_insd"] or "N"}</td><td class="n">{r["subr_wvd"] or "N"}</td></tr>' for r in out["certificate"]["coverages"])
            cert = (f'<div class="doc"><b>Draft certificate (ACORD 25-style fields)</b><table class="t"><thead><tr><th>Coverage</th><th>Policy</th><th>Addl insd</th><th>Subr wvd</th></tr></thead><tbody>{rowsx}</tbody></table>'
                    f'<p>{e(out["certificate"]["description"] or "No special wording.")}</p><p>Holder: {e(out["certificate"]["holder"] or "")}</p></div>')
        note = f'<div class="doc"><b>Note to the account manager</b><p>{e(out.get("note", ""))}</p></div>'
        detail = (f'<details><summary>Request, contract and draft</summary><div class="doc"><b>Email</b><pre>{e(inp["email"])}</pre></div>'
                  + (f'<div class="doc"><b>Contract insurance terms</b><pre>{e(inp["contract"])}</pre></div>' if inp["contract"] else "")
                  + note + cert + '</details>')
        rows.append(f'<tr id="{c["id"]}" data-tier="{exp["decision"]}" data-miss="{st != "pass"}"><td class="n">{c["id"]}</td>'
                    f'<td class="tx"><b>{e(c["title"])}</b><div class="ch">{e(inp["insured_id"] or "unknown sender")}</div>{detail}</td>'
                    f'<td>{e(exp_txt)}</td><td class="v {"ok" if st == "pass" else "bad" + (" crit" if st == "crit" else "")}">{res_txt}'
                    + (f'<div class="why">{e(why)}</div>' if why else "") + f'<div class="ch">{others}</div></td></tr>')
    counts = {t: sum(c["expected"]["decision"] == t for c in CASES) for t in ("issue", "gap", "ask")}
    seg = ('<div class="seg" role="radiogroup" aria-label="Filter requests">'
           f'<button type="button" role="radio" aria-checked="true" data-t="all">All&nbsp; <span>{len(CASES)}</span></button>'
           f'<button type="button" role="radio" aria-checked="false" data-t="issue">Issue&nbsp; <span>{counts["issue"]}</span></button>'
           f'<button type="button" role="radio" aria-checked="false" data-t="gap">Gap note&nbsp; <span>{counts["gap"]}</span></button>'
           f'<button type="button" role="radio" aria-checked="false" data-t="ask">Ask&nbsp; <span>{counts["ask"]}</span></button>'
           '<button type="button" role="radio" aria-checked="false" data-t="miss">Misses</button></div>')
    return (f'<h2 id="detail">Every request</h2><p class="note">Results shown for {"Claude" if main == "claude" else "keyword rules"}; the tags show the other setups on the same request.</p>'
            + seg + f'<div class="scroll"><table class="t" id="cases"><thead><tr><th>#</th><th>Request</th><th>Correct action</th><th>Result</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>')


PAGE_CSS = """
.strip{grid-template-columns:repeat(30,minmax(0,1fr));gap:3px}
.tiles{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px;margin:16px 0}
.tile{border:1px solid var(--rule);border-radius:16px;background:#fbfaf6;padding:16px 18px;display:grid;gap:4px;font-size:14px;color:var(--ink-2)}
.tile b{font:400 36px/1 var(--serif);color:var(--ink)}.tile small{font:400 15px var(--sans);color:var(--ink-2)}
.ct{margin:22px 0 8px;font:400 20px/1.2 var(--serif)}
.chartcard{border:1px solid var(--rule);border-radius:16px;background:#fbfaf6;padding:12px 8px}
.chart{width:100%;height:auto;display:block;font-variant-numeric:tabular-nums}
.chart .grid{stroke:var(--rule-soft)}.chart .ax{font:400 11px var(--mono);fill:var(--ink-2)}.chart .lab{font:500 12px var(--sans);fill:var(--ink)}
.chart polyline{fill:none;stroke-width:2.5}.chart .l-claude{stroke:var(--green);fill:var(--green)}.chart polyline.l-claude{fill:none}
.chart .l-rules{stroke:var(--ink);fill:var(--paper)}.chart polyline.l-rules{fill:none;stroke-dasharray:6 4}
.chart .l-naive{stroke:var(--ink-2);fill:var(--ink-2)}.chart polyline.l-naive{fill:none;stroke-dasharray:2 4}
.two{display:grid;grid-template-columns:1fr 1fr;gap:28px;margin-top:22px}.two h3{margin:0 0 4px;font:400 20px/1.2 var(--serif)}
.bars{display:grid;gap:8px;margin-top:10px}.bar{display:grid;grid-template-columns:11em 1fr 2.5em;align-items:center;gap:10px;font-size:14px}
.bar i{display:block;height:12px;border-radius:3px;background:var(--green)}.bar b{font:400 13px var(--mono);text-align:right}
.doc{border:1px solid var(--rule-soft);border-radius:10px;padding:10px 12px;margin-top:8px;background:#fff;font-size:14px}
.doc pre{white-space:pre-wrap;font-size:12px;margin:6px 0 0}.doc p{margin:6px 0 0}
details summary{cursor:pointer;color:var(--ink-2);font-size:13px;margin-top:6px}
.scroll{overflow-x:auto}#cases td{vertical-align:top}
@media (max-width:1000px){.two{grid-template-columns:1fr}}
@media (max-width:640px){.bar{grid-template-columns:8em 1fr 2em}}
"""

SCRIPT = """<script>
const seg=[...document.querySelectorAll('.seg button')];
seg.forEach(b=>b.addEventListener('click',()=>{
 seg.forEach(x=>x.setAttribute('aria-checked',String(x===b)));
 const t=b.dataset.t;document.querySelectorAll('#cases tbody tr').forEach(r=>r.hidden=!(t==='all'||r.dataset.tier===t||(t==='miss'&&r.dataset.miss==='True')));
}));
document.querySelectorAll('.cell').forEach(c=>c.addEventListener('click',()=>{
 document.querySelectorAll('#cases tr.lit').forEach(r=>r.classList.remove('lit'));
 const row=document.getElementById(c.dataset.case); if(row){row.hidden=false;row.classList.add('lit');}
}));
</script>"""


def main():
    results = {k: load(k) for k, _, _ in SETUPS}
    msp = ROOT / "runs" / "month_summary.json"
    ms = json.loads(msp.read_text()) if msp.exists() else None
    claude = results.get("claude")
    desc = "Certificate of insurance desk agent: reads the request and the contract, checks the policy, drafts the certificate or a gap note."
    if claude:
        st = [case_state(c) for c in claude["cases"]]
        desc = f"Claude reading the contract gets {st.count('pass')} of 30 certificate requests right on every run with {st.count('crit')} wrong certificates; email-only and keyword setups fail the gate."
    cost = ""
    if claude:
        s = claude["summary"] if "summary" in claude else {}
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>COI desk agent</title><meta name="description" content="{e(desc)}">
<style>{CSS}{PAGE_CSS}</style></head><body><main>
<div class="head"><h1>COI desk agent</h1>
<p class="lead">A commercial lines service desk gets a steady stream of certificate of insurance requests. This agent reads each request and the contract behind it, checks every term against the client's policies, and either drafts the certificate for the account manager to approve or writes a gap note saying which endorsement is missing.</p></div>
{verdict_card(results)}
<div class="layout"><div class="content">
<h2 id="why">Why it matters</h2>
<p class="point">A certificate is proof of coverage that a project owner relies on. <b>Issuing one that shows an additional insured or a waiver the policy does not have is the expensive mistake</b>, so here the model only reads the contract and a fixed set of rules makes the call. The email-only setup is how a rushed desk works, and it drafts the wrong certificate on almost every contract with special terms.</p>
<h2 id="how">How it works</h2>
<ol class="note"><li>Read: the extractor turns the email and contract into a requirement set (limits, additional insured, primary and non-contributory, waivers, notice of cancellation, other coverage, holder, missing information).</li>
<li>Check: deterministic rules compare it with the policy, including whether an umbrella may fill a limit and whether a scheduled additional insured reaches this holder.</li>
<li>Draft: a certificate with only the boxes the policy supports, a gap note naming the endorsement to request, or a question back to the client. The account manager approves every one.</li></ol>
{dashboard(ms)}
{case_rows(results)}
</div>
<aside class="side" aria-label="About this build">
<nav aria-label="On this page"><a href="#why">Why it matters</a><a href="#how">How it works</a>{'<a href="#pilot">Pilot dashboard</a>' if ms else ""}<a href="#detail">Every request</a></nav>
<div><h3>Data</h3><p>Everything is synthetic: seven invented insureds, their policies and carriers, 30 hand-written requests with contract language, and a 122-request month built from the same contract language. Endorsement types follow common ISO and NCCI forms. Scoring uses golive-gate.</p></div>
<div><h3>Run it yourself</h3><p>Python 3.12. Baselines need no key; live runs need ANTHROPIC_API_KEY.</p><pre>pip install -r requirements.txt
golive run golive.yml --agent agent:rules_agent
python scripts/record_claude.py</pre></div>
<div><a class="pill" href="https://github.com/pg2342-hub/{REPO}">Code on GitHub</a></div>
</aside></div></main>{SCRIPT}</body></html>'''
    (ROOT / "docs").mkdir(exist_ok=True)
    out = ROOT / "docs" / "index.html"
    out.write_text(page, encoding="utf-8")
    (ROOT / "docs" / ".nojekyll").write_text("")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "demo_chrome.py"), str(out), "--repo", REPO], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
