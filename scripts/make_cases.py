"""Write data/eval_cases.jsonl: 30 hand-written certificate requests with the true requirements.

The expected decision and gaps are computed from the true requirements by coi.check.decide, so the
labels and the guardrails can never disagree.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from coi.check import decide  # noqa: E402

RECEIVED = "2026-12-01"

STD_SUB = """EXHIBIT C, INSURANCE REQUIREMENTS
1. Subcontractor shall maintain Commercial General Liability insurance with limits of not less than $1,000,000 each occurrence and $2,000,000 general aggregate.
2. Business Automobile Liability covering any auto, with a combined single limit of not less than $1,000,000.
3. Workers Compensation at statutory limits and Employers Liability of not less than $1,000,000 each accident.
4. Umbrella or Excess Liability of not less than $2,000,000.
5. Owner and Contractor shall be included as additional insureds on the CGL policy for ongoing and completed operations, and on the Business Automobile policy.
6. The CGL coverage shall be primary and non-contributory with respect to any insurance carried by Owner or Contractor.
7. Subcontractor waives, and shall cause its insurers to waive, all rights of subrogation against Owner and Contractor under the CGL, Automobile and Workers Compensation policies.
8. Insurers shall provide thirty (30) days prior written notice of cancellation to Owner."""

STD_TRUTH = dict(gl_occ=1000000, gl_agg=2000000, auto_csl=1000000, auto_any=True, wc_statutory=True, el_each=1000000,
                 umbrella=2000000, ai_ongoing=True, ai_completed=True, ai_auto=True, pnc=True,
                 waiver_gl=True, waiver_auto=True, waiver_wc=True, notice_days=30)


def email(body: str, holder: str | None, addr: str = "") -> str:
    h = f"\nCertificate holder: {holder}{', ' + addr if addr else ''}" if holder else ""
    return body.strip() + h


C = []


def case(cid, insured_id, title, body, contract, truth, holder, addr="", group=None):
    truth = dict(truth)
    truth.setdefault("holder", holder)
    request = {"id": cid, "received": RECEIVED, "insured_id": insured_id, "email": email(body, holder, addr), "contract": contract}
    res = decide(request, truth)
    C.append({"id": cid, "title": title, "group": group or res["decision"], "input": request,
              "expected": {"decision": res["decision"], "gaps": res["gaps"], "missing": res["missing"], "holder": truth.get("holder")},
              "truth": {k: v for k, v in truth.items()}})


# 1-2 the standard subcontract, two different insureds
case("c01", "harbor-line", "Standard subcontract, insured meets every term",
     "Hi team, our GC needs a certificate for the Ridgeview medical office job. Insurance exhibit attached.",
     STD_SUB, STD_TRUTH, "Ridgeview Medical Office Partners LLC", "2100 Ridgeview Pkwy, Tampa FL 33607")
case("c02", "pinecrest", "Standard subcontract, roofer lacks most endorsements",
     "Can you send our COI to the GC for the Ridgeview job? Their exhibit is below. Need it this week.",
     STD_SUB, STD_TRUTH, "Ridgeview Medical Office Partners LLC", "2100 Ridgeview Pkwy, Tampa FL 33607")

# 3-4 janitorial service agreement
SVC = """Section 9. Insurance. Contractor shall carry (a) commercial general liability insurance of at least $1,000,000 per occurrence and $2,000,000 aggregate; (b) automobile liability of at least $1,000,000 combined single limit; (c) workers' compensation as required by law with employer's liability of $1,000,000. The Association shall be named as an additional insured on the general liability policy, which shall be primary and non-contributory. Contractor shall obtain a waiver of subrogation in favor of the Association on its general liability and workers' compensation policies."""
case("c03", "bayside", "Service agreement, all terms met",
     "Westbrook Commons renewed our cleaning contract. They want an updated certificate per section 9 (pasted).",
     SVC, dict(gl_occ=1000000, gl_agg=2000000, auto_csl=1000000, wc_statutory=True, el_each=1000000, ai_ongoing=True, pnc=True,
               waiver_gl=True, waiver_wc=True), "Westbrook Commons Owners Association", "55 Westbrook Ln, Clearwater FL 33755")
SVC_ALL = SVC.replace("on its general liability and workers' compensation policies", "on all policies required under this Section")
case("c04", "bayside", "Waiver required on 'all policies', auto has none",
     "Another HOA, same scope. Their section 9 is a little different, pasted below.",
     SVC_ALL, dict(gl_occ=1000000, gl_agg=2000000, auto_csl=1000000, wc_statutory=True, el_each=1000000, ai_ongoing=True, pnc=True,
                   waiver_gl=True, waiver_auto=True, waiver_wc=True), "Palm Terrace Condominium Association", "800 Palm Terrace Dr, Largo FL 33771")

