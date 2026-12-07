# REPAIRX

**Your Car. Your Approval. Your Control.**

REPAIRX is a consent-based vehicle repair workflow. The customer sets rules for what a workshop may do without asking. Every repair is explained in plain language with photo evidence. Every approval, cost change and completion proof is recorded in a tamper-evident log, and the customer gets a repair record at the end.

> **REPAIRX documents; it does not certify.** It checks the paperwork against what the customer approved. It does not inspect the vehicle or certify the repair.

Built for the Tek Qubit hackathon (prototype round).

## What it does

| Area | What happens |
|---|---|
| **Consent profile** | The customer sets a spend limit and whether routine work is auto-approved. Safety work **always** asks, and this cannot be switched off. |
| **Findings and evidence** | The technician logs a finding with photos. Each file's SHA-256 is stored. A replacement without a photo is blocked. |
| **Approval and escalation** | Routine work within the limit is auto-approved. Everything else goes to the customer. Declining a safety item alerts the service advisor. |
| **Proof of repair** | At completion the rules check the evidence, the cost, the part number and the photos. Result: *Documentation Complete*, *Incomplete Submission*, *Additional Approval Required* or *Review Required*. A final cost above the approved amount needs fresh customer approval. |
| **Reused-photo check** | Perceptual hashing flags a photo reused from an earlier repair, including a resized copy. |
| **Audit log** | A hash chain records every event. A verify check fails at the exact entry that was edited. |
| **Repair record** | Before and after photos, approved versus actual cost, the checks, and who decided what. It can be printed or saved as PDF. |
| **ETA** | A simple rules-based estimate of the ready time, with demo buttons for "part delayed" and "customer slow". |

## Run it

You need **Git**, **Python 3.10 or newer** and **Node.js 18 or newer** (LTS). Docker is optional.

### 1. Clone

```powershell
git clone https://github.com/ankita13406/Project_HailMary.git
cd Project_HailMary
```

If the repo is private, sign in to GitHub with an account that has access.

### 2. Start the backend (first terminal)

**Windows (PowerShell):**
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
If PowerShell blocks the activate script, run `Set-ExecutionPolicy -Scope Process Bypass` once and try again.

**macOS / Linux:**
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Check it: open http://localhost:8000/health. It should show `"status":"ok"`. The API documentation is at http://localhost:8000/docs.

It uses **SQLite** by default, so there is nothing else to install.

### 3. Start the frontend (second terminal)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The page should show **API: connected**.

### 4. Open the three roles

Open each of these in its own browser window. They update live every 2 seconds.

- Customer: http://localhost:5173/?role=customer
- Technician: http://localhost:5173/?role=technician
- Service advisor: http://localhost:5173/?role=advisor

Press **Reset demo** at any time to return to the starting state.

### 5. Try the demo

1. **Customer:** keep the default rules (₹1,000 limit, routine work auto-approved).
2. **Technician:** log a cabin air filter (₹400, routine) with a photo. It is auto-approved.
3. **Technician:** log front brake pads (₹1,800, safety) with a photo. It goes to the customer with an explanation.
4. **Customer:** approve it. (To see escalation instead, decline it and watch the advisor window.)
5. **Technician:** submit completion with an *after* photo, the part (manufacturer `Brand X`, part number `ABC123`) and the final cost. Try a final cost of `2100` to see **Additional Approval Required** for the extra ₹300.
6. **Any window:** click **Repair record** for the final record. Use **Verify record**, then the demo tamper button, and verify again to see it fail at the edited entry.

Use real, different photos for before and after. Reusing the same photo is flagged on purpose.

## Check that it works

With the backend virtual environment active, run these from the repository root. Stop the API first (they use their own temporary database):

```bash
python scripts/acceptance_12.py     # the 12 acceptance tests as one PASS/FAIL table
python scripts/verify_all.py        # backend tests, HTTP checks, frontend build and tests, safety checks
```

Expected: `12 of 12 acceptance tests passed` and `ALL CHECKS PASSED` (a warning about uncommitted changes is normal while you are editing).

The backend tests alone: `cd backend && pytest -q`.

## Optional settings

- **PostgreSQL:** set `DATABASE_URL` before starting the API, for example `postgresql+psycopg://USER:PASSWORD@localhost:5432/repairx`. SQLite is the tested default for the demo.
- **Live AI explanations:** optional. Without a key, REPAIRX uses template explanations and everything still works. To use a language model, set `LLM_PROVIDER`, `LLM_API_KEY` and `LLM_MODEL` as environment variables before starting the API. Never commit a key.
- **Demo-only buttons** (reset, tamper test, ETA simulation) are on by default. Set `DEMO_MODE=0` to turn them off.
- **Docker:** `docker compose up` is provided but has **not been tested** on our machines.

## What is real and what is simulated

**Real:** the consent policy engine, evidence upload and SHA-256 hashing, perceptual image hashing, the Proof-of-Repair rules, the hash-chained audit log with its verify check, the approval and escalation flow, and the repair record.

**Simulated for the demo:** the parts catalog (a small fixed list), workshop times in the ETA, the "part delayed" and "customer slow" events, and SMS (shown in a log panel; nothing is sent). The data is a sample customer and vehicle.

## Known limits

- Documentation, not certification: a dishonest workshop can upload misleading photos. REPAIRX records and raises the cost of that; it does not inspect the work.
- Photo reuse detection catches the same or a resized photo. It does not catch a new photo of the same part.
- The audit log is **tamper-evident, not tamper-proof**: anyone with database write access could recompute the whole chain. The fix would be to anchor the latest hash somewhere the workshop cannot edit.
- iPhone HEIC photos are not supported. Switch the camera to "Most Compatible", or use JPEG or PNG.
- Single sample visit; there is no login. A role switcher stands in for accounts.

## Project layout

```
backend/    FastAPI app, rules (policy, verification, audit chain), tests
frontend/   React app (customer, technician, advisor screens, repair record)
scripts/    verification scripts (verify_all.py, acceptance_12.py)
docs/       API contract, demo script and the acceptance tests
```

## Team

- Ankita Dass
- Sneha