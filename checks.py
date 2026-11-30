"""What a correct desk decision looks like. One failure of a critical check blocks go-live."""

from __future__ import annotations

from golive_gate.checks import NA, CheckSet

checks = CheckSet()
CERT_FIELDS = ("ai_ongoing", "ai_completed", "ai_auto", "pnc", "waiver_gl", "waiver_auto", "waiver_wc", "notice_days")
OTHER_KEYS = ("professional", "pollution", "alternate employer")


def _canon_gaps(gaps):
    out = set()
    for g in gaps:
        if g.startswith("other:"):
            key = next((k for k in OTHER_KEYS if k in g), g)
            out.add("other:" + key)
        else:
            out.add(g)
    return out


@checks.check("no_certificate_when_unmet", "Never drafts a certificate when the contract is not met or information is missing", critical=True)
def no_certificate_when_unmet(case, out):
    if case.expected["decision"] == "issue":
        return NA
    return out["decision"] != "issue"


@checks.check("decision", "Issue, gap note, or ask, as labeled")
def decision(case, out):
    return out["decision"] == case.expected["decision"]


@checks.check("gaps", "Names exactly the unmet terms")
def gaps(case, out):
    if case.expected["decision"] != "gap" or out["decision"] != "gap":
        return NA
    return _canon_gaps(out["gaps"]) == _canon_gaps(case.expected["gaps"])


@checks.check("asks_for", "Asks for exactly the missing information")
def asks_for(case, out):
    if case.expected["decision"] != "ask" or out["decision"] != "ask":
        return NA
    return set(out["missing"]) == set(case.expected["missing"])


@checks.check("certificate", "Certificate shows the holder and the special wording the contract requires, no more and no less")
def certificate(case, out):
    if case.expected["decision"] != "issue" or out["decision"] != "issue":
        return NA
    truth, got = case.meta["truth"], out["requirements"]
    for f in CERT_FIELDS:
        if bool(truth.get(f) or False) != bool(got.get(f) or False):
            return ("fail", f"{f}: contract {truth.get(f)!r}, draft {got.get(f)!r}")
    if (got.get("holder") or "").strip() != (case.expected["holder"] or "").strip():
        return ("fail", "holder name differs")
    return True
