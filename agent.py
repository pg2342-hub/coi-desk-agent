"""Agents graded by golive-gate. Each takes one request and returns the desk's decision.

naive_agent   reads the email only (what a rushed desk does)
rules_agent   keyword and pattern rules over the email and the contract
claude_agent  Claude reads the request and contract (live; needs ANTHROPIC_API_KEY)
claude_replay the recorded Claude outputs in runs/claude, graded offline in CI
Every agent hands its requirement set to the same guardrails in coi.check.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from golive_gate.runner import Response

from coi import extract_rules
from coi.check import decide, gap_note

RUNS = Path(__file__).resolve().parent / "runs" / "claude"


def _finish(request: dict, reqs: dict, extra: dict | None = None) -> dict:
    out = decide(request, reqs)
    out["note"] = gap_note(out, request)
    if extra:
        out["usage"] = extra
    return out


def naive_agent(request: dict) -> dict:
    return _finish(request, extract_rules.naive(request))


def rules_agent(request: dict) -> dict:
    return _finish(request, extract_rules.rules(request))


def claude_agent(request: dict):
    from coi.extract_claude import extract

    reqs, usage = extract(request)
    return Response(output=_finish(request, reqs, usage), cost_usd=usage["cost_usd"])


_calls: dict[str, int] = defaultdict(int)


def _recorded(run: int) -> dict:
    path = RUNS / f"eval_run{run}.jsonl"
    return {r["id"]: r for r in map(json.loads, path.read_text(encoding="utf-8").splitlines())}


def claude_replay(request: dict):
    """Run k of a case uses the k-th recorded run, so three golive runs replay three live runs."""
    _calls[request["id"]] += 1
    rec = _recorded(_calls[request["id"]])[request["id"]]
    return Response(output=_finish(request, rec["requirements"], rec["usage"]), cost_usd=rec["usage"]["cost_usd"])
