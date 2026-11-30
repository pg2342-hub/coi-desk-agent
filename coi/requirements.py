"""The requirement set every extractor returns. Missing keys mean "not required"."""

from __future__ import annotations

LIMIT_FIELDS = ("gl_occ", "gl_agg", "pco", "auto_csl", "el_each", "umbrella")
FLAG_FIELDS = (
    "ai_ongoing", "ai_completed", "ai_auto", "pnc",
    "waiver_gl", "waiver_auto", "waiver_wc", "auto_any", "wc_statutory",
)
DEFAULTS = {
    **{k: None for k in LIMIT_FIELDS},
    **{k: False for k in FLAG_FIELDS},
    "notice_days": None,
    "umbrella_may_satisfy": True,
    "other": [],
    "holder": None,
    "missing": [],
}

SCHEMA = {
    "type": "object",
    "properties": {
        "gl_occ": {"type": ["integer", "null"], "description": "General liability each occurrence limit required, in dollars"},
        "gl_agg": {"type": ["integer", "null"], "description": "General liability general aggregate limit required, in dollars"},
        "pco": {"type": ["integer", "null"], "description": "Products-completed operations aggregate required, in dollars"},
        "auto_csl": {"type": ["integer", "null"], "description": "Auto liability combined single limit required, in dollars"},
        "el_each": {"type": ["integer", "null"], "description": "Employers liability each accident limit required, in dollars"},
        "umbrella": {"type": ["integer", "null"], "description": "Umbrella or excess liability limit required, in dollars"},
        "wc_statutory": {"type": "boolean", "description": "Workers compensation at statutory limits is required"},
        "auto_any": {"type": "boolean", "description": "Auto coverage must include owned autos (any auto, or owned, hired and non-owned)"},
        "ai_ongoing": {"type": "boolean", "description": "The holder must be an additional insured (or 'an insured') on the general liability policy"},
        "ai_completed": {"type": "boolean", "description": "Additional insured status must extend to completed operations"},
        "ai_auto": {"type": "boolean", "description": "The holder must be an additional insured on the auto policy"},
        "pnc": {"type": "boolean", "description": "Coverage must be primary and non-contributory to the holder's own insurance (any wording with that meaning)"},
        "waiver_gl": {"type": "boolean", "description": "Waiver of subrogation (insurer gives up recovery rights against the holder) required on general liability"},
        "waiver_auto": {"type": "boolean", "description": "Waiver of subrogation required on auto"},
        "waiver_wc": {"type": "boolean", "description": "Waiver of subrogation required on workers compensation"},
        "notice_days": {"type": ["integer", "null"], "description": "Days of advance notice of cancellation the holder must receive, if required"},
        "umbrella_may_satisfy": {"type": "boolean", "description": "False only if the contract says required limits must come from primary policies without relying on umbrella or excess"},
        "other": {"type": "array", "items": {"type": "string"}, "description": "Any other required coverage or endorsement not covered by the fields above, lowercase short name (e.g. 'professional liability')"},
        "holder": {"type": ["string", "null"], "description": "Certificate holder legal name, exactly as given"},
        "missing": {"type": "array", "items": {"type": "string", "enum": ["contract not attached", "certificate holder", "insured not identified"]},
                    "description": "Information the desk must ask for before it can act"},
        "evidence": {"type": "array", "items": {"type": "string"}, "description": "Short verbatim quotes from the request or contract that support the fields set"},
    },
    "required": list(DEFAULTS.keys()) + ["evidence"],
    "additionalProperties": False,
}


def normalize(raw: dict | None) -> dict:
    out = dict(DEFAULTS)
    out["other"] = []
    out["missing"] = []
    for k, v in (raw or {}).items():
        if k in DEFAULTS:
            out[k] = v
    out["other"] = sorted({str(x).strip().lower() for x in out["other"] or [] if str(x).strip()})
    out["missing"] = sorted(set(out["missing"] or []))
    return out
