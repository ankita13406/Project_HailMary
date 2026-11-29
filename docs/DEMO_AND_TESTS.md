# Demo script and acceptance tests

## The five demo scenes (rehearse until it fits in about five minutes)
Seed: visit `V-1001`, profile = routine auto-approve, safety always asks, replacements need photos, limit ₹1,000.
1. **Check-in:** customer sets/shows the Consent Profile. Change the limit live to show it is real.
2. **Findings:** technician logs cabin air filter ₹400 (routine) -> auto-approved. Logs front brake pads ₹1,800 (safety) -> goes to the customer with explanation and evidence.
3. **Decision:** customer approves the brake pads. Re-run once with Decline to show the advisor alert and the "cannot say the vehicle is safe" warning.
4. **Completion:** (a) brake pads submitted with no after photo -> **Incomplete Submission**; (b) final cost ₹2,100 vs ₹1,800 -> **Additional Approval Required**, ₹300 extra; (c) reused photo -> **Review Required**; (d) correct submission -> **Documentation Complete**.
5. **Record:** customer report (before/after, costs, status, "documented, not certified"), then the **live tamper test**: edit one audit entry, click Verify, show it fail at that exact entry.

## The 12 acceptance tests
| # | Test | Day-1 status | Where |
|---|---|---|---|
| 1 | Routine ₹400 auto-approved | ✅ | `test_policy.py`, `test_api.py` |
| 2 | Further routine ₹500 auto-approved (total ₹900) | ✅ | same |
| 3 | Further ₹200 asks the customer (would be ₹1,100) | ✅ | same |
| 4 | ₹50 safety finding still asks | ✅ | same |
| 5 | Replacement without photo is blocked | ✅ | same |
| 6 | Declining safety alerts an advisor | ✅ | same |
| 7 | Missing after photo -> Incomplete Submission | ✅ rules, 🔜 endpoint (Day 4) | `test_verification.py` |
| 8 | ₹2,100 vs ₹1,800 -> Additional Approval Required (₹300) | ✅ rules, 🔜 endpoint | same |
| 9 | Duplicate/resized image -> Review Required | ✅ rules (hash compare), 🔜 real image hashing (Day 4) | same |
| 10 | Editing an audit row fails verification at that entry | ✅ | `test_audit.py`, `test_api.py` |
| 11 | Reset restores exact seed state | ✅ | `test_api.py` |
| 12 | LLM down -> fallback explanation | ✅ fallback + validator, 🔜 real LLM client (Day 2) | `test_explainer.py` |

**Gate for Day 6:** all 12 pass at API level, twice in a row, on the machine you will present from.
