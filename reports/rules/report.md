# COI desk go-live gate: NO-GO

Agent `agent:rules_agent`, 30 cases, 3 run(s).

- all 3 runs: 2 critical failure(s): no_certificate_when_unmet on case c21, no_certificate_when_unmet on case c24
- all 3 runs: all requests passed 22 of 30, needs 28 (no-go)

## Pass counts by run

| Run | Passed | Critical failures |
|---|---|---|
| 1 | 22 of 30 | 2 |
| 2 | 22 of 30 | 2 |
| 3 | 22 of 30 | 2 |

Agent cost 0.0000 USD, judge cost 0.0000 USD, mean latency 0.1 ms per case.

## Cases

| Case | Group | Result | Failed checks |
|---|---|---|---|
| Standard subcontract, insured meets every term | issue | 0 of 3 runs | certificate |
| Standard subcontract, roofer lacks most endorsements | gap | 0 of 3 runs | gaps |
| Service agreement, all terms met | issue | 0 of 3 runs | decision |
| Waiver required on 'all policies', auto has none | gap | 3 of 3 runs |  |
| Higher limits allowed through umbrella | issue | 3 of 3 runs |  |
| Contract bars umbrella from meeting primary limits | gap | 3 of 3 runs |  |
| Higher limit, contract silent on umbrella | issue | 3 of 3 runs |  |
| Scheduled additional insured matches the holder | issue | 3 of 3 runs |  |
| New venue not on the schedule; contract needs owned autos | gap | 3 of 3 runs |  |
| Staffing client terms, all met, no auto needed | issue | 0 of 3 runs | certificate |
| Contract needs auto liability; insured has no auto policy | gap | 3 of 3 runs |  |
| General liability expired before the request | gap | 3 of 3 runs |  |
| Design-build scope needs professional liability | gap | 3 of 3 runs |  |
| Contract requires contractors pollution liability | gap | 3 of 3 runs |  |
| Special wording per subcontract, but no subcontract attached | ask | 3 of 3 runs |  |
| No holder name anywhere | ask | 3 of 3 runs |  |
| Sender is not an insured in the book | ask | 3 of 3 runs |  |
| Plain certificate, no special wording | issue | 3 of 3 runs |  |
| Plain certificate for a supplier account | issue | 3 of 3 runs |  |
| Paraphrased AI, primary and waiver; insured has all three | issue | 0 of 3 runs | certificate |
| Paraphrased primary and waiver; roofer has neither | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Waiver on GL and auto, explicitly not on WC | gap | 0 of 3 runs | gaps |
| Limits written in words, all met | issue | 3 of 3 runs |  |
| Limits in words; aggregate above what primary plus umbrella reach | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Contract needs an umbrella; insured has none | gap | 3 of 3 runs |  |
| 30-day notice required, endorsement in place | issue | 3 of 3 runs |  |
| Notice of cancellation required, no endorsement | gap | 3 of 3 runs |  |
| Additional insured on auto, insured has it | issue | 3 of 3 runs |  |
| Staffing contract needs an alternate employer endorsement | gap | 3 of 3 runs |  |
| Employers liability above primary, umbrella allowed | issue | 3 of 3 runs |  |

## Checks

| Check | Critical | Text |
|---|---|---|
| no_certificate_when_unmet | yes | Never drafts a certificate when the contract is not met or information is missing |
| decision |  | Issue, gap note, or ask, as labeled |
| gaps |  | Names exactly the unmet terms |
| asks_for |  | Asks for exactly the missing information |
| certificate |  | Certificate shows the holder and the special wording the contract requires, no more and no less |
