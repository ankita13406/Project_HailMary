# REPAIRX Day 3: customer approval, advisor loop, live notifications, tamper panel

**Today is Wednesday 2 December. Deadline: Monday 7 December.** (Earlier I gave you wrong dates, so the schedule in section 3 is the corrected one.)
**Goal for today:** the customer can approve, decline or ask about each repair from a proper approval card, the advisor can answer and follow up, and the tamper-evident record is visible and testable from the screen.
**Gate:** `pytest -q` shows **130 passed**, `python scripts\verify_day3.py` shows `ALL CHECKS PASSED`, `npm test` shows **13 passed**, and the browser checks in Step 5 work.

## What changes
- **Customer approval card:** reason, explanation, evidence thumbnails, cost, and Approve / Decline / Ask. Declining a **safety** repair needs a second click and shows: "REPAIRX cannot tell you whether the vehicle is safe to drive."
- **Ask loop:** the customer's question reaches the advisor, the card confirms what was sent, the advisor's answer returns the item to the customer (shown on the card and in notifications), who can then decide.
- **Every customer decision is confirmed** in the customer's own notification list (approved, declined, question sent), and the confirmation banner stays visible when you scroll.
- **Advisor view:** open questions, declined safety repairs, follow-up notes, and "reopen for customer".
- **Live notifications** per role, **decision history** per finding, and a **tamper-evident record panel** with Verify and a demo Tamper button.
- **Backend:** two small endpoints (`GET /findings/{id}/decisions`, `POST /findings/{id}/advisor-reply`), and startup now uses the modern FastAPI method, which removes most test warnings.
- **No new dependencies and no database change.**

## Step by step

### Step 1: save your work
```powershell
cd "D:\Tek Qubit\repairx"
git add . ; git commit -m "Save before Day 3"
```

