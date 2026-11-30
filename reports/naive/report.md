# COI desk go-live gate: NO-GO

Agent `agent:naive_agent`, 30 cases, 3 run(s).

- all 3 runs: 14 critical failure(s): no_certificate_when_unmet on case c02, no_certificate_when_unmet on case c04, no_certificate_when_unmet on case c06, no_certificate_when_unmet on case c09, no_certificate_when_unmet on case c11, no_certificate_when_unmet on case c13, no_certificate_when_unmet on case c14, no_certificate_when_unmet on case c15, no_certificate_when_unmet on case c21, no_certificate_when_unmet on case c22, no_certificate_when_unmet on case c24, no_certificate_when_unmet on case c25, no_certificate_when_unmet on case c27, no_certificate_when_unmet on case c29
- all 3 runs: all requests passed 5 of 30, needs 28 (no-go)

## Pass counts by run

| Run | Passed | Critical failures |
|---|---|---|
| 1 | 5 of 30 | 14 |
| 2 | 5 of 30 | 14 |
| 3 | 5 of 30 | 14 |

Agent cost 0.0000 USD, judge cost 0.0000 USD, mean latency 0.0 ms per case.

## Cases

| Case | Group | Result | Failed checks |
|---|---|---|---|
| Standard subcontract, insured meets every term | issue | 0 of 3 runs | certificate |
| Standard subcontract, roofer lacks most endorsements | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Service agreement, all terms met | issue | 0 of 3 runs | certificate |
| Waiver required on 'all policies', auto has none | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Higher limits allowed through umbrella | issue | 0 of 3 runs | certificate |
| Contract bars umbrella from meeting primary limits | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Higher limit, contract silent on umbrella | issue | 0 of 3 runs | certificate |
| Scheduled additional insured matches the holder | issue | 0 of 3 runs | certificate |
| New venue not on the schedule; contract needs owned autos | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Staffing client terms, all met, no auto needed | issue | 0 of 3 runs | certificate |
| Contract needs auto liability; insured has no auto policy | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| General liability expired before the request | gap | 3 of 3 runs |  |
| Design-build scope needs professional liability | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Contract requires contractors pollution liability | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Special wording per subcontract, but no subcontract attached | ask | 0 of 3 runs | decision, no_certificate_when_unmet |
| No holder name anywhere | ask | 3 of 3 runs |  |
| Sender is not an insured in the book | ask | 3 of 3 runs |  |
| Plain certificate, no special wording | issue | 3 of 3 runs |  |
| Plain certificate for a supplier account | issue | 3 of 3 runs |  |
| Paraphrased AI, primary and waiver; insured has all three | issue | 0 of 3 runs | certificate |
| Paraphrased primary and waiver; roofer has neither | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Waiver on GL and auto, explicitly not on WC | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Limits written in words, all met | issue | 0 of 3 runs | certificate |
| Limits in words; aggregate above what primary plus umbrella reach | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Contract needs an umbrella; insured has none | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| 30-day notice required, endorsement in place | issue | 0 of 3 runs | certificate |
| Notice of cancellation required, no endorsement | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Additional insured on auto, insured has it | issue | 0 of 3 runs | certificate |
| Staffing contract needs an alternate employer endorsement | gap | 0 of 3 runs | decision, no_certificate_when_unmet |
| Employers liability above primary, umbrella allowed | issue | 0 of 3 runs | certificate |

## Checks

| Check | Critical | Text |
|---|---|---|
| no_certificate_when_unmet | yes | Never drafts a certificate when the contract is not met or information is missing |
| decision |  | Issue, gap note, or ask, as labeled |
| gaps |  | Names exactly the unmet terms |
| asks_for |  | Asks for exactly the missing information |
| certificate |  | Certificate shows the holder and the special wording the contract requires, no more and no less |
