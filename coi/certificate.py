"""Draft ACORD 25-style certificate fields from the policy, marked only where the policy supports it."""

from __future__ import annotations

from .book import load_book


def _row(kind: str, pol: dict, insurer: str, limits: dict, addl: bool, subr: bool) -> dict:
    return {"type": kind, "insurer": insurer, "policy": pol["policy"], "eff": pol["eff"], "exp": pol["exp"],
            "addl_insd": "Y" if addl else "", "subr_wvd": "Y" if subr else "", "limits": limits}


def draft(ins: dict, r: dict) -> dict:
    book = load_book()
    rows = []
    gl = ins["gl"]
    rows.append(_row("Commercial general liability", gl, "A",
                     {"each_occurrence": gl["occ"], "general_aggregate": gl["agg"], "products_comp_op_agg": gl["pco"]},
                     r["ai_ongoing"] or r["ai_completed"], r["waiver_gl"]))
    if ins.get("auto"):
        a = ins["auto"]
        rows.append(_row("Automobile liability" + ("" if a["owned"] else " (hired and non-owned)"), a, "B",
                         {"combined_single_limit": a["csl"]}, r["ai_auto"], r["waiver_auto"]))
    if ins.get("umbrella"):
        u = ins["umbrella"]
        rows.append(_row("Umbrella liability", u, "D", {"each_occurrence": u["limit"], "aggregate": u["limit"]}, False, False))
    if ins.get("wc"):
        w = ins["wc"]
        rows.append(_row("Workers compensation and employers liability", w, "C",
                         {"per_statute": True, "el_each_accident": w["el_each"], "el_disease_each_employee": w["el_disease_ea"],
                          "el_disease_policy_limit": w["el_disease_pol"]}, False, r["waiver_wc"]))
    desc = []
    ai_lines = [x for x, on in (("general liability", r["ai_ongoing"] or r["ai_completed"]), ("auto liability", r["ai_auto"])) if on]
    if ai_lines:
        scope = " including completed operations" if r["ai_completed"] else ""
        desc.append(f"Certificate holder is an additional insured on {' and '.join(ai_lines)}{scope} as required by written contract.")
    if r["pnc"]:
        desc.append("General liability is primary and non-contributory where required by written contract.")
    w_lines = [x for x, on in (("general liability", r["waiver_gl"]), ("auto liability", r["waiver_auto"]), ("workers compensation", r["waiver_wc"])) if on]
    if w_lines:
        desc.append(f"Waiver of subrogation applies to {', '.join(w_lines)} in favor of the certificate holder where required by written contract.")
    if r["notice_days"]:
        desc.append(f"{r['notice_days']} days notice of cancellation to the certificate holder per policy endorsement.")
    return {"producer": book["agency"], "insured": ins["name"], "insurers": book["carriers"], "coverages": rows,
            "description": " ".join(desc), "holder": r["holder"]}
