# REPAIRX prototype (Tek Qubit, Stage 3)

Customer-consent layer for dealership service: approval rules at check-in, evidence-backed repair requests,
and Proof-of-Repair verification with a tamper-evident audit trail.

## Run it
**Without Docker (fastest for development)**
```bash
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000          # SQLite file by default
# second terminal
cd frontend && npm install && npm run dev           # http://localhost:5173
```
**With Docker** (Postgres, as in the final demo): `docker compose up`
Open three windows for the demo: `http://localhost:5173/?role=customer`, `?role=technician`, `?role=advisor`.

**Settings:** copy `.env.example` to `backend/.env` (never committed). Real environment variables override it.
**Backend tests** (always green on `main`): `cd backend && pytest -q`  (130 tests)
**Day checks:** `python scripts/verify_day1.py`, `verify_day2.py`, `verify_day3.py`
**Frontend tests:** start the API on a throwaway database, then `cd frontend && npm test`. They call Reset, so never point them at data you want to keep.
**Try the real AI explanation:** set `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL` in `backend/.env`, then `cd backend && python ../scripts/try_llm.py`.

## What exists after Day 3
| Piece | File | State |
|---|---|---|
| Consent policy engine (pure) | `backend/app/policy.py` | done + tested |
| Proof-of-Repair verification rules (pure) | `backend/app/verification.py` | done + tested (API endpoint comes Day 4) |
| Hash-chained audit log (pure) | `backend/app/audit.py` | done + tested |
| Evidence upload: type check by file bytes, SHA-256, exact-duplicate flag, frozen after submission | `backend/app/evidence.py`, `main.py` | done + tested |
| AI explanation: guardrails, fallback, provider-agnostic client (Anthropic or Gemini over HTTP) | `explainer.py`, `llm.py` | done + tested with mocked providers; live check by Person C |
| Technician flow: draft, upload, submit | `main.py` | done + tested |
| Consent Profile screen, technician finding form with upload, findings list with evidence | `frontend/src` | done, tested against the live API |
| Customer approval card (reason, evidence, Approve / Decline with safety confirmation / Ask), decision history | `ApprovalCard.jsx`, `CustomerView.jsx` | done, tested against the live API |
| Advisor view: customer questions, replies, declined-safety follow-up and reopen | `AdvisorView.jsx`, `advisor-reply` endpoint | done + tested |
| Live notification feed per role, tamper-evident record panel with Verify and demo Tamper | `NotificationFeed.jsx`, `AuditPanel.jsx` | done + tested |
| Schema, seed, reset (also deletes uploads) | `models.py`, `services.py` | done |
Docs: `docs/API_CONTRACT.md` (v0.2), `docs/DEMO_AND_TESTS.md` (demo script + the 12 acceptance tests).

## Day 2 checklist (gate: all ticked before Day 3)
- [ ] `pytest -q` shows 120 passed and `python scripts/verify_day2.py` shows ALL CHECKS PASSED on all three machines
- [ ] `npm test` in `frontend/` shows 7 passed (API running on a throwaway database)
- [ ] Technician window: replacement with no photo shows "Photos needed", then "Auto-approved" after uploading a photo
- [ ] A text file renamed to `.jpg` is refused with a clear message
- [ ] Customer window: lowering the limit (for example to 300) makes the next ₹400 routine finding "Needs approval"
- [ ] Person C: `python ../scripts/try_llm.py` run with a real key; result written down (live model, or the reason it fell back)
- [ ] Work merged to `main`, which is green

## Day 3 checklist (gate: all ticked before Day 4)
- [ ] `pytest -q` shows 130 passed; `python scripts/verify_day3.py` shows ALL CHECKS PASSED
- [ ] `npm test` in `frontend/` shows 13 passed (API running on a throwaway database)
- [ ] Customer window: the brake pads show as an approval card with cost, reason and evidence; Approve updates the header total to ₹1,800
- [ ] Decline on a safety item asks for confirmation, then shows the warning; the advisor window shows it under "Needs your attention"
- [ ] Ask -> advisor reply -> the answer appears in the customer's notifications -> customer approves
- [ ] "Verify record" says intact; "Demo: tamper with entry 3" says altered at entry 3

## Remaining schedule (corrected: today is Wed 2 Dec, deadline Mon 7 Dec)
| Day | Build | Verify |
|---|---|---|
| Wed 2 Dec (today) | Day 3 above | the checklist above |
| Thu 3 Dec | Completion proof: completion endpoint, verification rules wired in, extra-approval request, technician completion form, perceptual image hashing | tests 7, 8, 9 pass at API level |
| Fri 4 Dec | Before/after report screen with print view, one simulation button, all 12 acceptance tests automated. **Feature freeze Friday night.** | 12 of 12 pass twice in a row; a full timed run of the demo script |
| Sat 5 Dec | Bug fixes only. Three rehearsals, backup screen recording, update deck slides 3 and 6 to match what really works, jury Q&A | recording plays on a second machine |
| Sun 6 Dec | Final regression on a fresh clone, submission package, **submit by evening** | confirmation screenshot |
| Mon 7 Dec | Deadline day: buffer only, build nothing | |

**Cut order if you fall behind:** QR receipt, then the simulation button, then PDF download (keep the print view), then perceptual hashing (keep the exact SHA-256 check and change slide 6 to match), then the live LLM (keep the template). Never cut the policy engine, the verification statuses, the audit chain or the tamper test.

## Decisions made (change them on purpose, not by accident)
1. **Safety work always asks the customer.** It is not a setting. (`policy.py`, rule 2)
2. **Visit limit is cumulative** and counts only approved amounts (auto or customer). Pending/declined items do not count. Limit is inclusive.
3. **Verification precedence:** Incomplete Submission > Additional Approval Required > Review Required > Documentation Complete. All reasons are still listed.
   **Open item:** deck slide 3 says "Review required, completion evidence missing" for the brake pads. The engine returns **Incomplete Submission** for missing mandatory evidence. Align one of them before judges compare.
4. **One audit chain per visit.** Entry hash covers previous hash, event type, canonical JSON payload and timestamp. Tamper-**evident**, not tamper-proof.
5. **Money is whole rupees (int).** Never floats (the hash chain needs stable JSON).
6. **Live updates by 2-second polling,** not websockets.
7. **Repair ID** `RX-0001` is created with the finding and used everywhere.

## Honest limits (say them before the jury asks)
- Documentation checks do not certify a repair or vehicle safety.
- Today's duplicate check is exact (SHA-256): it flags identical files only. Perceptual hashing (Day 4) will also catch resized or re-saved copies, but not a retaken photo of the same part.
- Parts catalog and work-order events are simulated.
- Uploaded files are stored on the disk of the machine running the API (`UPLOAD_DIR`). For the demo, run ONE API and point every window at it.
- The AI explanation client was tested with mocked provider responses. Only `scripts/try_llm.py` with a real key proves the live provider works. The template fallback is always used when the model fails or breaks a rule.
- `docker-compose.yml` and the Postgres path were written but not run in the build environment: run `docker compose up` once today and fix anything that surprises you.
