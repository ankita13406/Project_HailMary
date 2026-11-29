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

**Tests** (should always be green on `main`): `cd backend && pytest -q`

## What exists after Day 1
| Piece | File | State |
|---|---|---|
| Consent policy engine (pure) | `backend/app/policy.py` | done + tested |
| Proof-of-Repair verification rules (pure) | `backend/app/verification.py` | done + tested (API endpoint comes Day 4) |
| Hash-chained audit log (pure) | `backend/app/audit.py` | done + tested |
| AI explanation guardrails + fallback | `backend/app/explainer.py` | done + tested (real LLM client: Person C, Day 2) |
| Schema, seed, reset | `models.py`, `services.py` | done |
| API: health, reset, visit, profile, findings, decisions, notifications, audit, verify, tamper | `main.py` | done + tested |
| Frontend scaffold, role switcher, 2s polling | `frontend/src` | done, shows live API data |
Docs: `docs/API_CONTRACT.md` (agree on this today), `docs/DEMO_AND_TESTS.md` (demo script + the 12 acceptance tests).

## Day 1 checklist (gate: all ticked before Day 2)
**Everyone (together, ~1 hour)**
- [ ] Read `docs/DEMO_AND_TESTS.md`; agree the five demo scenes and exact numbers.
- [ ] Agree `docs/API_CONTRACT.md` (change it deliberately, tell the others).
- [ ] Decide the missing-evidence status wording (see "Decisions" below) and align slide 3 of the deck.
- [ ] Create the git repo; branch rule: small branches, merge to `main` daily, `main` always runs.

**Person A (backend core):** [ ] run backend + `pytest -q` green on your machine · [ ] read `policy.py`/`verification.py` and challenge the rules · [ ] start Day 2 task: tighten the API (decision flow edge cases).
**Person B (frontend):** [ ] run frontend, see "connected" · [ ] open three role windows · [ ] sketch the customer approval card and technician finding form against the contract.
**Person C (AI/evidence/integrity):** [ ] pick the LLM provider, create a key with a spending cap · [ ] write the prompt that returns the `Explanation` JSON · [ ] read `test_explainer.py` and add 5 more golden technician notes.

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
- Duplicate-image detection (perceptual hash, Day 4) catches reused/resized photos, not a retaken photo of the same part.
- Parts catalog and work-order events are simulated.
- `docker-compose.yml` and the Postgres path were written but not run in the build environment: run `docker compose up` once today and fix anything that surprises you.