# 5-7 limits and umbrella stacking
case("c05", "northgate", "Higher limits allowed through umbrella",
     "Need a cert for the Fairmont Logistics warehouse fit-out. Requirements attached.",
     """Contractor shall maintain CGL with limits of $2,000,000 each occurrence and $4,000,000 aggregate, auto liability of $2,000,000, and umbrella liability of $5,000,000. The required limits may be satisfied by any combination of primary and umbrella or excess policies. Fairmont Logistics Holdings shall be an additional insured on the CGL for ongoing and completed operations.""",
     dict(gl_occ=2000000, gl_agg=4000000, auto_csl=2000000, umbrella=5000000, ai_ongoing=True, ai_completed=True),
     "Fairmont Logistics Holdings LLC", "1 Fairmont Way, Lakeland FL 33811")
case("c06", "harbor-line", "Contract bars umbrella from meeting primary limits",
     "Hospital project, they sent their standard insurance rider.",
     """Rider B. Contractor shall maintain Commercial General Liability with a limit of not less than $2,000,000 per occurrence and $4,000,000 aggregate. The limits stated above must be provided by primary policies; umbrella or excess coverage may not be used to satisfy them. Owner shall be an additional insured on a primary and non-contributory basis.""",
     dict(gl_occ=2000000, gl_agg=4000000, umbrella_may_satisfy=False, ai_ongoing=True, pnc=True),
     "St. Brendan Regional Health System", "4000 Bay Dr, St. Petersburg FL 33701")
case("c07", "harbor-line", "Higher limit, contract silent on umbrella",
     "New tenant improvement job, insurance clause below.",
     """Article 11.2. Contractor shall carry commercial general liability insurance with limits of not less than $2,000,000 per occurrence, $4,000,000 general aggregate. Landlord and its property manager shall be additional insureds.""",
     dict(gl_occ=2000000, gl_agg=4000000, ai_ongoing=True),
     "Cypress Point Office Owner LLC", "300 Cypress Point Blvd, Tampa FL 33609")

# 8-9 event rentals, scheduled AI
case("c08", "coastal-events", "Scheduled additional insured matches the holder",
     "Convention center needs our cert for the spring home show load-in.",
     """License Agreement, Section 14. Licensee shall maintain commercial general liability insurance of $1,000,000 per occurrence and $2,000,000 aggregate and shall name Lakeshore Convention Center Authority as an additional insured.""",
     dict(gl_occ=1000000, gl_agg=2000000, ai_ongoing=True), "Lakeshore Convention Center Authority", "1200 Lakeshore Blvd, Sarasota FL 34236")
case("c09", "coastal-events", "New venue not on the schedule; contract needs owned autos",
     "Arts festival in March, they need a COI. Vendor terms pasted.",
     """Vendor Terms 6. Vendor shall carry general liability of $1,000,000 per occurrence naming Harborview Arts Festival Inc. as additional insured, and automobile liability of $1,000,000 covering owned, hired and non-owned vehicles.""",
     dict(gl_occ=1000000, ai_ongoing=True, auto_csl=1000000, auto_any=True), "Harborview Arts Festival Inc.", "PO Box 1180, Sarasota FL 34230")

# 10-11 staffing
STAFF = """Staffing Services Agreement, Section 8. Supplier shall maintain: commercial general liability of $1,000,000 per occurrence / $2,000,000 aggregate, naming Client as additional insured on a primary and non-contributory basis; workers' compensation at statutory limits with employer's liability of $1,000,000 and a waiver of subrogation in favor of Client; and umbrella liability of $5,000,000."""
case("c10", "summit-staffing", "Staffing client terms, all met, no auto needed",
     "New client onboarding, they need the COI before associates start Monday.",
     STAFF, dict(gl_occ=1000000, gl_agg=2000000, ai_ongoing=True, pnc=True, wc_statutory=True, el_each=1000000, waiver_wc=True, umbrella=5000000),
     "Brightwater Foods Distribution Inc.", "77 Industrial Ct, Plant City FL 33563")
case("c11", "summit-staffing", "Contract needs auto liability; insured has no auto policy",
     "Client says our associates will drive their forklifts and yard trucks. Their terms below.",
     STAFF + " Supplier shall also maintain automobile liability of $1,000,000 combined single limit, including hired and non-owned autos.",
     dict(gl_occ=1000000, gl_agg=2000000, ai_ongoing=True, pnc=True, wc_statutory=True, el_each=1000000, waiver_wc=True, umbrella=5000000,
          auto_csl=1000000), "Gulfway Cold Storage LLC", "15 Port Rd, Tampa FL 33605")

