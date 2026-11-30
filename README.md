# COI desk agent

[![ci](https://github.com/pg2342-hub/coi-desk-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/pg2342-hub/coi-desk-agent/actions/workflows/ci.yml)

Demo page: https://pranavgudise.dev/coi-desk-agent/

A commercial lines service desk handles a steady stream of certificate of insurance (COI) requests. A client needs proof of coverage for a project owner, landlord or venue, and the contract behind the request usually asks for more than limits: additional insured status (sometimes for completed operations), primary and non-contributory wording, waivers of subrogation, notice of cancellation, or coverage the client does not carry.

This agent reads each request and the contract, checks every term against the client's policies, and does one of three things for the account manager to approve:

- **Issue**: drafts ACORD 25-style certificate fields, marking only the boxes the policy supports.
- **Gap note**: names each unmet term and the endorsement to request (for example "No waiver of subrogation endorsement on auto").
- **Ask**: holds the request when the contract, the holder, or the insured is missing.

## Design

The model reads; rules decide. `coi/extract_claude.py` asks Claude Opus 5.5 for a structured requirement set (structured outputs, effort low). `coi/check.py` compares it with the policy, including whether an umbrella may fill a limit and whether a scheduled additional insured reaches this holder. A certificate can never show coverage the policy lacks, whatever the model returns.

Two baselines use the same guardrails with a different reader: **email only** (`naive_agent`, what a rushed desk does) and **keyword rules** (`rules_agent`).

## Eval and gate

30 hand-written requests (`data/eval_cases.jsonl`: 13 issue, 14 gap, 3 ask), labeled by running the guardrails on the true requirements, graded with [golive-gate](https://github.com/pg2342-hub/golive-gate) over 3 runs.

Gate (`gate.yml`): at least 28 of 30 right on every run, and zero certificates drafted when the contract is not met (critical check).

| Setup | Result |
|---|---|
| Email only | NO-GO |
| Keyword rules | NO-GO |
| Claude reads the contract | see the demo page (recorded runs in `runs/claude`) |

## Pilot dashboard

`data/month.jsonl` replays a 122-request month built from the same contract language; `scripts/score_month.py` reports drafts approvable as is, wrong certificates, the contract terms the book most often misses (the renewal endorsement list), and volume by account manager.

## Run it

```
pip install -r requirements.txt
python -m pytest -q tests
golive run golive.yml --agent agent:rules_agent --out reports/rules
ANTHROPIC_API_KEY=... python scripts/record_claude.py      # live runs, about 210 calls
golive run golive.yml --agent agent:claude_replay --out reports/claude
python scripts/score_month.py && python scripts/build_demo.py
```

The `claude runs` workflow does the live recording in GitHub Actions with the `ANTHROPIC_API_KEY` repository secret and commits the results.

## Data

Everything is synthetic: seven invented insureds and their policies and carriers, invented holders, and hand-written contract language. Endorsement types follow common ISO and NCCI forms. No real client, policy or contract is used.
