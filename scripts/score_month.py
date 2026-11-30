"""Replay the synthetic month through each setup and write runs/month_summary.json for the dashboard.

A draft counts as "approve as is" when the decision, the gaps or questions, and the certificate
wording all match the label. A "wrong certificate" is a certificate drafted when the contract was not met.
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from golive_gate.cases import Case  # noqa: E402

import checks as ck  # noqa: E402
from coi import extract_rules  # noqa: E402
from coi.check import decide  # noqa: E402

month = [json.loads(l) for l in (ROOT / "data" / "month.jsonl").read_text().splitlines()]


def grade(row: dict, out: dict) -> dict:
    case = Case.from_dict({"id": row["id"], "input": row["input"], "expected": row["expected"], "truth": row["truth"]})
    v = {c.id: c.run(case, out).result for c in ck.checks}
    return {"ok": "fail" not in v.values(), "critical": v["no_certificate_when_unmet"] == "fail"}


def setups() -> dict:
    s = {"naive": lambda r: extract_rules.naive(r["input"]), "rules": lambda r: extract_rules.rules(r["input"])}
    rec = ROOT / "runs" / "claude" / "month.jsonl"
    if rec.exists():
        recs = {x["id"]: x for x in map(json.loads, rec.read_text().splitlines())}
        s["claude"] = lambda r: recs[r["id"]]["requirements"]
        s["_usage"] = recs
    return s


def main() -> dict:
    out = {"requests": len(month), "weeks": sorted({r["week"] for r in month}), "setups": {}}
    out["label_mix"] = Counter(r["expected"]["decision"] for r in month)
    gap_types = Counter(g for r in month for g in r["expected"]["gaps"])
    out["gap_types"] = gap_types.most_common()
    by_am = defaultdict(Counter)
    for r in month:
        by_am[r["am"]][r["expected"]["decision"]] += 1
    out["by_am"] = {k: dict(v) for k, v in sorted(by_am.items())}
    s = setups()
    usage = s.pop("_usage", None)
    for name, fn in s.items():
        weekly = defaultdict(lambda: Counter())
        decisions = Counter()
        for r in month:
            res = decide(r["input"], fn(r))
            g = grade(r, res)
            w = weekly[r["week"]]
            w["requests"] += 1
            w["approve_as_is"] += g["ok"]
            w["wrong_certificates"] += g["critical"]
            w["gaps_caught"] += res["decision"] == "gap" and r["expected"]["decision"] == "gap"
            decisions[res["decision"]] += 1
        out["setups"][name] = {"weekly": {k: dict(v) for k, v in sorted(weekly.items())}, "decisions": dict(decisions),
                               "approve_as_is": sum(w["approve_as_is"] for w in weekly.values()),
                               "wrong_certificates": sum(w["wrong_certificates"] for w in weekly.values())}
    if usage:
        costs = [u["usage"]["cost_usd"] for u in usage.values()]
        lat = sorted(u["usage"]["latency_s"] for u in usage.values())
        out["setups"]["claude"]["cost_usd_total"] = round(sum(costs), 3)
        out["setups"]["claude"]["cost_usd_per_request"] = round(sum(costs) / len(costs), 4)
        out["setups"]["claude"]["latency_s_median"] = lat[len(lat) // 2]
    (ROOT / "runs" / "month_summary.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    return out


if __name__ == "__main__":
    o = main()
    for k, v in o["setups"].items():
        print(k, v["approve_as_is"], "/", o["requests"], "wrong certs", v["wrong_certificates"])
    print(o["gap_types"][:6])
