"""Write data/month.jsonl: a synthetic month of certificate requests for the pilot dashboard.

Requests reuse the contract language of the eval set, with different insureds, holders and days,
so the month tests the same skills at a desk's volume. Labels come from coi.check.decide.
"""

from __future__ import annotations

import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from coi.book import insured  # noqa: E402
from coi.check import decide  # noqa: E402

rng = random.Random(20261201)
cases = [json.loads(l) for l in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines()]
contract_cases = [c for c in cases if c["input"]["contract"] and c["truth"].get("holder")]
plain = [c for c in cases if c["id"] in ("c18", "c19")]
ask = [c for c in cases if c["expected"]["decision"] == "ask"]
insured_ids = ["harbor-line", "pinecrest", "bayside", "northgate", "coastal-events", "summit-staffing", "delmar-paving"]
weights = [5, 4, 4, 3, 2, 2, 1]

days = [date(2026, 11, 30) + timedelta(d) for d in range(28)]
days = [d for d in days if d.weekday() < 5]
out = []
n = 0
for d in days:
    for _ in range(rng.choice([5, 6, 6, 7])):
        n += 1
        roll = rng.random()
        if roll < 0.04:
            src = rng.choice(ask)
            ins = src["input"]["insured_id"]
        elif roll < 0.30:
            src = rng.choice(plain)
            ins = rng.choices(insured_ids, weights)[0]
        else:
            src = rng.choice(contract_cases)
            ins = rng.choices(insured_ids, weights)[0]
        req = dict(src["input"], id=f"m{n:03d}", received=d.isoformat(), insured_id=ins)
        truth = dict(src["truth"])
        res = decide(req, truth)
        i = insured(ins)
        out.append({"id": req["id"], "week": (d - days[0]).days // 7 + 1, "am": i["am"] if i else "Unassigned",
                    "template": src["id"], "input": req, "truth": truth,
                    "expected": {"decision": res["decision"], "gaps": res["gaps"], "missing": res["missing"], "holder": truth.get("holder")}})

(ROOT / "data" / "month.jsonl").write_text("".join(json.dumps(r) + "\n" for r in out), encoding="utf-8")
from collections import Counter  # noqa: E402
print(len(out), Counter(r["expected"]["decision"] for r in out), Counter(r["week"] for r in out))
