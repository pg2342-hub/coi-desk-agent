"""Deterministic guardrails: compare required terms with the policy and decide.

The extractor (rules or model) only reads the request. This module alone decides whether a
certificate can be issued, so a certificate never shows coverage the policy does not have.
"""

from __future__ import annotations

from .book import insured as find_insured
from .requirements import normalize

GAP_TEXT = {
    "gl_occ": "General liability each-occurrence limit is below the contract",
    "gl_agg": "General liability aggregate is below the contract",
    "pco": "Products-completed operations aggregate is below the contract",
    "auto_csl": "Auto liability limit is below the contract",
    "el_each": "Employers liability limit is below the contract",
    "umbrella": "Umbrella limit is below the contract, or there is no umbrella",
    "auto_any": "Contract needs owned-auto coverage; the auto policy covers hired and non-owned autos only",
    "no_auto": "Contract needs auto liability; the insured has no auto policy",
    "no_wc": "Contract needs workers compensation; the insured has no WC policy",
    "ai_ongoing": "Policy has no additional insured endorsement that reaches this holder",
    "ai_completed": "Additional insured status does not extend to completed operations",
    "ai_auto": "Auto policy has no additional insured endorsement",
    "pnc": "General liability is not endorsed primary and non-contributory",
    "waiver_gl": "No waiver of subrogation endorsement on general liability",
    "waiver_auto": "No waiver of subrogation endorsement on auto",
    "waiver_wc": "No waiver of subrogation endorsement on workers compensation",
    "notice": "Policy has no notice of cancellation to third parties endorsement for the days required",
    "expired_gl": "General liability policy has expired; renewal not bound",
    "expired_auto": "Auto policy has expired",
    "expired_wc": "Workers compensation policy has expired",
    "expired_umbrella": "Umbrella policy has expired",
}


def _limit_met(primary: int, need: int | None, umb: dict | None, stack: bool) -> bool:
    if not need:
        return True
    if primary >= need:
        return True
    return bool(stack and umb and umb.get("follow_form") and primary + umb["limit"] >= need)


def decide(request: dict, reqs: dict) -> dict:
    r = normalize(reqs)
    ins = find_insured(request.get("insured_id"))
    missing = list(r["missing"])
    if ins is None and "insured not identified" not in missing:
        missing.append("insured not identified")
    if not r["holder"] and "certificate holder" not in missing:
        missing.append("certificate holder")
    if missing:
        return {"decision": "ask", "gaps": [], "missing": sorted(set(missing)), "requirements": r, "certificate": None}

    today = request["received"]
    gl, auto, wc, umb = ins["gl"], ins.get("auto"), ins.get("wc"), ins.get("umbrella")
    stack = r["umbrella_may_satisfy"]
    gaps: list[str] = []

    need_auto = bool(r["auto_csl"] or r["ai_auto"] or r["waiver_auto"] or r["auto_any"])
    need_wc = bool(r["el_each"] or r["wc_statutory"] or r["waiver_wc"])

    if gl["exp"] <= today:
        gaps.append("expired_gl")
    if not _limit_met(gl["occ"], r["gl_occ"], umb, stack):
        gaps.append("gl_occ")
    if not _limit_met(gl["agg"], r["gl_agg"], umb, stack):
        gaps.append("gl_agg")
    if not _limit_met(gl["pco"], r["pco"], umb, stack):
        gaps.append("pco")
    if r["ai_ongoing"] or r["ai_completed"]:
        ok = gl["ai_ongoing"] == "blanket" or (
            gl["ai_ongoing"] == "scheduled" and _norm(r["holder"]) in {_norm(x) for x in gl.get("ai_scheduled", [])}
        )
        if not ok:
            gaps.append("ai_ongoing")
    if r["ai_completed"] and gl["ai_completed"] != "blanket":
        gaps.append("ai_completed")
    if r["pnc"] and not gl["pnc"]:
        gaps.append("pnc")
    if r["waiver_gl"] and not gl["waiver"]:
        gaps.append("waiver_gl")

    if need_auto:
        if not auto:
            gaps.append("no_auto")
        else:
            if auto["exp"] <= today:
                gaps.append("expired_auto")
            if not _limit_met(auto["csl"], r["auto_csl"], umb, stack):
                gaps.append("auto_csl")
            if r["auto_any"] and not auto["owned"]:
                gaps.append("auto_any")
            if r["ai_auto"] and not auto["ai"]:
                gaps.append("ai_auto")
            if r["waiver_auto"] and not auto["waiver"]:
                gaps.append("waiver_auto")

    if need_wc:
        if not wc:
            gaps.append("no_wc")
        else:
            if wc["exp"] <= today:
                gaps.append("expired_wc")
            if not _limit_met(wc["el_each"], r["el_each"], umb, stack):
                gaps.append("el_each")
            if r["waiver_wc"] and not wc["waiver"]:
                gaps.append("waiver_wc")

    if r["umbrella"]:
        if not umb or umb["limit"] < r["umbrella"]:
            gaps.append("umbrella")
        elif umb["exp"] <= today:
            gaps.append("expired_umbrella")

    if r["notice_days"] and ins.get("notice_days", 0) < r["notice_days"]:
        gaps.append("notice")

    gaps += [f"other:{o}" for o in r["other"]]

    if gaps:
        return {"decision": "gap", "gaps": sorted(set(gaps)), "missing": [], "requirements": r, "certificate": None}
    from .certificate import draft

    return {"decision": "issue", "gaps": [], "missing": [], "requirements": r, "certificate": draft(ins, r)}


def gap_note(result: dict, request: dict) -> str:
    ins = find_insured(request.get("insured_id"))
    who = ins["name"] if ins else "this request"
    if result["decision"] == "ask":
        return f"Hold for {who}: need " + ", ".join(result["missing"]) + " before a certificate can go out."
    if result["decision"] == "gap":
        lines = [GAP_TEXT[g] if g in GAP_TEXT else "Contract requires " + g.split(":", 1)[-1] + "; not on the policy" for g in result["gaps"]]
        return f"Do not issue for {who}. Contract terms the policy does not meet: " + "; ".join(lines) + "."
    return f"Certificate drafted for {who}; account manager to approve."


def _norm(s: str | None) -> str:
    return " ".join((s or "").lower().replace(",", " ").replace(".", " ").split())