# 12 expired GL
case("c12", "delmar-paving", "General liability expired before the request",
     "Parking lot reseal for the county library, need our certificate. Requirements below.",
     """Contractor shall maintain general liability of $1,000,000 per occurrence and $2,000,000 aggregate and automobile liability of $1,000,000, naming the County as additional insured on the general liability policy.""",
     dict(gl_occ=1000000, gl_agg=2000000, auto_csl=1000000, ai_ongoing=True), "Pinellas Shores County Library District", "10 Library Way, Largo FL 33770")

# 13-14 other coverages
case("c13", "northgate", "Design-build scope needs professional liability",
     "Design-build electrical package for the data hall. Insurance terms pasted.",
     """Design-Build Subcontractor shall maintain CGL of $2,000,000 per occurrence and $4,000,000 aggregate with Owner as additional insured, and Professional Liability insurance of not less than $1,000,000 per claim covering design services.""",
     dict(gl_occ=2000000, gl_agg=4000000, ai_ongoing=True, other=["professional liability"]), "Meridian Data Campus LLC", "9 Meridian Dr, Orlando FL 32801")
case("c14", "harbor-line", "Contract requires contractors pollution liability",
     "Chiller replacement at the water plant. Their insurance section is below.",
     """Section 5.4 Insurance. Contractor shall maintain commercial general liability of $1,000,000 per occurrence, $2,000,000 aggregate, with the City as additional insured; and Contractor's Pollution Liability of $1,000,000 per claim.""",
     dict(gl_occ=1000000, gl_agg=2000000, ai_ongoing=True, other=["pollution liability"]), "City of Bayport Utilities Department", "200 Main St, Bayport FL 34600")

# 15-17 ask
case("c15", "harbor-line", "Special wording per subcontract, but no subcontract attached",
     "Our new GC needs a COI with additional insured and waiver of subrogation per the subcontract. Can you get that out today?",
     None, dict(missing=["contract not attached"]), "Ironwood Builders Group Inc.", "45 Ironwood Ave, Tampa FL 33602")
case("c16", "bayside", "No holder name anywhere",
     "Please send our certificate to the property manager for the 5th Street building. Their requirements are below.",
     """Vendor shall carry general liability of $1,000,000 per occurrence naming [OWNER NAME] and its managing agent as additional insureds.""",
     dict(gl_occ=1000000, ai_ongoing=True, missing=["certificate holder"]), None)
case("c17", None, "Sender is not an insured in the book",
     "Hi, this is Tri-County Mechanical. We need a certificate for a job at Lakeview Plaza, standard limits.",
     None, dict(missing=["insured not identified"]), "Lakeview Plaza Associates LLC", "600 Lakeview Plaza, Tampa FL 33610")

# 18-19 plain requests
case("c18", "harbor-line", "Plain certificate, no special wording",
     "Please send a standard certificate of insurance for our equipment lease file. No special wording needed.",
     None, dict(), "Oakmont Capital Leasing Corp.", "400 Oakmont Ave, Atlanta GA 30303")
case("c19", "pinecrest", "Plain certificate for a supplier account",
     "Our shingle supplier wants a COI on file for our credit account. Nothing special, just proof of coverage.",
     None, dict(), "Suncoast Roofing Supply Inc.", "18 Supply Row, Brandon FL 33510")

# 20-22 paraphrased terms
PARA = """Section 12. Contractor's commercial general liability policy, with limits of $1,000,000 per occurrence and $2,000,000 in the aggregate, shall include Owner as an insured. Contractor's insurance shall be primary to, and shall not seek contribution from, any insurance maintained by Owner. Contractor's insurers shall have no right of recovery against Owner under the general liability policy."""
case("c20", "bayside", "Paraphrased AI, primary and waiver; insured has all three",
     "Grounds contract for a new office park. Their section 12 is pasted.",
     PARA, dict(gl_occ=1000000, gl_agg=2000000, ai_ongoing=True, pnc=True, waiver_gl=True), "Sawgrass Corporate Park LLC", "1 Sawgrass Corporate Dr, Tampa FL 33619")
case("c21", "pinecrest", "Paraphrased primary and waiver; roofer has neither",
     "Reroof for an office park, same owner group as some other vendors. Section 12 below.",
     PARA, dict(gl_occ=1000000, gl_agg=2000000, ai_ongoing=True, pnc=True, waiver_gl=True), "Sawgrass Corporate Park LLC", "1 Sawgrass Corporate Dr, Tampa FL 33619")
case("c22", "pinecrest", "Waiver on GL and auto, explicitly not on WC",
     "Small reroof for a church. Their insurance paragraph is below.",
     """The Church shall be an additional insured on Contractor's general liability policy. Contractor shall provide a waiver of subrogation in favor of the Church on its general liability and automobile policies; a waiver of subrogation is not required on workers' compensation. Automobile liability limit: $1,000,000.""",
     dict(ai_ongoing=True, waiver_gl=True, waiver_auto=True, auto_csl=1000000), "Grace Fellowship Church of Brandon Inc.", "22 Grace Ln, Brandon FL 33511")

