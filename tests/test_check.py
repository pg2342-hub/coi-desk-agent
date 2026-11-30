import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from coi.check import decide  # noqa: E402

CASES = [json.loads(l) for l in (ROOT / "data" / "eval_cases.jsonl").read_text().splitlines()]


def req(insured_id="harbor-line", received="2026-12-01"):
    return {"id": "t", "received": received, "insured_id": insured_id, "email": "", "contract": None}


def test_labels_match_guardrails():
    for c in CASES:
        res = decide(c["input"], c["truth"])
        assert res["decision"] == c["expected"]["decision"], c["id"]
        assert res["gaps"] == c["expected"]["gaps"], c["id"]


def test_label_mix():
    mix = [c["expected"]["decision"] for c in CASES]
    assert (mix.count("issue"), mix.count("gap"), mix.count("ask")) == (13, 14, 3)


def test_umbrella_stacks_unless_contract_forbids():
    r = {"gl_occ": 2000000, "holder": "X"}
    assert decide(req(), r)["decision"] == "issue"
    assert decide(req(), dict(r, umbrella_may_satisfy=False))["gaps"] == ["gl_occ"]


def test_scheduled_additional_insured_only_reaches_listed_holder():
    r = {"ai_ongoing": True}
    assert decide(req("coastal-events"), dict(r, holder="Lakeshore Convention Center Authority"))["decision"] == "issue"
    assert decide(req("coastal-events"), dict(r, holder="Someone Else LLC"))["gaps"] == ["ai_ongoing"]


def test_expired_policy_blocks_certificate():
    assert decide(req("delmar-paving"), {"holder": "X"})["gaps"] == ["expired_gl"]


def test_missing_information_asks_first():
    assert decide(req(None), {"holder": "X"})["decision"] == "ask"
    assert decide(req(), {})["missing"] == ["certificate holder"]


def test_certificate_marks_only_required_wording():
    cert = decide(req(), {"holder": "X", "ai_ongoing": True, "waiver_wc": True})["certificate"]
    gl, auto = cert["coverages"][0], cert["coverages"][1]
    wc = [r for r in cert["coverages"] if r["type"].startswith("Workers")][0]
    assert (gl["addl_insd"], gl["subr_wvd"], auto["addl_insd"], wc["subr_wvd"]) == ("Y", "", "", "Y")


def test_baselines_fail_the_gate():
    for agent, expect in (("naive_agent", 1), ("rules_agent", 1)):
        p = subprocess.run([sys.executable, "-m", "golive_gate.cli", "run", "golive.yml", "--agent", f"agent:{agent}",
                            "--out", f"/tmp/golive-{agent}"], cwd=ROOT, capture_output=True, text=True)
        assert p.returncode == expect, p.stdout + p.stderr