### Step 2: apply this guide's code
Save this file as `REPAIRX_Day3_Guide.md` in the repo root (next to `extract_guide.py`) and run:
```powershell
python extract_guide.py REPAIRX_Day3_Guide.md --force
git status
```
**Verify:** 17 files changed or added (the same 17 as the first Day 3 version, now including the question-box fix). (The tool's closing line says "Expected 32 files": ignore it, that number is for Day 1.)

### Step 3: backend tests and the automatic check
```powershell
cd backend
.venv\Scripts\Activate.ps1
pytest -q
cd ..
python scripts\verify_day3.py
```
**Verify:** `130 passed`, then `ALL CHECKS PASSED. Day 3 backend gate: green.`

### Step 4: build the frontend
```powershell
cd frontend
npm run build
```
**Verify:** it ends with `built in ...`.

### Step 5: check it in the browser (about 10 minutes)
Start the API (`uvicorn app.main:app --reload --port 8000` in `backend`) and the frontend (`npm run dev` in `frontend`). Open three windows: `http://localhost:5173/?role=customer`, `?role=technician` and `?role=advisor`. Press **Reset demo**.

| Do this | Expect |
|---|---|
| Technician: Quick fill **Front brake pads**, add a photo, send | "Needs approval" |
| Customer window (within 2 seconds) | An approval card: "Replace front brake pads", Safety-related, ₹1800, the explanation, your photo, and Approve / Decline / Ask |
| Customer: **Decline** | A warning box with "Confirm decline" and "Go back". Nothing is declined yet |
| Customer: **Confirm decline** | Banner "...advisor will contact you...". The advisor window shows it under "Needs your attention" |
| Advisor: type a note, **Log follow-up and reopen for customer** | The item is back on the customer's card list |
| Customer: **Ask**, type "Is it urgent?", **Send question** | The question box closes. The card shows **Question sent to the service advisor.** and **You asked: “Is it urgent?”**. The customer's NOTIFICATIONS list shows "Your question about Replace front brake pads was sent...". The advisor window shows the question |
| Advisor: type a reply, **Send reply** | The reply appears in the customer's notifications, and the card is back with "Advisor: ..." showing the answer |
| Customer: **Approve** | The header shows approved extras ₹1800. "Decision history" under the finding lists every step |
| Any window: **Verify record** | "Record intact (N entries checked)" |
| Any window: **Demo: tamper with entry 3** | "Record altered at entry 3". Press **Show entries** to see the changed row highlighted |
| Technician: Quick fill **Cabin air filter**, add a photo | Auto-approved, and the customer's notifications say so |

### Step 6: frontend tests (API running on a throwaway database)
These reset the demo data, so use the demo database only.
```powershell
cd "D:\Tek Qubit\repairx\frontend"
$env:VITE_API_URL="http://localhost:8000"
npm test
```
**Verify:** `Tests  13 passed (13)`.

### Step 7: commit and push
```powershell
cd "D:\Tek Qubit\repairx"
git add .
git commit -m "Day 3: approval card, advisor loop, notifications, record panel"
git push
```

## Day 3 gate
- [ ] `pytest -q`: 130 passed
- [ ] `verify_day3.py`: ALL CHECKS PASSED
- [ ] `npm test`: 13 passed
- [ ] Every row of the Step 5 table works in the browser
- [ ] Work pushed, `main` is green

## Prepare for tomorrow (5 minutes, optional)
Thursday adds completion proof and perceptual image hashing. You can install the two image libraries now so tomorrow starts clean:
```powershell
cd backend
.venv\Scripts\Activate.ps1
pip install Pillow imagehash
```
**Verify:** `python -c "import PIL, imagehash; print('ok')"` prints `ok`.

## 3. Corrected schedule (today is Wed 2 Dec)
| Day | Build | Verify |
|---|---|---|
| **Wed 2 Dec (today)** | Day 3 | the gate above |
| **Thu 3 Dec** | Completion proof: completion endpoint, verification rules wired in, extra-approval request, technician completion form, perceptual image hashing | tests 7, 8, 9 pass at API level |
| **Fri 4 Dec** | Before/after report with print view, one simulation button, all 12 acceptance tests automated. **Feature freeze Friday night** | 12 of 12 pass twice in a row, plus a full timed run of the demo |
| **Sat 5 Dec** | Bug fixes only. Three rehearsals, backup screen recording, update deck slides 3 and 6, jury Q&A | recording plays on a second machine |
| **Sun 6 Dec** | Final regression on a fresh clone, submission package, **submit by evening** | confirmation screenshot |
| **Mon 7 Dec** | Deadline day: buffer only | |

**Cut order if you fall behind:** QR receipt, then the simulation button, then PDF download (keep the print view), then perceptual hashing (keep the exact SHA-256 check and change slide 6 to match), then the live LLM (keep the template). Never cut the policy engine, the verification statuses, the audit chain or the tamper test.

---

## 5. All the code

### `backend/app/main.py`

```python
import os
from contextlib import asynccontextmanager
from typing import Literal, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import audit, services
from . import evidence as ev
from .db import Base, engine, get_db
from .explainer import explain
from .llm import get_llm
from .models import (AuditEntry, ConsentProfile, Decision, Evidence, Finding, Notification, Visit)
from .policy import (Category, CustomerDecision, FindingInput, Outcome, Profile,
                     decision_effects, evaluate)

DEMO_MODE = os.getenv("DEMO_MODE", "1") == "1"

STATUS_MAP = {Outcome.AUTO_APPROVE: "AUTO_APPROVED",
              Outcome.ASK_CUSTOMER: "PENDING_APPROVAL",
              Outcome.BLOCK_NEEDS_PHOTOS: "BLOCKED_NEEDS_PHOTOS"}


def _startup():
    Base.metadata.create_all(engine)
    from .db import SessionLocal
    s = SessionLocal()
    try:
        exists = s.get(Visit, services.DEMO_VISIT_ID) is not None
    finally:
        s.close()  # release the open transaction BEFORE drop_all, or Postgres waits forever on its lock
    if not exists:
        services.reset_and_seed()


@asynccontextmanager
async def lifespan(_app):
    _startup()
    yield


app = FastAPI(title="REPAIRX API", version="0.3.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

# ---------- schemas ----------
class ProfileUpdate(BaseModel):
    spend_limit_inr: Optional[int] = Field(default=None, ge=0)
    routine_auto_approve: Optional[bool] = None
    replacement_requires_photos: Optional[bool] = None


class FindingCreate(BaseModel):
    component_code: str
    title: str
    technician_note: str
    category: Literal["routine", "safety"]
    is_replacement: bool = False
    estimated_cost_inr: int = Field(gt=0)
    # submit=True: evaluate the policy immediately (Day 1 behaviour; photo_count is a stand-in for photos).
    # submit=False: create a DRAFT, upload evidence, then call POST /findings/{id}/submit.
    submit: bool = True
    photo_count: int = Field(default=0, ge=0)


class DecisionBody(BaseModel):
    decision: Literal["APPROVE", "DECLINE", "ASK"]
    note: Optional[str] = Field(default=None, max_length=500)


class AdvisorReplyBody(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    reopen: bool = False  # only for a declined safety repair: let the customer decide again


def finding_dict(f: Finding) -> dict:
    return {"id": f.id, "repair_id": f.repair_id, "visit_id": f.visit_id,
            "component_code": f.component_code, "title": f.title,
            "technician_note": f.technician_note, "category": f.category,
            "is_replacement": f.is_replacement, "estimated_cost_inr": f.estimated_cost_inr,
            "photo_count": f.photo_count, "status": f.status,
            "policy_outcome": f.policy_outcome, "policy_reason": f.policy_reason,
            "approved_amount_inr": f.approved_amount_inr, "explanation": f.explanation,
            "created_at": f.created_at}


def evidence_dict(e: Evidence, extra: Optional[dict] = None) -> dict:
    d = {"id": e.id, "finding_id": e.finding_id, "stage": e.stage, "kind": e.kind,
         "filename": e.filename, "sha256": e.sha256, "uploaded_at": e.uploaded_at,
         "url": f"/evidence/{e.id}/file"}
    if extra:
        d.update(extra)
    return d


def profile_dict(p: ConsentProfile) -> dict:
    return {"routine_auto_approve": p.routine_auto_approve,
            "replacement_requires_photos": p.replacement_requires_photos,
            "spend_limit_inr": p.spend_limit_inr, "safety_always_ask": True}


def get_visit_or_404(db: Session, visit_id: str) -> Visit:
    v = db.get(Visit, visit_id)
    if not v:
        raise HTTPException(404, "visit not found")
    return v


def photo_count(db: Session, finding_id: int) -> int:
    return db.scalar(select(func.count()).select_from(Evidence).where(
        Evidence.finding_id == finding_id, Evidence.stage == "finding",
        Evidence.kind == "finding_photo")) or 0


def apply_policy(db: Session, f: Finding, visit: Visit, has_photos: bool) -> None:
    """Runs the consent policy for a finding and records the outcome, audit entry and notification."""
    p = visit.profile
    profile = Profile(p.routine_auto_approve, p.replacement_requires_photos, p.spend_limit_inr)
    total = services.running_total(db, f.visit_id)
    result = evaluate(FindingInput(Category(f.category), f.is_replacement,
                                   f.estimated_cost_inr, has_photos), profile, total)
    f.status = STATUS_MAP[result.outcome]
    f.policy_outcome = result.outcome.value
    f.policy_reason = result.reason
    f.approved_amount_inr = f.estimated_cost_inr if result.outcome == Outcome.AUTO_APPROVE else None
    services.append_audit(db, f.visit_id, "POLICY_EVALUATED",
                          {"repair_id": f.repair_id, "outcome": result.outcome.value, "reason": result.reason})
    if result.outcome == Outcome.AUTO_APPROVE:
        db.add(Decision(finding_id=f.id, actor="system", decision="AUTO_APPROVED", amount_inr=f.estimated_cost_inr))
        services.notify(db, f.visit_id, "customer", f"{f.title} (₹{f.estimated_cost_inr}) was auto-approved under your rules.")
    elif result.outcome == Outcome.ASK_CUSTOMER:
        services.notify(db, f.visit_id, "customer", f"Approval needed: {f.title} (₹{f.estimated_cost_inr}).")
    else:
        services.notify(db, f.visit_id, "technician", f"Add photos before sending: {f.title}.")


# ---------- endpoints ----------
@app.get("/health")
def health():
    return {"status": "ok", "demo_mode": DEMO_MODE, "llm_configured": get_llm() is not None}


@app.post("/demo/reset")
def demo_reset():
    return {"visit_id": services.reset_and_seed(), "status": "reset"}


@app.get("/visits/{visit_id}")
def get_visit(visit_id: str, db: Session = Depends(get_db)):
    v = get_visit_or_404(db, visit_id)
    return {"id": v.id, "customer_name": v.customer_name, "vehicle": v.vehicle,
            "profile": profile_dict(v.profile),
            "running_total_inr": services.running_total(db, visit_id),
            "findings": [finding_dict(f) for f in v.findings]}


@app.put("/visits/{visit_id}/profile")
def update_profile(visit_id: str, body: ProfileUpdate, db: Session = Depends(get_db)):
    v = get_visit_or_404(db, visit_id)
    changes = body.model_dump(exclude_none=True)
    for k, val in changes.items():
        setattr(v.profile, k, val)
    services.append_audit(db, visit_id, "PROFILE_UPDATED", changes)
    db.commit()
    return profile_dict(v.profile)


@app.post("/visits/{visit_id}/findings", status_code=201)
def create_finding(visit_id: str, body: FindingCreate, db: Session = Depends(get_db)):
    v = get_visit_or_404(db, visit_id)
    f = Finding(visit_id=visit_id, component_code=body.component_code, title=body.title,
                technician_note=body.technician_note, category=body.category,
                is_replacement=body.is_replacement, estimated_cost_inr=body.estimated_cost_inr,
                photo_count=0 if not body.submit else body.photo_count,
                status="DRAFT", policy_outcome="NOT_EVALUATED", policy_reason="Not submitted yet.",
                explanation=explain(body.technician_note, body.title, body.category,
                                    body.component_code, llm=get_llm()))
    db.add(f)
    db.flush()
    f.repair_id = f"RX-{f.id:04d}"
    services.append_audit(db, visit_id, "FINDING_LOGGED",
                          {"repair_id": f.repair_id, "component_code": f.component_code,
                           "category": f.category, "estimated_cost_inr": f.estimated_cost_inr})
    if body.submit:
        apply_policy(db, f, v, has_photos=body.photo_count > 0)
    db.commit()
    return finding_dict(f)


@app.post("/findings/{finding_id}/evidence", status_code=201)
def upload_evidence(finding_id: int, file: UploadFile = File(...), stage: str = Form("finding"),
                    kind: str = Form("finding_photo"), db: Session = Depends(get_db)):
    f = db.get(Finding, finding_id)
    if not f:
        raise HTTPException(404, "finding not found")
    problem = ev.validate_stage_kind(stage, kind)
    if problem:
        raise HTTPException(422, problem)
    allowed_status = {"finding": ("DRAFT", "BLOCKED_NEEDS_PHOTOS"), "completion": ("AUTO_APPROVED", "APPROVED")}[stage]
    if f.status not in allowed_status:
        raise HTTPException(409, f"{stage} evidence cannot be added while the finding is {f.status}")

    data = file.file.read(ev.MAX_BYTES + 1)
    if len(data) > ev.MAX_BYTES:
        raise HTTPException(413, f"file is larger than {ev.MAX_BYTES // (1024 * 1024)} MB")
    if not data:
        raise HTTPException(422, "file is empty")
    detected = ev.detect_file_type(data)
    if not detected:
        raise HTTPException(415, "unsupported file type. Use JPEG, PNG, WebP or MP4 (iPhone HEIC photos are not supported: switch the camera to 'Most Compatible').")
    mime, family = detected
    if not ev.kind_matches_family(kind, family):
        raise HTTPException(422, f"kind '{kind}' needs a {ev.expected_family(kind)} file, got a {family}")

    sha = ev.sha256_hex(data)
    # exact-duplicate flag: same bytes already uploaded for this or another finding
    twins = db.scalars(select(Evidence).where(Evidence.sha256 == sha)).all()
    duplicates = []
    for t in twins:
        other = db.get(Finding, t.finding_id)
        duplicates.append({"evidence_id": t.id, "repair_id": other.repair_id if other else None,
                           "same_finding": t.finding_id == f.id})

    row = Evidence(finding_id=f.id, stage=stage, kind=kind, filename=ev.safe_filename(file.filename), sha256=sha)
    db.add(row)
    db.flush()
    path = ev.storage_path(f.id, row.id, row.filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as out:
        out.write(data)
    f.photo_count = photo_count(db, f.id)
    services.append_audit(db, f.visit_id, "EVIDENCE_ADDED",
                          {"repair_id": f.repair_id, "evidence_id": row.id, "stage": stage, "kind": kind,
                           "filename": row.filename, "sha256": sha})
    db.commit()
    return evidence_dict(row, {"exact_duplicate_of": duplicates})


@app.get("/findings/{finding_id}/evidence")
def list_evidence(finding_id: int, db: Session = Depends(get_db)):
    if not db.get(Finding, finding_id):
        raise HTTPException(404, "finding not found")
    rows = db.scalars(select(Evidence).where(Evidence.finding_id == finding_id).order_by(Evidence.id)).all()
    return [evidence_dict(r) for r in rows]


@app.get("/evidence/{evidence_id}/file")
def evidence_file(evidence_id: int, db: Session = Depends(get_db)):
    row = db.get(Evidence, evidence_id)
    if not row:
        raise HTTPException(404, "evidence not found")
    path = ev.storage_path(row.finding_id, row.id, row.filename)
    if not os.path.isfile(path):
        raise HTTPException(404, "evidence file is missing on disk")
    with open(path, "rb") as fh:
        head = fh.read(16)
    detected = ev.detect_file_type(head)
    return FileResponse(path, media_type=detected[0] if detected else "application/octet-stream")


@app.post("/findings/{finding_id}/submit")
def submit_finding(finding_id: int, db: Session = Depends(get_db)):
    """Runs the consent policy using the evidence actually uploaded for this finding."""
    f = db.get(Finding, finding_id)
    if not f:
        raise HTTPException(404, "finding not found")
    if f.status not in ("DRAFT", "BLOCKED_NEEDS_PHOTOS"):
        raise HTTPException(409, f"finding is {f.status}; it cannot be submitted again")
    v = get_visit_or_404(db, f.visit_id)
    apply_policy(db, f, v, has_photos=photo_count(db, f.id) > 0)
    db.commit()
    return finding_dict(f)


@app.post("/findings/{finding_id}/decision")
def customer_decision(finding_id: int, body: DecisionBody, db: Session = Depends(get_db)):
    f = db.get(Finding, finding_id)
    if not f:
        raise HTTPException(404, "finding not found")
    if f.status not in ("PENDING_APPROVAL", "CLARIFICATION_REQUESTED"):
        raise HTTPException(409, f"finding is {f.status}; a decision cannot be recorded now")
    fx = decision_effects(Category(f.category), CustomerDecision(body.decision))
    f.status = fx.finding_status
    if fx.approved:
        f.approved_amount_inr = f.estimated_cost_inr
    db.add(Decision(finding_id=f.id, actor="customer", decision=body.decision,
                    amount_inr=f.estimated_cost_inr if fx.approved else None, note=body.note))
    services.append_audit(db, f.visit_id, "CUSTOMER_DECISION",
                          {"repair_id": f.repair_id, "decision": body.decision,
                           "amount_inr": f.estimated_cost_inr if fx.approved else None})
    if fx.escalate_to_advisor:
        services.notify(db, f.visit_id, "advisor",
                        f"Customer declined safety-related repair {f.repair_id} ({f.title}). Please follow up.")
        services.append_audit(db, f.visit_id, "ADVISOR_ESCALATION", {"repair_id": f.repair_id})
    if body.decision == "ASK":
        services.notify(db, f.visit_id, "advisor", f"Customer question on {f.repair_id} ({f.title}): {body.note or ''}")
    # confirmation in the customer's own notification list, so every decision is visibly acknowledged
    if body.decision == "APPROVE":
        confirm = f"You approved {f.title} (₹{f.estimated_cost_inr}). The decision is recorded."
    elif body.decision == "DECLINE":
        confirm = f"You declined {f.title}." + (" A service advisor will contact you." if f.category == "safety" else "")
    else:
        confirm = f"Your question about {f.title} was sent to the service advisor: \u201c{body.note or ''}\u201d"
    services.notify(db, f.visit_id, "customer", confirm)
    db.commit()
    return {"finding": finding_dict(f), "escalated_to_advisor": fx.escalate_to_advisor,
            "customer_message": fx.customer_message}


@app.get("/findings/{finding_id}/decisions")
def list_decisions(finding_id: int, db: Session = Depends(get_db)):
    if not db.get(Finding, finding_id):
        raise HTTPException(404, "finding not found")
    rows = db.scalars(select(Decision).where(Decision.finding_id == finding_id).order_by(Decision.id)).all()
    return [{"id": d.id, "actor": d.actor, "decision": d.decision, "amount_inr": d.amount_inr,
             "note": d.note, "created_at": d.created_at} for d in rows]


@app.post("/findings/{finding_id}/advisor-reply")
def advisor_reply(finding_id: int, body: AdvisorReplyBody, db: Session = Depends(get_db)):
    """Advisor answers a customer question, or follows up after a declined safety repair."""
    f = db.get(Finding, finding_id)
    if not f:
        raise HTTPException(404, "finding not found")
    if f.status == "CLARIFICATION_REQUESTED":
        f.status = "PENDING_APPROVAL"  # the customer can now decide with the answer in hand
        kind, label = "ADVISOR_REPLY", "REPLY"
    elif f.status == "DECLINED" and f.category == "safety":
        kind, label = "ADVISOR_FOLLOW_UP", "REOPENED" if body.reopen else "FOLLOW_UP"
        if body.reopen:
            f.status = "PENDING_APPROVAL"
    else:
        raise HTTPException(409, f"finding is {f.status}; there is nothing for an advisor to reply to")
    db.add(Decision(finding_id=f.id, actor="advisor", decision=label, note=body.message))
    services.append_audit(db, f.visit_id, kind, {"repair_id": f.repair_id, "outcome": label})
    services.notify(db, f.visit_id, "customer", f"Service advisor on {f.repair_id} ({f.title}): {body.message}")
    db.commit()
    return finding_dict(f)


@app.get("/visits/{visit_id}/notifications")
def notifications(visit_id: str, audience: Optional[str] = None, db: Session = Depends(get_db)):
    get_visit_or_404(db, visit_id)
    q = select(Notification).where(Notification.visit_id == visit_id).order_by(Notification.id)
    if audience:
        q = q.where(Notification.audience == audience)
    return [{"id": n.id, "audience": n.audience, "channel": n.channel, "message": n.message,
             "created_at": n.created_at} for n in db.scalars(q).all()]


@app.get("/visits/{visit_id}/audit")
def get_audit(visit_id: str, db: Session = Depends(get_db)):
    get_visit_or_404(db, visit_id)
    return services.audit_entries_as_dicts(db, visit_id)


@app.get("/visits/{visit_id}/audit/verify")
def verify_audit(visit_id: str, db: Session = Depends(get_db)):
    get_visit_or_404(db, visit_id)
    return audit.verify_chain(services.audit_entries_as_dicts(db, visit_id))


@app.post("/demo/tamper/{visit_id}")
def demo_tamper(visit_id: str, seq: int = 3, db: Session = Depends(get_db)):
    """DEMO ONLY: silently edits one audit entry so the live tamper test can be shown."""
    if not DEMO_MODE:
        raise HTTPException(403, "demo mode disabled")
    row = db.scalars(select(AuditEntry).where(AuditEntry.visit_id == visit_id, AuditEntry.seq == seq)).first()
    if not row:
        raise HTTPException(404, "audit entry not found")
    row.payload = {**row.payload, "tampered": True}
    db.commit()
    return {"tampered_seq": seq}
```

### `backend/tests/test_api_advisor.py`

```python
"""Day 3: customer decisions, the Ask-a-question loop, advisor follow-up after a declined safety repair."""
V = "/visits/V-1001"
BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800, photo_count=2)
AIR = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
           technician_note="Cabin air filter is dirty.", category="routine",
           is_replacement=True, estimated_cost_inr=400, photo_count=1)


def make(client, body=BRAKES, **over):
    r = client.post(f"{V}/findings", json={**body, **over})
    assert r.status_code == 201, r.text
    return r.json()


def decide(client, fid, decision, note=None):
    return client.post(f"/findings/{fid}/decision", json={"decision": decision, "note": note})


def reply(client, fid, message="Hello", reopen=False):
    return client.post(f"/findings/{fid}/advisor-reply", json={"message": message, "reopen": reopen})


def notes(client, audience):
    return [n["message"] for n in client.get(f"{V}/notifications", params={"audience": audience}).json()]


def test_approve_records_decision_history_and_total(client):
    f = make(client)
    assert decide(client, f["id"], "APPROVE").json()["finding"]["status"] == "APPROVED"
    hist = client.get(f"/findings/{f['id']}/decisions").json()
    assert [(h["actor"], h["decision"], h["amount_inr"]) for h in hist] == [("customer", "APPROVE", 1800)]
    assert client.get(V).json()["running_total_inr"] == 1800


def test_auto_approved_item_shows_system_decision(client):
    f = make(client, AIR)
    hist = client.get(f"/findings/{f['id']}/decisions").json()
    assert [(h["actor"], h["decision"]) for h in hist] == [("system", "AUTO_APPROVED")]


def test_ask_question_goes_to_advisor_and_advisor_reply_reopens_for_customer(client):
    f = make(client)
    r = decide(client, f["id"], "ASK", "Is it urgent?").json()
    assert r["finding"]["status"] == "CLARIFICATION_REQUESTED" and not r["escalated_to_advisor"]
    assert any("Is it urgent?" in m for m in notes(client, "advisor"))
    rep = reply(client, f["id"], "Please do it this week.").json()
    assert rep["status"] == "PENDING_APPROVAL"
    assert any("Please do it this week." in m for m in notes(client, "customer"))
    assert decide(client, f["id"], "APPROVE").json()["finding"]["status"] == "APPROVED"
    actors = [(h["actor"], h["decision"]) for h in client.get(f"/findings/{f['id']}/decisions").json()]
    assert actors == [("customer", "ASK"), ("advisor", "REPLY"), ("customer", "APPROVE")]


def test_customer_can_decide_without_waiting_for_the_advisor(client):
    f = make(client)
    decide(client, f["id"], "ASK", "Question")
    assert decide(client, f["id"], "DECLINE").json()["finding"]["status"] == "DECLINED"


def test_declined_safety_repair_escalates_then_advisor_follow_up(client):
    f = make(client)
    r = decide(client, f["id"], "DECLINE").json()
    assert r["escalated_to_advisor"] and "safe to drive" in r["customer_message"]
    follow = reply(client, f["id"], "Called the customer.").json()
    assert follow["status"] == "DECLINED"                      # follow-up alone does not reopen
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert "ADVISOR_ESCALATION" in events and "ADVISOR_FOLLOW_UP" in events


def test_advisor_can_reopen_a_declined_safety_repair_for_the_customer(client):
    f = make(client)
    decide(client, f["id"], "DECLINE")
    assert reply(client, f["id"], "Let's talk it through.", reopen=True).json()["status"] == "PENDING_APPROVAL"
    assert decide(client, f["id"], "APPROVE").json()["finding"]["status"] == "APPROVED"
    assert client.get(V).json()["running_total_inr"] == 1800


def test_advisor_reply_not_allowed_when_nothing_to_answer(client):
    pending = make(client)                       # waiting for the customer
    assert reply(client, pending["id"]).status_code == 409
    routine = make(client, AIR, estimated_cost_inr=5000)   # over the limit: pending, routine
    decide(client, routine["id"], "DECLINE")                # declined ROUTINE work needs no advisor
    assert reply(client, routine["id"]).status_code == 409
    assert reply(client, 99999).status_code == 404
    assert client.get("/findings/99999/decisions").status_code == 404


def test_reply_validation(client):
    f = make(client)
    decide(client, f["id"], "ASK", "q")
    assert client.post(f"/findings/{f['id']}/advisor-reply", json={"message": ""}).status_code == 422
    assert client.post(f"/findings/{f['id']}/advisor-reply", json={"message": "x" * 501}).status_code == 422


def test_whole_conversation_is_audited_and_chain_verifies_then_detects_tampering(client):
    f = make(client)
    decide(client, f["id"], "ASK", "Why now?")
    reply(client, f["id"], "Pads are below the limit.")
    decide(client, f["id"], "APPROVE")
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert events[-3:] == ["CUSTOMER_DECISION", "ADVISOR_REPLY", "CUSTOMER_DECISION"]
    assert client.get(f"{V}/audit/verify").json()["ok"] is True
    client.post("/demo/tamper/V-1001", params={"seq": 5})
    r = client.get(f"{V}/audit/verify").json()
    assert r["ok"] is False and r["first_bad_seq"] == 5


def test_every_customer_decision_is_confirmed_in_the_customer_notifications(client):
    a = make(client)
    decide(client, a["id"], "ASK", "Is it urgent?")
    assert any("Your question about Replace front brake pads was sent to the service advisor" in m and "Is it urgent?" in m
               for m in notes(client, "customer"))
    decide(client, a["id"], "APPROVE")
    assert any(m.startswith("You approved Replace front brake pads (₹1800)") for m in notes(client, "customer"))
    b = make(client, component_code="BRAKE_ROTOR_FRONT", title="Replace front rotors")
    decide(client, b["id"], "DECLINE")
    assert any("You declined Replace front rotors. A service advisor will contact you." in m for m in notes(client, "customer"))
    r = make(client, AIR, estimated_cost_inr=5000)            # routine, over the limit: asks the customer
    decide(client, r["id"], "DECLINE")
    assert any(m == "You declined Replace cabin air filter." for m in notes(client, "customer"))
```

### `scripts/verify_day3.py`

```python
"""Day 3 verification. Run from the repo root:  python scripts/verify_day3.py
Starts the API on a temporary database and exercises approve / decline / ask / advisor loops over real HTTP."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
PORT = 8767
BASE = f"http://127.0.0.1:{PORT}"
results = []


def check(name, ok, detail=""):
    results.append((name, ok))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""))


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        return e.code, None


BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800, photo_count=2)


def new_brakes():
    return call("POST", "/visits/V-1001/findings", BRAKES)[1]


def notes(aud):
    return [n["message"] for n in call("GET", f"/visits/V-1001/notifications?audience={aud}")[1]]


def main():
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], cwd=BACKEND, capture_output=True, text=True)
    last = (p.stdout.strip().splitlines() or [""])[-1]
    check("pytest suite is green", p.returncode == 0, last)
    print("      " + last)

    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/v3.db", "UPLOAD_DIR": f"{tmp}/uploads", "DEMO_MODE": "1",
           "LLM_PROVIDER": "", "LLM_API_KEY": "", "LLM_MODEL": ""}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)], cwd=BACKEND,
                              env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        up = False
        for _ in range(40):
            try:
                if call("GET", "/health")[0] == 200:
                    up = True
                    break
            except Exception:
                time.sleep(0.25)
        check("API starts", up)
        if not up:
            return
        call("POST", "/demo/reset")

        f = new_brakes()
        s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "APPROVE"})
        check("Customer approves the ₹1,800 brake pads", s == 200 and r["finding"]["status"] == "APPROVED")
        s, v = call("GET", "/visits/V-1001")
        check("Approved amount counts toward the visit total", v["running_total_inr"] == 1800)
        s, h = call("GET", f"/findings/{f['id']}/decisions")
        check("Decision history is recorded", s == 200 and [(x["actor"], x["decision"]) for x in h] == [("customer", "APPROVE")])

        call("POST", "/demo/reset")
        f = new_brakes()
        s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "ASK", "note": "Is it urgent?"})
        check("Customer question reaches the advisor", s == 200 and any("Is it urgent?" in m for m in notes("advisor")))
        s, r = call("POST", f"/findings/{f['id']}/advisor-reply", {"message": "Within the week."})
        check("Advisor reply sends the finding back to the customer", s == 200 and r["status"] == "PENDING_APPROVAL")
        check("Customer sees the advisor's answer", any("Within the week." in m for m in notes("customer")))
        s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "APPROVE"})
        check("Customer approves after the answer", s == 200 and r["finding"]["status"] == "APPROVED")

        call("POST", "/demo/reset")
        f = new_brakes()
        s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "DECLINE"})
        check("Declining safety work escalates and shows the warning", s == 200 and r["escalated_to_advisor"] and "safe to drive" in r["customer_message"])
        s, r = call("POST", f"/findings/{f['id']}/advisor-reply", {"message": "Called the customer.", "reopen": True})
        check("Advisor can reopen the declined safety repair", s == 200 and r["status"] == "PENDING_APPROVAL")
        s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "APPROVE"})
        check("Customer approves the reopened repair", s == 200 and r["finding"]["status"] == "APPROVED")
        s, _ = call("POST", f"/findings/{f['id']}/advisor-reply", {"message": "late"})
        check("Advisor reply with nothing to answer is refused (409)", s == 409)

        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Audit chain verifies after the whole conversation", s == 200 and v["ok"] is True)
        call("POST", "/demo/tamper/V-1001?seq=4")
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Tampering is detected at the exact entry", s == 200 and v["ok"] is False and v["first_bad_seq"] == 4)
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
        shutil.rmtree(tmp, ignore_errors=True)

    fe = os.path.join(ROOT, "frontend")
    npm = shutil.which("npm")
    if npm and os.path.isdir(os.path.join(fe, "node_modules")):
        b = subprocess.run([npm, "run", "build"], cwd=fe, capture_output=True, text=True, shell=(os.name == "nt"))
        check("Frontend builds", b.returncode == 0, b.stderr[-200:])
    else:
        print("SKIP  Frontend build (run `npm install` in frontend/ first)")


if __name__ == "__main__":
    main()
    failed = [r for r in results if not r[1]]
    print("\n" + ("ALL CHECKS PASSED. Day 3 backend gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
```

### `frontend/src/api.js`

```javascript
// Single place for API calls. Add new calls here so screens stay thin.
export const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function errorText(res) {
  try {
    const body = await res.json();
    return typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail || body);
  } catch {
    return `${res.status} ${res.statusText}`;
  }
}

async function req(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, { headers: { "Content-Type": "application/json" }, ...options });
  if (!res.ok) throw new Error(await errorText(res));
  return res.json();
}

export const evidenceUrl = (url) => `${BASE}${url}`;

export const api = {
  health: () => req("/health"),
  reset: () => req("/demo/reset", { method: "POST" }),
  visit: (id) => req(`/visits/${id}`),
  updateProfile: (id, body) => req(`/visits/${id}/profile`, { method: "PUT", body: JSON.stringify(body) }),
  // Technician flow: create a draft, upload evidence, then submit (runs the consent policy).
  createDraft: (id, body) => req(`/visits/${id}/findings`, { method: "POST", body: JSON.stringify({ ...body, submit: false }) }),
  uploadEvidence: async (findingId, file, kind = "finding_photo", stage = "finding") => {
    const form = new FormData(); // no Content-Type header: the browser sets the multipart boundary
    form.append("file", file);
    form.append("stage", stage);
    form.append("kind", kind);
    const res = await fetch(`${BASE}/findings/${findingId}/evidence`, { method: "POST", body: form });
    if (!res.ok) throw new Error(await errorText(res));
    return res.json();
  },
  submitFinding: (findingId) => req(`/findings/${findingId}/submit`, { method: "POST" }),
  listEvidence: (findingId) => req(`/findings/${findingId}/evidence`),
  decisions: (findingId) => req(`/findings/${findingId}/decisions`),
  advisorReply: (findingId, message, reopen = false) =>
    req(`/findings/${findingId}/advisor-reply`, { method: "POST", body: JSON.stringify({ message, reopen }) }),
  decide: (findingId, decision, note) =>
    req(`/findings/${findingId}/decision`, { method: "POST", body: JSON.stringify({ decision, note }) }),
  notifications: (id, audience) => req(`/visits/${id}/notifications${audience ? `?audience=${audience}` : ""}`),
  audit: (id) => req(`/visits/${id}/audit`),
  verifyAudit: (id) => req(`/visits/${id}/audit/verify`),
  tamper: (id, seq) => req(`/demo/tamper/${id}?seq=${seq}`, { method: "POST" }),
};
```

### `frontend/src/hooks.js`

```javascript
import { useCallback, useEffect, useState } from "react";

// Role lives in the URL (?role=customer) so you can open three windows side by side for the demo.
export function useRole() {
  const [role, setRole] = useState(new URLSearchParams(window.location.search).get("role") || "customer");
  const change = (r) => {
    const url = new URL(window.location.href);
    url.searchParams.set("role", r);
    window.history.replaceState({}, "", url);
    setRole(r);
  };
  return [role, change];
}

// Poll every 2 seconds. Simple, reliable, looks live in the demo.
export function usePolling(fn, ms = 2000) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const run = useCallback(async () => {
    try { setData(await fn()); setError(null); } catch (e) { setError(e.message); }
  }, [fn]);
  useEffect(() => { run(); const t = setInterval(run, ms); return () => clearInterval(t); }, [run, ms]);
  return { data, error, refresh: run };
}
```

### `frontend/src/App.jsx`

```jsx
import React, { useCallback } from "react";
import { api } from "./api.js";
import { useRole, usePolling } from "./hooks.js";
import ProfileCard from "./components/ProfileCard.jsx";
import FindingForm from "./components/FindingForm.jsx";
import FindingsList from "./components/FindingsList.jsx";
import CustomerView from "./components/CustomerView.jsx";
import AdvisorView from "./components/AdvisorView.jsx";
import NotificationFeed from "./components/NotificationFeed.jsx";
import AuditPanel from "./components/AuditPanel.jsx";

const VISIT = "V-1001";
const ROLES = ["customer", "technician", "advisor"];

export default function App() {
  const [role, setRole] = useRole();
  const health = usePolling(api.health, 5000);
  const visit = usePolling(useCallback(() => api.visit(VISIT), []));
  const v = visit.data;

  return (
    <div className="page">
      <header>
        <div>
          <h1>REPAIRX</h1>
          <p className="tag">Your Car. Your Approval. Your Control.</p>
        </div>
        <div className="roles">
          {ROLES.map((r) => (
            <button key={r} className={r === role ? "active" : ""} onClick={() => setRole(r)}>{r}</button>
          ))}
        </div>
      </header>

      <section className="card status">
        <span><b>API:</b> {health.error ? <span className="bad">unreachable ({health.error})</span> : health.data ? <span className="ok">connected</span> : "checking..."}</span>
        {health.data && <span className="muted"> · AI explanation: {health.data.llm_configured ? "live model" : "template only"}</span>}
        {v && <span className="muted"> · Visit {v.id} · approved extras so far: ₹{v.running_total_inr}</span>}
        <button className="ghost right" onClick={async () => { await api.reset(); visit.refresh(); }}>Reset demo</button>
      </section>

      {!v && <p>Loading...</p>}
      {v && role === "customer" && <CustomerView visit={v} onChanged={visit.refresh} />}
      {v && role === "advisor" && <AdvisorView visit={v} onChanged={visit.refresh} />}
      {v && role === "technician" && (
        <>
          <ProfileCard visitId={VISIT} profile={v.profile} editable={false} />
          <FindingForm visitId={VISIT} onDone={visit.refresh} />
          <FindingsList findings={v.findings} role="technician" onChanged={visit.refresh} />
          <NotificationFeed visitId={VISIT} audience="technician" />
        </>
      )}
      {v && <AuditPanel visitId={VISIT} demoMode={!!health.data?.demo_mode} />}
      {v && <p className="note">Next (Day 4): completion proof and the verification report.</p>}
    </div>
  );
}
```

### `frontend/src/styles.css`

```css
:root { --ink:#262A2E; --muted:#5B6168; --bg:#F6F7F8; --line:#D9DCDF; --accent:#D64A1F; --accent-dark:#A93A16; }
* { box-sizing: border-box; }
body { margin:0; background:var(--bg); color:var(--ink); font-family: Calibri, "Segoe UI", system-ui, sans-serif; }
.page { max-width: 960px; margin: 0 auto; padding: 24px; }
header { display:flex; justify-content:space-between; align-items:center; margin-bottom:16px; }
h1 { margin:0; font-size:34px; letter-spacing:1px; }
.tag { margin:2px 0 0; color:var(--muted); }
.roles button { margin-left:8px; padding:8px 14px; border:1px solid var(--ink); background:#fff; border-radius:8px; cursor:pointer; text-transform:capitalize; }
.roles button.active { background:var(--ink); color:#fff; }
.card { background:#fff; border:1px solid var(--line); border-radius:12px; padding:16px 20px; margin-bottom:14px; box-shadow:0 2px 8px rgba(0,0,0,.05); }
.card.status { display:flex; align-items:center; gap:4px; flex-wrap:wrap; }
.eyebrow { color:var(--accent-dark); font-size:11px; font-weight:700; letter-spacing:2px; margin-bottom:6px; }
.muted { color:var(--muted); } .ok { color:#2f7d4f; font-weight:600; } .bad { color:var(--accent-dark); font-weight:600; }
.note { color:var(--muted); font-size:14px; }
button { font: inherit; }
button.primary { background:var(--accent); color:#fff; border:0; border-radius:8px; padding:9px 16px; cursor:pointer; font-weight:600; }
button.primary:disabled { opacity:.45; cursor:not-allowed; }
button.ghost { border:1px solid var(--accent); color:var(--accent); background:#fff; border-radius:8px; padding:6px 12px; cursor:pointer; }
button.link { background:none; border:0; color:var(--accent-dark); cursor:pointer; padding:0; text-decoration:underline; }
.right { margin-left:auto; }
.row { display:flex; align-items:center; gap:12px; margin-top:8px; } .row.wrap { flex-wrap:wrap; } .row.between { justify-content:space-between; }
.rule { display:flex; justify-content:space-between; align-items:center; padding:12px 0; border-bottom:1px solid var(--line); }
.rule.last { border-bottom:0; }
.label { font-size:11px; font-weight:700; letter-spacing:1px; color:var(--muted); }
.value { font-size:18px; font-weight:700; margin-top:2px; }
.lock { font-size:11px; font-weight:700; letter-spacing:1px; color:var(--muted); border:1px solid var(--line); border-radius:999px; padding:2px 8px; margin-left:6px; vertical-align:middle; }
.switch { width:42px; height:22px; accent-color: var(--accent); cursor:pointer; }
.money { width:110px; font:inherit; font-weight:700; border:1px solid var(--line); border-radius:6px; padding:3px 8px; }
.form { display:flex; flex-direction:column; gap:10px; margin-top:10px; }
.form label { display:flex; flex-direction:column; gap:4px; font-size:13px; font-weight:700; color:var(--muted); }
.form label.check { flex-direction:row; align-items:center; gap:6px; margin-top:18px; }
.form input, .form textarea, .form select { font:inherit; font-weight:400; color:var(--ink); border:1px solid var(--line); border-radius:6px; padding:7px 9px; }
.chip { display:inline-block; font-size:12px; font-weight:700; border-radius:999px; padding:3px 10px; }
.chip.dark { background:var(--ink); color:#fff; } .chip.accent { background:var(--accent); color:#fff; } .chip.grey { background:#EDEEF0; color:var(--muted); }
.finding { padding:10px 0; border-bottom:1px solid var(--line); } .finding:last-child { border-bottom:0; }
.finding p { margin:4px 0; }
.thumbs { display:flex; gap:10px; flex-wrap:wrap; margin:8px 0; } .thumbs img { height:90px; border-radius:8px; border:1px solid var(--line); }
.result { margin-top:12px; padding:12px; border:1px solid var(--line); border-radius:10px; background:#FAFAFB; }
.explain p { margin:4px 0; }
.approval { border:1px solid var(--line); border-radius:12px; padding:14px 16px; margin:12px 0; background:#FFFDFC; }
.approval h3 { margin:4px 0 6px; font-size:20px; }
.price { font-size:22px; font-weight:700; }
.tag { font-size:12px; font-weight:700; border:1px solid var(--line); border-radius:999px; padding:2px 10px; color:var(--muted); }
.tag.safety { border-color:var(--accent); color:var(--accent-dark); }
.reason { color:var(--accent-dark); font-weight:600; margin:6px 0; }
.small { font-size:13px; }
button.outline { background:#fff; color:var(--ink); border:1px solid var(--ink); border-radius:8px; padding:9px 16px; cursor:pointer; font-weight:600; }
button.outline:disabled { opacity:.45; cursor:not-allowed; }
textarea { width:100%; font:inherit; border:1px solid var(--line); border-radius:6px; padding:7px 9px; margin:6px 0; }
.warn { border:1px solid var(--accent); background:#FFF5F1; border-radius:10px; padding:10px 14px; margin:10px 0; }
.flash { border:1px solid var(--line); background:#fff; border-radius:10px; padding:10px 14px; margin-bottom:14px; }
.flash.warn { border-color:var(--accent); background:#FFF5F1; }
.attention { border:1px solid var(--line); border-radius:10px; padding:12px 14px; margin:10px 0; }
.notice { padding:5px 0; border-bottom:1px solid var(--line); font-size:14px; } .notice:last-child { border-bottom:0; }
.history { margin:6px 0 0; padding-left:18px; font-size:14px; }
table.audit { width:100%; border-collapse:collapse; margin-top:10px; font-size:13px; }
table.audit th, table.audit td { text-align:left; padding:5px 8px; border-bottom:1px solid var(--line); }
table.audit tr.tampered td { background:#FFF0EB; }
.mono { font-family: Consolas, monospace; color:var(--muted); }
.sent { border:1px solid var(--line); background:#F6F7F8; border-radius:10px; padding:8px 12px; margin:8px 0; }
.flash { position: sticky; top: 8px; z-index: 10; box-shadow: 0 4px 14px rgba(0,0,0,.12); }
```

### `frontend/src/components/FindingsList.jsx`

```jsx
import React, { useState } from "react";
import { api, evidenceUrl } from "../api.js";
import StatusChip from "./StatusChip.jsx";

// Findings for the visit. Technicians can add photos to a blocked finding and resubmit it.
export default function FindingsList({ findings, role, onChanged, title = "FINDINGS", showHistory = false }) {
  if (!findings.length) return <section className="card"><div className="eyebrow">{title}</div><p className="muted">Nothing here yet.</p></section>;
  return (
    <section className="card">
      <div className="eyebrow">{title}</div>
      {findings.map((f) => <FindingRow key={f.id} f={f} role={role} onChanged={onChanged} showHistory={showHistory} />)}
    </section>
  );
}

const ACTORS = { customer: "Customer", system: "System", advisor: "Advisor" };

function FindingRow({ f, role, onChanged, showHistory }) {
  const [history, setHistory] = useState(null);
  const [evidence, setEvidence] = useState(null);
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const toggleEvidence = async () => setEvidence(evidence ? null : await api.listEvidence(f.id));
  const toggleHistory = async () => setHistory(history ? null : await api.decisions(f.id));

  const resubmit = async () => {
    setBusy(true); setError("");
    try {
      for (const file of files) await api.uploadEvidence(f.id, file, file.type.startsWith("video") ? "finding_video" : "finding_photo");
      await api.submitFinding(f.id);
      setFiles([]); onChanged && onChanged();
    } catch (e) { setError(e.message); }
    setBusy(false);
  };

  return (
    <div className="finding">
      <div className="row between">
        <div><b>{f.repair_id}</b> · {f.title} · ₹{f.estimated_cost_inr}</div>
        <StatusChip status={f.status} />
      </div>
      <p className="muted">{f.category === "safety" ? "Safety-related" : "Routine"} · {f.photo_count} photo(s) · {f.policy_reason}</p>
      <button className="link" onClick={toggleEvidence}>{evidence ? "Hide evidence" : "Show evidence"}</button>
      {showHistory && <>{" · "}<button className="link" onClick={toggleHistory}>{history ? "Hide decision history" : "Decision history"}</button></>}
      {history && (
        <ul className="history">
          {history.length === 0 && <li className="muted">No decisions recorded.</li>}
          {history.map((h) => (
            <li key={h.id}><b>{ACTORS[h.actor] || h.actor}</b>: {h.decision}{h.amount_inr ? ` ₹${h.amount_inr}` : ""}{h.note ? ` (${h.note})` : ""} <span className="muted">{new Date(h.created_at).toLocaleTimeString()}</span></li>
          ))}
        </ul>
      )}
      {evidence && (
        <div className="thumbs">
          {evidence.length === 0 && <span className="muted">No evidence uploaded.</span>}
          {evidence.map((e) => e.kind.includes("video")
            ? <video key={e.id} src={evidenceUrl(e.url)} controls width="160" />
            : <a key={e.id} href={evidenceUrl(e.url)} target="_blank" rel="noreferrer"><img src={evidenceUrl(e.url)} alt={e.filename} /></a>)}
        </div>
      )}
      {role === "technician" && f.status === "BLOCKED_NEEDS_PHOTOS" && (
        <div className="row wrap">
          <input type="file" multiple accept="image/jpeg,image/png,image/webp,video/mp4" onChange={(e) => setFiles([...e.target.files])} />
          <button className="primary" disabled={busy || files.length === 0} onClick={resubmit}>{busy ? "Sending..." : "Upload and submit again"}</button>
          {error && <span className="bad">{error}</span>}
        </div>
      )}
    </div>
  );
}
```

### `frontend/src/components/NotificationFeed.jsx`

```jsx
import React, { useCallback } from "react";
import { api } from "../api.js";
import { usePolling } from "../hooks.js";

const clock = (iso) => new Date(iso).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit", second: "2-digit" });

// Live notifications for one audience (customer | technician | advisor).
export default function NotificationFeed({ visitId, audience }) {
  const { data } = usePolling(useCallback(() => api.notifications(visitId, audience), [visitId, audience]));
  const items = (data || []).slice().reverse().slice(0, 8);
  return (
    <section className="card">
      <div className="eyebrow">NOTIFICATIONS ({audience.toUpperCase()})</div>
      {items.length === 0 && <p className="muted">Nothing yet.</p>}
      {items.map((n) => (
        <div className="notice" key={n.id}>
          <span className="muted">{clock(n.created_at)}</span> {n.message}
        </div>
      ))}
    </section>
  );
}
```

### `frontend/src/components/ApprovalCard.jsx`

```jsx
import React, { useEffect, useState } from "react";
import { api, evidenceUrl } from "../api.js";

// The customer's decision screen for ONE finding: reason, evidence, cost, and Approve / Decline / Ask.
export default function ApprovalCard({ f, onDecided }) {
  const [evidence, setEvidence] = useState([]);
  const [history, setHistory] = useState([]);
  const [asking, setAsking] = useState(false);
  const [question, setQuestion] = useState("");
  const [confirmDecline, setConfirmDecline] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const safety = f.category === "safety";
  const ex = f.explanation;

  useEffect(() => { api.listEvidence(f.id).then(setEvidence).catch(() => {}); }, [f.id]);
  // Reload the conversation whenever the status changes (question sent, advisor replied, reopened).
  useEffect(() => { api.decisions(f.id).then(setHistory).catch(() => {}); }, [f.id, f.status]);

  const lastQuestion = [...history].reverse().find((h) => h.actor === "customer" && h.decision === "ASK");
  const lastAdvisor = [...history].reverse().find((h) => h.actor === "advisor");

  const decide = async (decision, note) => {
    setBusy(true); setError("");
    try {
      const r = await api.decide(f.id, decision, note);
      // close the forms: the decision has been recorded
      setAsking(false); setQuestion(""); setConfirmDecline(false);
      api.decisions(f.id).then(setHistory).catch(() => {});
      onDecided(f, decision, r);
    } catch (e) { setError(e.message); }
    setBusy(false);
  };

  return (
    <div className="approval">
      <div className="row between">
        <div className="eyebrow">APPROVAL NEEDED</div>
        <span className="muted">{f.repair_id}</span>
      </div>
      <h3>{f.title}</h3>
      <div className="row">
        <span className={`tag ${safety ? "safety" : ""}`}>{safety ? "Safety-related" : "Routine"}</span>
        <span className="price">₹{f.estimated_cost_inr}</span>
        <span className="muted">estimate</span>
      </div>

      {ex && (
        <div className="explain">
          <p>{ex.summary}</p>
          <p>{ex.why_recommended}</p>
          <p className="muted small">{ex.limits} ({ex.source === "llm" ? "AI-assisted wording" : "template wording"})</p>
        </div>
      )}
      <p className="reason">{f.policy_reason}</p>

      {evidence.length > 0 && (
        <div className="thumbs">
          {evidence.map((e) => e.kind.includes("video")
            ? <video key={e.id} src={evidenceUrl(e.url)} controls width="180" />
            : <a key={e.id} href={evidenceUrl(e.url)} target="_blank" rel="noreferrer"><img src={evidenceUrl(e.url)} alt={e.filename} /></a>)}
        </div>
      )}

      {f.status === "CLARIFICATION_REQUESTED" && (
        <div className="sent" role="status">
          <b>Question sent to the service advisor.</b>
          {lastQuestion?.note && <div>You asked: “{lastQuestion.note}”</div>}
          <div className="muted">You can wait for the answer, or decide now.</div>
        </div>
      )}
      {f.status === "PENDING_APPROVAL" && lastAdvisor?.note && (
        <div className="sent" role="status">
          <b>Advisor:</b> {lastAdvisor.note}
        </div>
      )}

      {!asking && !confirmDecline && (
        <div className="row wrap">
          <button className="primary" disabled={busy} onClick={() => decide("APPROVE")}>Approve</button>
          <button className="outline" disabled={busy} onClick={() => (safety ? setConfirmDecline(true) : decide("DECLINE"))}>Decline</button>
          <button className="outline" disabled={busy} onClick={() => setAsking(true)}>{f.status === "CLARIFICATION_REQUESTED" ? "Ask another question" : "Ask"}</button>
        </div>
      )}

      {confirmDecline && (
        <div className="warn">
          <p>Declining a safety-related repair: a service advisor will contact you. REPAIRX cannot tell you whether the vehicle is safe to drive.</p>
          <div className="row">
            <button className="primary" disabled={busy} onClick={() => decide("DECLINE")}>Confirm decline</button>
            <button className="outline" onClick={() => setConfirmDecline(false)}>Go back</button>
          </div>
        </div>
      )}

      {asking && (
        <div>
          <textarea rows="2" placeholder="Type your question" value={question} onChange={(e) => setQuestion(e.target.value)} />
          <div className="row">
            <button className="primary" disabled={busy || !question.trim()} onClick={() => decide("ASK", question.trim())}>{busy ? "Sending..." : "Send question"}</button>
            <button className="outline" onClick={() => setAsking(false)}>Cancel</button>
          </div>
        </div>
      )}
      {error && <p className="bad">Problem: {error}</p>}
    </div>
  );
}
```

### `frontend/src/components/CustomerView.jsx`

```jsx
import React, { useState } from "react";
import ProfileCard from "./ProfileCard.jsx";
import ApprovalCard from "./ApprovalCard.jsx";
import FindingsList from "./FindingsList.jsx";
import NotificationFeed from "./NotificationFeed.jsx";

const WAITING = ["PENDING_APPROVAL", "CLARIFICATION_REQUESTED"];

export default function CustomerView({ visit, onChanged }) {
  const [flash, setFlash] = useState(null);
  const waiting = visit.findings.filter((f) => WAITING.includes(f.status));
  const rest = visit.findings.filter((f) => !WAITING.includes(f.status) && f.status !== "DRAFT");

  const decided = (f, decision, result) => {
    setFlash({ id: f.id, text: `${f.repair_id}: ${result.customer_message}`, warn: result.escalated_to_advisor });
    onChanged();
  };

  return (
    <>
      <ProfileCard visitId={visit.id} profile={visit.profile} editable onSaved={onChanged} />
      {flash && (
        <div className={`flash ${flash.warn ? "warn" : ""}`} role="status">
          {flash.text} <button className="link" onClick={() => setFlash(null)}>Dismiss</button>
        </div>
      )}
      <section className="card">
        <div className="eyebrow">WAITING FOR YOUR DECISION ({waiting.length})</div>
        {waiting.length === 0 && <p className="muted">Nothing needs your approval right now.</p>}
        {waiting.map((f) => <ApprovalCard key={f.id} f={f} onDecided={decided} />)}
      </section>
      <FindingsList findings={rest} role="customer" onChanged={onChanged} title="DECIDED AND AUTO-APPROVED" showHistory />
      <NotificationFeed visitId={visit.id} audience="customer" />
    </>
  );
}
```

### `frontend/src/components/AdvisorView.jsx`

```jsx
import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import ProfileCard from "./ProfileCard.jsx";
import FindingsList from "./FindingsList.jsx";
import NotificationFeed from "./NotificationFeed.jsx";
import StatusChip from "./StatusChip.jsx";

const needsAdvisor = (f) => f.status === "CLARIFICATION_REQUESTED" || (f.status === "DECLINED" && f.category === "safety");

export default function AdvisorView({ visit, onChanged }) {
  const attention = visit.findings.filter(needsAdvisor);
  const rest = visit.findings.filter((f) => !needsAdvisor(f) && f.status !== "DRAFT");
  return (
    <>
      <section className="card">
        <div className="eyebrow">NEEDS YOUR ATTENTION ({attention.length})</div>
        {attention.length === 0 && <p className="muted">No open questions or declined safety repairs.</p>}
        {attention.map((f) => <AttentionItem key={f.id} f={f} onChanged={onChanged} />)}
      </section>
      <NotificationFeed visitId={visit.id} audience="advisor" />
      <FindingsList findings={rest} role="advisor" onChanged={onChanged} title="OTHER FINDINGS" showHistory />
      <ProfileCard visitId={visit.id} profile={visit.profile} editable={false} />
    </>
  );
}

function AttentionItem({ f, onChanged }) {
  const [history, setHistory] = useState([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const declined = f.status === "DECLINED";

  useEffect(() => { api.decisions(f.id).then(setHistory).catch(() => {}); }, [f.id, f.status]);
  const question = [...history].reverse().find((h) => h.actor === "customer" && h.decision === "ASK");

  const send = async (reopen) => {
    setBusy(true); setError("");
    try { await api.advisorReply(f.id, message.trim(), reopen); setMessage(""); onChanged(); }
    catch (e) { setError(e.message); }
    setBusy(false);
  };

  return (
    <div className={`attention ${declined ? "warn" : ""}`}>
      <div className="row between"><b>{f.repair_id} · {f.title} · ₹{f.estimated_cost_inr}</b><StatusChip status={f.status} /></div>
      {declined
        ? <p><b>Customer declined a safety-related repair.</b> Contact them. REPAIRX does not say whether the vehicle is safe to drive.</p>
        : <p><b>Customer question:</b> {question?.note || "(no text)"}</p>}
      <textarea rows="2" placeholder={declined ? "Note about your follow-up" : "Your reply to the customer"} value={message} onChange={(e) => setMessage(e.target.value)} />
      <div className="row wrap">
        <button className="primary" disabled={busy || !message.trim()} onClick={() => send(false)}>{declined ? "Log follow-up" : "Send reply"}</button>
        {declined && <button className="outline" disabled={busy || !message.trim()} onClick={() => send(true)}>Log follow-up and reopen for customer</button>}
        {error && <span className="bad">{error}</span>}
      </div>
    </div>
  );
}
```

### `frontend/src/components/AuditPanel.jsx`

```jsx
import React, { useCallback, useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../hooks.js";

const detail = (p) => Object.entries(p).filter(([k]) => k !== "tampered").slice(0, 3).map(([k, v]) => `${k}: ${v}`).join(" · ");

// Shows the tamper-evident record. Verify checks every hash; the demo button silently edits entry 3.
export default function AuditPanel({ visitId, demoMode }) {
  const [open, setOpen] = useState(false);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const { data: entries, refresh } = usePolling(useCallback(() => (open ? api.audit(visitId) : Promise.resolve([])), [visitId, open]));

  const verify = async () => { setBusy(true); setResult(await api.verifyAudit(visitId)); setBusy(false); refresh(); };
  const tamper = async () => { setBusy(true); await api.tamper(visitId, 3); setResult(await api.verifyAudit(visitId)); setBusy(false); refresh(); };

  return (
    <section className="card">
      <div className="row between">
        <div className="eyebrow">TAMPER-EVIDENT RECORD</div>
        <button className="link" onClick={() => setOpen(!open)}>{open ? "Hide entries" : "Show entries"}</button>
      </div>
      <p className="muted">Each entry includes the hash of the one before it, so changing an old entry breaks the chain from that point. This shows records were not altered afterwards; it does not prove the repair itself.</p>
      <div className="row wrap">
        <button className="primary" disabled={busy} onClick={verify}>Verify record</button>
        {demoMode && <button className="outline" disabled={busy} onClick={tamper}>Demo: tamper with entry 3</button>}
        {result && (result.ok
          ? <span className="ok" role="status">Record intact ({result.checked} entries checked)</span>
          : <span className="bad" role="status">Record altered at entry {result.first_bad_seq}</span>)}
      </div>
      {open && (
        <table className="audit">
          <thead><tr><th>#</th><th>Event</th><th>Details</th><th>Hash</th></tr></thead>
          <tbody>
            {(entries || []).map((e) => (
              <tr key={e.seq} className={e.payload.tampered ? "tampered" : ""}>
                <td>{e.seq}</td><td>{e.event_type}</td><td>{detail(e.payload)}</td><td className="mono">{e.entry_hash.slice(0, 10)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  );
}
```

### `frontend/tests/approval.live.test.jsx`

```jsx
// @vitest-environment jsdom
import React from "react";
import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, waitFor, cleanup, fireEvent } from "@testing-library/react";
import { api } from "../src/api.js";
import App from "../src/App.jsx";

const BASE = "http://localhost:8000";
const BRAKES = { component_code: "BRAKE_PAD_FRONT", title: "Replace front brake pads", technician_note: "Front brake pads worn below service limit.",
  category: "safety", is_replacement: true, estimated_cost_inr: 1800, photo_count: 2 };
const create = async (body = BRAKES) => (await fetch(`${BASE}/visits/V-1001/findings`, { method: "POST",
  headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json();
const open = (role) => { window.history.replaceState({}, "", `/?role=${role}`); return render(<App />); };
const status = async (id) => (await api.visit("V-1001")).findings.find((f) => f.id === id).status;

beforeEach(async () => { cleanup(); await api.reset(); });

describe("customer approval card", () => {
  it("shows reason, cost and Approve / Decline / Ask, and Approve records the decision", async () => {
    const f = await create();
    open("customer");
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 5000 });
    expect(screen.getByText("Replace front brake pads")).toBeTruthy();
    expect(screen.getByText("₹1800")).toBeTruthy();
    expect(screen.getByText(/Safety-related work always needs/)).toBeTruthy();
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await screen.findByText(/Approved\. The decision has been recorded/, {}, { timeout: 5000 });
    expect(await status(f.id)).toBe("APPROVED");
    expect((await api.visit("V-1001")).running_total_inr).toBe(1800);
  });

  it("declining a safety repair needs a confirmation, warns, and escalates to the advisor", async () => {
    const f = await create();
    open("customer");
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 5000 });
    fireEvent.click(screen.getByRole("button", { name: "Decline" }));
    expect(await status(f.id)).toBe("PENDING_APPROVAL");          // nothing sent yet: confirmation first
    await screen.findByText(/cannot tell you whether the vehicle is safe to drive/);
    fireEvent.click(screen.getByRole("button", { name: "Confirm decline" }));
    await waitFor(async () => expect(await status(f.id)).toBe("DECLINED"), { timeout: 5000 });
    await screen.findByText(/advisor will contact you/, {}, { timeout: 5000 });
    const adv = await api.notifications("V-1001", "advisor");
    expect(adv.some((n) => /declined safety-related repair/.test(n.message))).toBe(true);
  });

  it("customer can go back from the decline confirmation without declining", async () => {
    const f = await create();
    open("customer");
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 5000 });
    fireEvent.click(screen.getByRole("button", { name: "Decline" }));
    fireEvent.click(await screen.findByRole("button", { name: "Go back" }));
    expect(screen.getByRole("button", { name: "Approve" })).toBeTruthy();
    expect(await status(f.id)).toBe("PENDING_APPROVAL");
  });
});

describe("ask a question, advisor replies, customer decides", () => {
  it("full loop across the two roles", async () => {
    const f = await create();
    const customer = open("customer");
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 5000 });
    fireEvent.click(screen.getByRole("button", { name: "Ask" }));
    fireEvent.change(screen.getByPlaceholderText("Type your question"), { target: { value: "Is it urgent?" } });
    fireEvent.click(screen.getByRole("button", { name: "Send question" }));
    await waitFor(async () => expect(await status(f.id)).toBe("CLARIFICATION_REQUESTED"), { timeout: 5000 });
    // the question box closes and the card confirms what was sent (regression: it used to stay open)
    await waitFor(() => expect(screen.queryByPlaceholderText("Type your question")).toBeNull(), { timeout: 5000 });
    await screen.findByText(/Question sent to the service advisor/, {}, { timeout: 5000 });
    await screen.findByText(/You asked: .Is it urgent\?./, {}, { timeout: 5000 });
    // and the customer's own notification list confirms it too
    await screen.findByText(/Your question about Replace front brake pads was sent to the service advisor/, {}, { timeout: 5000 });
    customer.unmount();

    open("advisor");
    await screen.findByText(/Is it urgent\?/, {}, { timeout: 5000 });
    fireEvent.change(screen.getByPlaceholderText("Your reply to the customer"), { target: { value: "Yes, within the week." } });
    fireEvent.click(screen.getByRole("button", { name: "Send reply" }));
    await waitFor(async () => expect(await status(f.id)).toBe("PENDING_APPROVAL"), { timeout: 5000 });
    cleanup();

    open("customer");
    await screen.findAllByText(/Yes, within the week\./, {}, { timeout: 5000 });   // in the notification feed and on the card
    await screen.findByText(/Advisor:/, {}, { timeout: 5000 });
    fireEvent.click(await screen.findByRole("button", { name: "Approve" }));
    await waitFor(async () => expect(await status(f.id)).toBe("APPROVED"), { timeout: 5000 });
  });

  it("advisor can log a follow-up and reopen a declined safety repair", async () => {
    const f = await create();
    await api.decide(f.id, "DECLINE");
    open("advisor");
    await screen.findByText(/Customer declined a safety-related repair/, {}, { timeout: 5000 });
    fireEvent.change(screen.getByPlaceholderText("Note about your follow-up"), { target: { value: "Called, will rethink." } });
    fireEvent.click(screen.getByRole("button", { name: "Log follow-up and reopen for customer" }));
    await waitFor(async () => expect(await status(f.id)).toBe("PENDING_APPROVAL"), { timeout: 5000 });
  });
});

describe("tamper-evident record panel", () => {
  it("verify says intact, the demo tamper button breaks it at entry 3", async () => {
    await create();
    open("customer");
    await screen.findByText("TAMPER-EVIDENT RECORD", {}, { timeout: 5000 });
    fireEvent.click(screen.getByRole("button", { name: "Verify record" }));
    await screen.findByText(/Record intact/, {}, { timeout: 5000 });
    fireEvent.click(screen.getByRole("button", { name: "Demo: tamper with entry 3" }));
    await screen.findByText(/Record altered at entry 3/, {}, { timeout: 5000 });
  });
});
```

### `README.md`

````markdown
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
````

### `docs/API_CONTRACT.md`

````markdown
# API contract (v0.3)

Base URL `http://localhost:8000`. JSON everywhere except uploads (multipart). Money = whole rupees (int). Timestamps = ISO-8601 UTC strings.
✅ = implemented and tested. 🔜 = planned (owner, target day). Change this file when you change an endpoint.

## Enums
- `category`: `routine` | `safety`
- Finding `status`: `DRAFT`, `AUTO_APPROVED`, `PENDING_APPROVAL`, `APPROVED`, `DECLINED`, `CLARIFICATION_REQUESTED`, `BLOCKED_NEEDS_PHOTOS`
  🔜 `COMPLETION_SUBMITTED`, `ADDITIONAL_APPROVAL_PENDING`, `DOCUMENTED`
- `policy_outcome`: `NOT_EVALUATED` | `AUTO_APPROVE` | `ASK_CUSTOMER` | `BLOCK_NEEDS_PHOTOS`
- Evidence `stage`/`kind`: stage `finding` -> `finding_photo`, `finding_video`; stage `completion` -> `after_photo`, `removed_part_photo`, `video`
- Verification status: `Documentation Complete` | `Review Required` | `Additional Approval Required` | `Incomplete Submission`
- Audit `event_type`: `VISIT_CREATED`, `PROFILE_SET`, `PROFILE_UPDATED`, `FINDING_LOGGED`, `EVIDENCE_ADDED`, `POLICY_EVALUATED`,
  `CUSTOMER_DECISION`, `ADVISOR_ESCALATION`, `ADVISOR_REPLY`, `ADVISOR_FOLLOW_UP`; 🔜 `COMPLETION_SUBMITTED`, `VERIFICATION_RESULT`, `EXTRA_APPROVAL_REQUESTED`

## ✅ Implemented
| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | `{status, demo_mode, llm_configured}` |
| POST | `/demo/reset` | Drop and reseed demo state, delete uploaded files. `{visit_id, status}` |
| GET | `/visits/{id}` | Visit, `profile`, `running_total_inr`, `findings[]` |
| PUT | `/visits/{id}/profile` | Body (all optional): `spend_limit_inr`, `routine_auto_approve`, `replacement_requires_photos`. Audited. |
| POST | `/visits/{id}/findings` | Create a finding. `submit:false` -> `DRAFT` (use the upload flow below). `submit:true` (default) evaluates the policy at once (uses the `photo_count` stand-in; kept for tests/scripts). |
| POST | `/findings/{id}/evidence` | Multipart upload (see below). Only while `DRAFT` / `BLOCKED_NEEDS_PHOTOS` (stage `finding`). |
| GET | `/findings/{id}/evidence` | List evidence rows with `url` |
| GET | `/evidence/{id}/file` | The stored file, byte for byte |
| POST | `/findings/{id}/submit` | Run the consent policy using the evidence actually uploaded. 409 unless `DRAFT`/`BLOCKED_NEEDS_PHOTOS`. |
| POST | `/findings/{id}/decision` | Customer `APPROVE` / `DECLINE` / `ASK` (`note` = the question, max 500 chars). 409 if not awaiting a decision |
| GET | `/findings/{id}/decisions` | Decision history: `{actor (customer/system/advisor), decision, amount_inr, note, created_at}` |
| POST | `/findings/{id}/advisor-reply` | Advisor answers a customer question (`CLARIFICATION_REQUESTED` -> `PENDING_APPROVAL`) or follows up on a declined safety repair (`reopen:true` -> `PENDING_APPROVAL`). Body `{message, reopen}`. 409 if there is nothing to reply to. Notifies the customer, audited. |
| GET | `/visits/{id}/notifications?audience=` | `customer` / `technician` / `advisor` |
| GET | `/visits/{id}/audit` | Ordered chain entries |
| GET | `/visits/{id}/audit/verify` | `{ok, checked, first_bad_seq, reason}` |
| POST | `/demo/tamper/{id}?seq=3` | DEMO ONLY: silently edits one audit entry (for the live tamper test) |

### Technician flow (Day 2)
1. `POST /visits/V-1001/findings` with `"submit": false` -> finding with `status:"DRAFT"` and an `explanation` (AI or template).
2. `POST /findings/{id}/evidence` multipart form: `file`, `stage` (default `finding`), `kind` (default `finding_photo`).
3. `POST /findings/{id}/submit` -> policy outcome: `AUTO_APPROVED`, `PENDING_APPROVAL` or `BLOCKED_NEEDS_PHOTOS` (add a photo, submit again).

### POST /findings/{id}/evidence
Response 201
```json
{"id":1,"finding_id":1,"stage":"finding","kind":"finding_photo","filename":"brake.png",
 "sha256":"<64 hex chars of the exact file bytes>","uploaded_at":"...","url":"/evidence/1/file",
 "exact_duplicate_of":[{"evidence_id":1,"repair_id":"RX-0001","same_finding":true}]}
```
`exact_duplicate_of` lists earlier uploads with identical bytes (this or another finding). It is a flag, not a rejection.
Errors: 404 unknown finding · 409 evidence not allowed in the finding's current status · 413 file over 10 MB · 415 not a JPEG/PNG/WebP/MP4 (checked by file bytes, not extension; iPhone HEIC is rejected with a hint) · 422 empty file, bad stage/kind, or kind does not match the file (photo kind with a video, etc.).

### POST /findings/{id}/decision
Request `{"decision":"DECLINE","note":"optional"}` ->
`{"finding":{...},"escalated_to_advisor":true,"customer_message":"..."}`

### POST /findings/{id}/advisor-reply
Request `{"message":"Within the week.","reopen":false}` -> the finding (status `PENDING_APPROVAL` after a question; unchanged `DECLINED` after a follow-up unless `reopen` is true).

### GET /visits/{id}/audit/verify
`{"ok":false,"checked":2,"first_bad_seq":3,"reason":"entry content does not match its hash (entry was altered)"}`

## 🔜 Planned
| Method | Path | Owner / day | Notes |
|---|---|---|---|
| POST | `/findings/{id}/completion` | A / Day 4 | `{component_code, actual_cost_inr, part_manufacturer, part_number, technician_confirmed}` plus completion evidence (`after_photo`). Runs `verify_completion`; stores a verification record; if `Additional Approval Required` creates an extra-approval request for the difference. Perceptual image hashes (C) feed `prior_image_hashes`. |
| POST | `/findings/{id}/extra-decision` | A / Day 4 | Customer approves/declines the extra amount. |
| GET | `/findings/{id}/report` | A / Day 5 | Original finding + evidence, decisions, completion, verification checks/reasons, audit entries. Feeds the before/after report screen. |
| POST | `/demo/simulate` | C / Day 5 | `{event:"PART_DELAYED"\|"CUSTOMER_SLOW"}` -> updates ETA notification. |
````

### `docs/DEMO_AND_TESTS.md`

````markdown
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
| # | Test | Status after Day 3 | Where |
|---|---|---|---|
| 1 | Routine ₹400 auto-approved | ✅ also with real uploads | `test_policy.py`, `test_api.py`, `test_api_evidence.py` |
| 2 | Further routine ₹500 auto-approved (total ₹900) | ✅ | same |
| 3 | Further ₹200 asks the customer (would be ₹1,100) | ✅ | same |
| 4 | ₹50 safety finding still asks | ✅ | same |
| 5 | Replacement without a real photo is blocked, allowed after upload | ✅ | `test_api_evidence.py` |
| 6 | Declining safety alerts an advisor (confirmation step, warning text, advisor screen, follow-up and reopen) | ✅ API and screens | `test_policy.py`, `test_api.py`, `test_api_advisor.py`, `approval.live.test.jsx` |
| 7 | Missing after photo -> Incomplete Submission | ✅ rules, 🔜 endpoint (Day 4) | `test_verification.py` |
| 8 | ₹2,100 vs ₹1,800 -> Additional Approval Required (₹300) | ✅ rules, 🔜 endpoint | same |
| 9 | Duplicate/resized image -> Review Required | ✅ rules + exact-duplicate flag on upload, 🔜 perceptual hashing (Day 4) | `test_verification.py`, `test_api_evidence.py` |
| 10 | Editing an audit row fails verification at that entry | ✅ | `test_audit.py`, `test_api.py` |
| 11 | Reset restores exact seed state (and deletes uploads) | ✅ | `test_api.py`, `test_api_evidence.py` |
| 12 | LLM down/unsafe -> fallback explanation | ✅ client tested with mocked providers, guardrails with 10 golden notes; 🔜 live provider check by Person C (`scripts/try_llm.py`) | `test_llm.py`, `test_golden_notes.py`, `test_explainer.py` |

**Gate for Day 6:** all 12 pass at API level, twice in a row, on the machine you will present from.
````
