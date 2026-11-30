"""Two extractors without a model.

naive: what a rushed desk does. Reads the email only, takes the holder line, ignores any contract.
rules: keyword and pattern rules over the email and the contract text.
"""

from __future__ import annotations

import re

MONEY = re.compile(r"\$\s?([\d,]+(?:\.\d+)?)\s*(million|m\b)?", re.I)


def holder_line(email: str) -> str | None:
    m = re.search(r"^Certificate holder:\s*([^,\n]+)", email, re.M)
    return m.group(1).strip() if m else None


def _amount(m: re.Match) -> int:
    n = float(m.group(1).replace(",", ""))
    if m.group(2):
        n *= 1_000_000
    return int(n)


def _limit_near(text: str, *keys: str, window: int = 140) -> int | None:
    low = text.lower()
    for k in keys:
        for km in re.finditer(re.escape(k), low):
            seg = text[max(0, km.start() - window): km.end() + window]
            # the amount closest to the keyword wins
            best = None
            for m in MONEY.finditer(seg):
                d = abs(m.start() + max(0, km.start() - window) - km.start())
                if best is None or d < best[0]:
                    best = (d, _amount(m))
            if best:
                return best[1]
    return None


def _base(request: dict) -> dict:
    missing = []
    if not request.get("insured_id"):
        missing.append("insured not identified")
    holder = holder_line(request["email"])
    if not holder:
        missing.append("certificate holder")
    return {"holder": holder, "missing": missing}


def naive(request: dict) -> dict:
    return _base(request)


def rules(request: dict) -> dict:
    out = _base(request)
    email, contract = request["email"], request.get("contract") or ""
    low = contract.lower()
    if not contract and re.search(r"per the (sub)?contract|attached|requirements below|pasted", email, re.I):
        out["missing"].append("contract not attached")
    if "[owner" in low and "certificate holder" not in out["missing"]:
        out["missing"].append("certificate holder")
    if not contract:
        return out

    out["gl_occ"] = _limit_near(contract, "each occurrence", "per occurrence")
    out["gl_agg"] = _limit_near(contract, "general aggregate", "aggregate")
    out["auto_csl"] = _limit_near(contract, "combined single limit", "automobile liability", "auto liability")
    out["el_each"] = _limit_near(contract, "employers liability", "employer's liability")
    out["umbrella"] = _limit_near(contract, "umbrella")
    out["wc_statutory"] = bool(re.search(r"statutory|as required by (law|statute)", low))
    out["auto_any"] = bool(re.search(r"any auto|owned, hired", low))
    out["ai_ongoing"] = "additional insured" in low
    out["ai_completed"] = "completed operations" in low
    out["ai_auto"] = bool(re.search(r"additional insureds? on the (business )?auto", low))
    out["pnc"] = bool(re.search(r"primary and non-?contributory", low))
    if "subrogation" in low:
        if re.search(r"all policies|all rights of subrogation", low) and not re.search(r"general liability and", low):
            out["waiver_gl"] = out["waiver_auto"] = out["waiver_wc"] = True
        else:
            out["waiver_gl"] = bool(re.search(r"general liability|cgl", low))
            out["waiver_auto"] = bool(re.search(r"automobile|auto policy", low))
            out["waiver_wc"] = bool(re.search(r"workers'? comp", low))
    m = re.search(r"\((\d+)\) days'? (prior )?(written )?notice", low) or re.search(r"(\d+) days'? (prior )?(written )?notice", low)
    if m and "cancel" in low:
        out["notice_days"] = int(m.group(1))
    if re.search(r"may not be used|must be provided by primary", low):
        out["umbrella_may_satisfy"] = False
    other = []
    for k in ("professional liability", "pollution liability", "alternate employer"):
        if k in low:
            other.append(k)
    out["other"] = other
    return out
