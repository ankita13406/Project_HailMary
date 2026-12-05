# Demo script and acceptance tests

## The five demo scenes (rehearse until it fits in about five minutes)
Seed: visit `V-1001`, profile = routine auto-approve, safety always asks, replacements need photos, limit ₹1,000.
1. **Check-in:** customer sets/shows the Consent Profile. Change the limit live to show it is real.
2. **Findings:** technician logs cabin air filter ₹400 (routine) -> auto-approved. Logs front brake pads ₹1,800 (safety) -> goes to the customer with explanation and evidence.
3. **Decision:** customer approves the brake pads. Re-run once with Decline to show the advisor alert and the "cannot say the vehicle is safe" warning.
4. **Completion:** (a) brake pads submitted with no after photo -> **Incomplete Submission**; (b) final cost ₹2,100 vs ₹1,800 -> **Additional Approval Required**, ₹300 extra; (c) reused photo -> **Review Required**; (d) correct submission -> **Documentation Complete**.
5. **Record:** customer report (before/after, costs, status, "documented, not certified"), then the **live tamper test**: edit one audit entry, click Verify, show it fail at that exact entry.

Extra scene to show if time allows: the customer taps **Ask**, the advisor answers, the finding returns to the customer, who approves (tests in `test_api_advisor.py`).

## The 12 acceptance tests
| # | Test | Status after Day 5 | Where |
|---|---|---|---|
| 1 | Routine ₹400 auto-approved | ✅ also with real uploads | `test_policy.py`, `test_api.py`, `test_api_evidence.py` |
| 2 | Further routine ₹500 auto-approved (total ₹900) | ✅ | same |
| 3 | Further ₹200 asks the customer (would be ₹1,100) | ✅ | same |
| 4 | ₹50 safety finding still asks | ✅ | same |
| 5 | Replacement without a real photo is blocked, allowed after upload | ✅ | `test_api_evidence.py` |
| 6 | Declining safety alerts an advisor (confirmation step, warning text, advisor screen, follow-up and reopen) | ✅ API and screens | `test_policy.py`, `test_api.py`, `test_api_advisor.py`, `approval.live.test.jsx` |
| 7 | Missing after photo -> Incomplete Submission | ✅ rules and API with real uploads | `test_verification.py`, `test_api_completion.py` |
| 8 | ₹2,100 vs ₹1,800 -> Additional Approval Required (₹300), customer approves or declines the extra | ✅ rules, API and screens | `test_api_completion.py`, `completion.live.test.jsx` |
| 9 | Reused, resized or re-saved photo -> Review Required; a different photo passes | ✅ perceptual hash, flagged at upload and at verification | `test_phash.py`, `test_api_completion.py` |
| 10 | Editing an audit row fails verification at that entry | ✅ | `test_audit.py`, `test_api.py` |
| 11 | Reset restores exact seed state (and deletes uploads) | ✅ | `test_api.py`, `test_api_evidence.py` |
| 12 | LLM down/unsafe -> fallback explanation | ✅ client tested with mocked providers, guardrails with 10 golden notes; 🔜 live provider check by Person C (`scripts/try_llm.py`) | `test_llm.py`, `test_golden_notes.py`, `test_explainer.py` |

**Limits to say out loud:** the hash does not catch a 10% crop, a rotated copy or a new photo of the same part; verification checks documents, not the repair.

**Gate for Day 6:** all 12 pass at API level, twice in a row, on the machine you will present from.

## Day 5: run the 12 tests as one table
```
python scripts/acceptance_12.py        # over real HTTP, temporary database, prints PASS/FAIL per test
pytest -q tests/test_acceptance_12.py -v   # same 12 as pytest, one test per number
```
Gate: **12 of 12, twice in a row**, on the machine you present from. Test 12 in the script uses a server with no model configured (template explanation); the pytest version simulates an unreachable model.

## Scene 5 with the report
Customer window -> **Repair record**: before and after photos side by side, approved vs actual, the five checks, "Documented, not independently certified", and the integrity line. Then tamper with entry 3 and refresh the record: it now says "altered at entry 3". **Print / save as PDF** uses the browser print dialog (menus and buttons are hidden in print).
Optional 20 seconds: press **Part delayed** and show the estimate move by 24 hours and the customer being told.
