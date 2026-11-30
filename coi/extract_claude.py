"""The model step: Claude reads the request and contract and returns the requirement set.

It only extracts. coi.check decides, so the model cannot put coverage on a certificate that
the policy does not have.
"""

from __future__ import annotations

import json
import os
import time

from .requirements import SCHEMA

MODEL = os.environ.get("COI_MODEL", "claude-opus-5-5")
PRICE_IN, PRICE_OUT = 4.0 / 1e6, 20.0 / 1e6  # USD per token, list price used for the cost column

SYSTEM = """You work on the commercial lines service desk of an insurance brokerage. A client has asked for a certificate of insurance.
Read the client's email and the contract's insurance requirements, and record what the contract requires, using the tool.
Rules:
- Record only what the text requires. Do not assume standard terms that are not written.
- Paraphrases count: "shall include Owner as an insured" is additional insured status; "primary to, and shall not seek contribution from" is primary and non-contributory; "insurers shall have no right of recovery against Owner" is a waiver of subrogation.
- Respect exclusions such as "a waiver of subrogation is not required on workers' compensation".
- "All policies required under this Section" means every policy that section requires.
- Convert limits written in words to dollars.
- Coverage or endorsements outside the fields go in "other" with a short lowercase name, e.g. "professional liability", "pollution liability", "alternate employer endorsement".
- Put in "missing" anything the desk must ask for: the email asks for wording "per the contract" but no contract text is given; no certificate holder name is given (a placeholder like [OWNER NAME] is not a name); or the sender is not a known insured (insured_id is null).
- The certificate holder is the name on the "Certificate holder:" line, exactly as written."""


def extract(request: dict, client=None) -> tuple[dict, dict]:
    import anthropic

    client = client or anthropic.Anthropic()
    user = json.dumps({"insured_id": request.get("insured_id"), "email": request["email"],
                       "contract": request.get("contract")}, indent=1)
    t0 = time.time()
    msg = client.beta.messages.create(
        model=MODEL,
        max_tokens=16000,
        system=SYSTEM,
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        messages=[{"role": "user", "content": user}],
    )
    latency = time.time() - t0
    if msg.stop_reason == "refusal":
        raise RuntimeError("model declined the request")
    text = next(b.text for b in msg.content if b.type == "text")
    cost = msg.usage.input_tokens * PRICE_IN + msg.usage.output_tokens * PRICE_OUT
    return json.loads(text), {"model": msg.model, "latency_s": round(latency, 2), "cost_usd": round(cost, 5),
                               "input_tokens": msg.usage.input_tokens, "output_tokens": msg.usage.output_tokens}