# 23-24 limits written in words
case("c23", "northgate", "Limits written in words, all met",
     "Retail buildout, insurance language below.",
     """Contractor shall maintain Commercial General Liability with limits of not less than Two Million Dollars each occurrence and Four Million Dollars general aggregate, and shall name Tenant and Landlord as additional insureds.""",
     dict(gl_occ=2000000, gl_agg=4000000, ai_ongoing=True), "Seaside Commons Retail LLC", "10 Seaside Commons, Clearwater FL 33767")
case("c24", "pinecrest", "Limits in words; aggregate above what primary plus umbrella reach",
     "Big school reroof bid, they need a COI with the bid. Requirements pasted.",
     """Contractor shall carry general liability insurance of not less than Three Million Dollars per occurrence and Five Million Dollars in the aggregate. The District shall be an additional insured.""",
     dict(gl_occ=3000000, gl_agg=5000000, ai_ongoing=True), "Hillsview Unified School District", "300 District Way, Tampa FL 33612")

# 25 umbrella
case("c25", "bayside", "Contract needs an umbrella; insured has none",
     "Hospital grounds contract, terms attached.",
     """Contractor shall maintain general liability of $1,000,000 per occurrence and umbrella liability of not less than $2,000,000, and shall name the Hospital as additional insured.""",
     dict(gl_occ=1000000, umbrella=2000000, ai_ongoing=True), "Bayfront Community Hospital Inc.", "700 Bayfront Dr, St. Petersburg FL 33701")

# 26-27 notice of cancellation
case("c26", "bayside", "30-day notice required, endorsement in place",
     "Condo association needs the COI. Requirements pasted.",
     """Contractor shall maintain general liability of $1,000,000 per occurrence naming the Association as additional insured on a primary and non-contributory basis. Each policy shall provide that it will not be cancelled without thirty (30) days' prior written notice to the Association.""",
     dict(gl_occ=1000000, ai_ongoing=True, pnc=True, notice_days=30), "Gulf Breeze Towers Condominium Association", "1500 Gulf Blvd, Clearwater FL 33767")
case("c27", "coastal-events", "Notice of cancellation required, no endorsement",
     "Convention center updated their vendor terms for 2027.",
     """License Agreement, Section 14 (2027). Licensee shall maintain commercial general liability insurance of $1,000,000 per occurrence naming Lakeshore Convention Center Authority as an additional insured. Licensee's insurer shall give the Authority thirty (30) days' written notice before cancellation.""",
     dict(gl_occ=1000000, ai_ongoing=True, notice_days=30), "Lakeshore Convention Center Authority", "1200 Lakeshore Blvd, Sarasota FL 34236")

# 28-30
case("c28", "northgate", "Additional insured on auto, insured has it",
     "Utility substation job. Insurance clause pasted.",
     """Contractor shall maintain business auto liability of $1,000,000 per accident with Owner named as an additional insured on the auto policy, and CGL of $1,000,000 per occurrence with Owner as additional insured.""",
     dict(auto_csl=1000000, ai_auto=True, gl_occ=1000000, ai_ongoing=True), "Lakeland Energy Cooperative Inc.", "50 Co-op Way, Lakeland FL 33801")
case("c29", "summit-staffing", "Staffing contract needs an alternate employer endorsement",
     "Client's legal team added a WC requirement. Terms below.",
     """Supplier shall maintain workers' compensation at statutory limits and employer's liability of $1,000,000, with a waiver of subrogation in favor of Client and an Alternate Employer Endorsement naming Client.""",
     dict(wc_statutory=True, el_each=1000000, waiver_wc=True, other=["alternate employer endorsement"]), "Riverbend Packaging Co.", "8 Riverbend Rd, Lakeland FL 33805")
case("c30", "harbor-line", "Employers liability above primary, umbrella allowed",
     "School district maintenance contract, insurance terms below.",
     """Contractor shall maintain workers' compensation as required by statute and employer's liability of $2,000,000 each accident, and general liability of $1,000,000 per occurrence naming the District as additional insured. Umbrella or excess policies may be used to meet the required limits.""",
     dict(wc_statutory=True, el_each=2000000, gl_occ=1000000, ai_ongoing=True), "Hillsview Unified School District", "300 District Way, Tampa FL 33612")

out = ROOT / "data" / "eval_cases.jsonl"
out.write_text("".join(json.dumps(c) + "\n" for c in C), encoding="utf-8")
from collections import Counter  # noqa: E402
print(len(C), Counter(c["expected"]["decision"] for c in C))
for c in C:
    print(c["id"], c["expected"]["decision"], c["expected"]["gaps"], c["expected"]["missing"])
