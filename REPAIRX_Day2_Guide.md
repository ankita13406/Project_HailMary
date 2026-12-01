# REPAIRX Day 2: real evidence uploads, AI explanation, first screens

**Goal for today (Sun 29 Nov):** a technician can log a finding with real photos, the consent policy uses those real files, the customer can edit the Consent Profile, and the AI explanation is wired in with safety checks.
**Gate:** `pytest -q` shows **120 passed**, `python scripts\verify_day2.py` shows `ALL CHECKS PASSED`, and the manual checks in Step 5 work on all three machines.

## What changes
- **Evidence:** `POST /findings/{id}/evidence` accepts real JPEG, PNG, WebP or MP4 files (checked by their bytes, max 10 MB), stores the exact SHA-256, flags exact duplicates, writes an audit entry, and freezes evidence once the finding is submitted.
- **Technician flow:** create a draft, upload photos, submit. A replacement with no photo is blocked until a real photo exists.
- **AI explanation:** `backend/app/llm.py` calls Anthropic or Gemini over plain HTTP. Whatever the model returns is validated, and any problem falls back to the safe template.
- **Screens:** Consent Profile (safety row locked to "always ask"), technician finding form with file upload, findings list with evidence thumbnails.
- **Tests:** 120 backend tests (was 51), plus 7 frontend tests that run the real screens against the real API.
- No database change: your existing SQLite or Postgres data keeps working.

## Dependencies added
Backend: `python-dotenv` (reads `backend/.env`). `httpx` and `python-multipart` were already in `requirements.txt`.
Frontend (dev only): `vitest`, `jsdom`, `@testing-library/react`, `@testing-library/dom`.

## Step by step

### Step 1: save your Day 1 work first (each person)
```powershell
cd "D:\Tek Qubit\repairx"
git status
git add . ; git commit -m "Save before Day 2"
```
Then pull teammates' work if you have any: `git pull`.

### Step 2: apply this guide's code
1. Save this file as `REPAIRX_Day2_Guide.md` in the repo root, next to `extract_guide.py`.
2. Run:
```powershell
python extract_guide.py REPAIRX_Day2_Guide.md --force
```
`--force` overwrites the files listed in section 5 (and only those). Your own edits to those files would be replaced, which is why Step 1 comes first.
3. Review what changed:
```powershell
git status
git diff --stat
```
**Verify:** about 28 files changed or added (new files include `evidence.py`, `llm.py`, the four test files, two scripts and four screen components).

### Step 3: install the new dependencies
```powershell
cd "D:\Tek Qubit\repairx\backend"
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -q
```
**Verify:** `120 passed`.
```powershell
cd ..\frontend
npm install
npm run build
```
**Verify:** the build finishes with `built in ...`.

### Step 4: run the automatic check
From the repo root, with the backend venv active:
```powershell
python scripts\verify_day2.py
```
**Verify:** every line is `PASS` and it ends with `ALL CHECKS PASSED. Day 2 backend gate: green.` The last line (frontend build) also shows `PASS` after Step 3.

### Step 5: manual check of the screens (about 10 minutes)
Start the API and frontend as before (two windows: `uvicorn app.main:app --reload --port 8000` in `backend`, `npm run dev` in `frontend`). Open `http://localhost:5173/?role=customer` and `?role=technician` side by side, and press **Reset demo**.

| Do this | Expect |
|---|---|
| Technician: Quick fill **Cabin air filter**, no file, **Send to policy engine** | Chip "Photos needed", red message to add a photo |
| In the findings list, choose a photo and **Upload and submit again** | Chip becomes "Auto-approved". Customer window header shows approved extras ₹400 |
| Technician: Quick fill **Front brake pads**, choose a photo, send | Chip "Needs approval" with the policy reason |
| Technician: try a text file renamed to `.jpg` | Message: unsupported file type |
| Technician: **Show evidence** on a finding | Your photo thumbnail appears and opens full size |
| Customer: change the limit to 300 and **Save profile**, then technician logs another cabin air filter with a photo | "Needs approval" (₹400 is over the limit) |
| Customer: look at the Safety-related row | "Always ask me" with a "fixed" tag, no switch |
| Advisor window | Profile is read-only |

### Step 6: frontend tests (API running on a throwaway database)
These call Reset, so use the demo database only.
```powershell
cd "D:\Tek Qubit\repairx\frontend"
$env:VITE_API_URL="http://localhost:8000"
npm test
```
**Verify:** `Tests  7 passed (7)`.

### Step 7: the real AI explanation (Person C)
1. Create `backend\.env` (never commit it, `.gitignore` already blocks it):
```
LLM_PROVIDER=anthropic
LLM_API_KEY=paste-your-key-here
LLM_MODEL=model-name-from-the-provider-docs
```
Use `gemini` for Google. Copy the model name from the provider's current documentation or console. I cannot check which names are current today, so do not guess one.
2. Run:
```powershell
cd "D:\Tek Qubit\repairx\backend"
python ..\scripts\try_llm.py
```
**Verify:** for each of the 3 sample notes you see the raw model output, `guardrail check : PASS`, and `final source : llm`. The last line says `3/3 explanations came from the live model`.

| What you see | Meaning |
|---|---|
| `provider call failed: HTTPStatusError ... 401` | wrong API key |
| `... 404` or "model not found" | wrong model name for that provider |
| `... 429` | rate limit or quota: wait, or check the plan |
| `guardrail check : REJECTED -> [...]` | the model broke a rule. The app falls back to the template, which is correct behaviour. Tell me the reasons and we can tighten the prompt. |
| `LLM is NOT configured` | one of the three settings is missing or misspelled |

3. Restart the API. `http://localhost:8000/health` should show `"llm_configured": true`, and the screen status line shows "AI explanation: live model".

### Step 8: commit and push
```powershell
git checkout -b day2-evidence
git add .
git commit -m "Day 2: evidence upload, AI explanation client, first screens"
git push -u origin day2-evidence
```
Open a pull request on GitHub and merge to `main` only when the tests pass.

## Each person's task
- **A (backend):** read `main.py` (the draft, evidence and submit endpoints) and `evidence.py`. Try to break the upload rules: a very large file, a renamed file, two files with the same bytes. Write two more tests in `test_api_evidence.py` for anything you find.
- **B (frontend):** run Step 5 on your own machine and note anything awkward on a phone-sized window (use the browser's device toolbar). Start sketching the customer approval card for Day 3: it needs the explanation, the evidence thumbnails, the cost, the reason and Approve, Decline and Ask buttons.
- **C (AI and evidence):** do Step 7 and write down which provider and model you used. Add 5 more technician notes to `test_golden_notes.py` using real wording from your demo. Check what the model does with a note that is vague or very short.

## Day 2 gate
- [ ] `pytest -q` shows 120 passed on all three machines
- [ ] `verify_day2.py` shows ALL CHECKS PASSED on all three
- [ ] Step 5 table works in the browser
- [ ] `npm test` shows 7 passed
- [ ] Person C has run `try_llm.py` with a live key and written down the result (a clear failure reason is an acceptable result: the fallback exists for that)
- [ ] Work is merged to `main` and `main` is green

## Known limits (say them before a judge asks)
- Duplicate detection is exact (identical bytes) today. Resized or re-saved copies are caught by perceptual hashing on Day 4. A retaken photo of the same part will never be caught.
- Uploaded files live on the disk of the machine running the API. In the demo, run one API and point every window at it.
- The AI client is tested with mocked provider replies here. Only `try_llm.py` with a real key proves the live provider.
- iPhone HEIC photos are rejected with a hint to switch the camera to JPEG ("Most Compatible").

---

## 5. All the code

### `backend/requirements.txt`

```text
fastapi>=0.110
uvicorn[standard]>=0.29
sqlalchemy>=2.0
pydantic>=2.6
psycopg[binary]>=3.1
python-multipart>=0.0.9
python-dotenv>=1.0
httpx>=0.27
pytest>=8.0
# Day 2/4 (Person C): Pillow>=10.0, imagehash>=4.3
```

### `backend/app/__init__.py`

```python
# Load backend/.env (if present) before anything reads the environment.
# Real environment variables always win over .env values.
from dotenv import load_dotenv

load_dotenv()
```

### `backend/app/evidence.py`

```python
"""Evidence helpers: file-type detection, validation, hashing, safe storage paths.
Pure functions (no database), so they are easy to test.

Files are checked by their first bytes ("magic numbers"), not by the extension the browser claims.
Perceptual hashing (reused/resized photo detection) is added on Day 4; today we store the exact
SHA-256 and flag exact duplicates.
"""
import hashlib
import os
import re

MAX_BYTES = 10 * 1024 * 1024  # 10 MB per file

# stage -> allowed evidence kinds (kind names match verification.py)
STAGE_KINDS = {
    "finding": {"finding_photo", "finding_video"},
    "completion": {"after_photo", "removed_part_photo", "video"},
}
PHOTO_KINDS = {"finding_photo", "after_photo", "removed_part_photo"}
VIDEO_KINDS = {"finding_video", "video"}

# Image formats browsers cannot display from an ftyp container; we reject them with a clear message.
_UNSUPPORTED_FTYP_BRANDS = {b"heic", b"heix", b"mif1", b"msf1", b"avif"}


def upload_dir() -> str:
    return os.getenv("UPLOAD_DIR", "./uploads")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def detect_file_type(data: bytes):
    """Returns (mime, family) with family 'image' or 'video', or None if unsupported."""
    if data.startswith(b"\xff\xd8\xff"):
        return ("image/jpeg", "image")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ("image/png", "image")
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ("image/webp", "image")
    if data[4:8] == b"ftyp":
        if data[8:12] in _UNSUPPORTED_FTYP_BRANDS:
            return None  # e.g. iPhone HEIC photo: ask the user to switch the camera to JPEG
        return ("video/mp4", "video")
    return None


def validate_stage_kind(stage: str, kind: str):
    """Returns an error message, or None when the combination is valid."""
    if stage not in STAGE_KINDS:
        return f"stage must be one of {sorted(STAGE_KINDS)}"
    if kind not in STAGE_KINDS[stage]:
        return f"kind '{kind}' is not valid for stage '{stage}' (allowed: {sorted(STAGE_KINDS[stage])})"
    return None


def kind_matches_family(kind: str, family: str) -> bool:
    return (kind in PHOTO_KINDS and family == "image") or (kind in VIDEO_KINDS and family == "video")


def expected_family(kind: str) -> str:
    return "image" if kind in PHOTO_KINDS else "video"


def safe_filename(name) -> str:
    base = os.path.basename((name or "").replace("\\", "/")) or "upload"
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)[:80]
    return cleaned.strip(".") or "upload"


def storage_path(finding_id: int, evidence_id: int, filename: str) -> str:
    return os.path.join(upload_dir(), f"finding_{finding_id}", f"{evidence_id}_{safe_filename(filename)}")
```

### `backend/app/llm.py`

```python
"""LLM client for the repair explanation. Provider-agnostic, uses plain HTTP (httpx).

Configure with environment variables (or backend/.env):
  LLM_PROVIDER = anthropic | gemini
  LLM_API_KEY  = your key (never commit it)
  LLM_MODEL    = a model name from your provider's current docs
If any of these is missing, get_llm() returns None and the app uses the template fallback.

The model's output is NEVER trusted: explainer.explain() validates it and falls back on any problem.
"""
import json
import os
import re

import httpx

SYSTEM_PROMPT = """You rewrite a vehicle technician's note into plain language for the car owner.
Rules:
- Use ONLY facts in the technician's note and the repair title. Do not add components, causes or symptoms.
- Do NOT diagnose. Do NOT say whether the vehicle is safe or unsafe to drive.
- Do NOT guarantee outcomes, and do not pressure the customer.
- Be calm and factual. One or two short sentences per field.
Return ONLY a JSON object with exactly these keys:
{"summary": "...", "why_recommended": "...", "if_delayed": "..."}
For "if_delayed", say only that the customer can ask the service advisor what delaying could mean."""

TIMEOUT_SECONDS = 8.0


def build_user_prompt(note: str, title: str, category: str) -> str:
    return (f"Repair title: {title}\nCategory marked by technician: {category}\n"
            f"Technician's note: {note}")


def extract_json(text: str) -> dict:
    """Parses a JSON object from model text, tolerating ```json fences and surrounding words."""
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if fenced:
        text = fenced.group(1)
    else:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end == -1:
            raise ValueError("no JSON object in model output")
        text = text[start:end + 1]
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("model output is not a JSON object")
    return data


class HttpLLM:
    def __init__(self, provider: str, api_key: str, model: str, client: httpx.Client | None = None):
        if provider not in ("anthropic", "gemini"):
            raise ValueError("provider must be 'anthropic' or 'gemini'")
        self.provider, self.api_key, self.model = provider, api_key, model
        self.client = client or httpx.Client(timeout=TIMEOUT_SECONDS)
        self._cache: dict = {}

    def __call__(self, note: str, title: str, category: str) -> dict:
        key = (note, title, category)
        if key in self._cache:
            return self._cache[key]
        user = build_user_prompt(note, title, category)
        text = self._anthropic(user) if self.provider == "anthropic" else self._gemini(user)
        data = extract_json(text)
        self._cache[key] = data
        return data

    def _anthropic(self, user: str) -> str:
        r = self.client.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"},
            json={"model": self.model, "max_tokens": 400, "temperature": 0,
                  "system": SYSTEM_PROMPT, "messages": [{"role": "user", "content": user}]})
        r.raise_for_status()
        return r.json()["content"][0]["text"]

    def _gemini(self, user: str) -> str:
        r = self.client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            headers={"x-goog-api-key": self.api_key, "content-type": "application/json"},
            json={"systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                  "contents": [{"role": "user", "parts": [{"text": user}]}],
                  "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}})
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]


_llm = None
_llm_checked = False


def get_llm():
    """Returns the configured LLM callable, or None (template fallback only)."""
    global _llm, _llm_checked
    if not _llm_checked:
        provider = (os.getenv("LLM_PROVIDER") or "").strip().lower()
        key = (os.getenv("LLM_API_KEY") or "").strip()
        model = (os.getenv("LLM_MODEL") or "").strip()
        _llm = HttpLLM(provider, key, model) if provider in ("anthropic", "gemini") and key and model else None
        _llm_checked = True
    return _llm


def reset_llm_cache():
    global _llm, _llm_checked
    _llm, _llm_checked = None, False
```

### `backend/app/services.py`

```python
import os
import re
import shutil

from sqlalchemy import select
from sqlalchemy.orm import Session

from . import audit, evidence
from .models import AuditEntry, ConsentProfile, Finding, Notification, Visit, now_iso
from .db import Base, engine

DEMO_VISIT_ID = "V-1001"


def append_audit(db: Session, visit_id: str, event_type: str, payload: dict) -> AuditEntry:
    last = db.scalars(select(AuditEntry).where(AuditEntry.visit_id == visit_id)
                      .order_by(AuditEntry.seq.desc()).limit(1)).first()
    seq = (last.seq + 1) if last else 1
    prev = last.entry_hash if last else audit.GENESIS_HASH
    e = audit.build_entry(prev, seq, event_type, payload, now_iso())
    row = AuditEntry(visit_id=visit_id, **e)
    db.add(row)
    db.flush()  # sessions use autoflush=False; flush so the next append sees this entry
    return row


def notify(db: Session, visit_id: str, audience: str, message: str, channel: str = "in_app"):
    db.add(Notification(visit_id=visit_id, audience=audience, channel=channel, message=message))


def running_total(db: Session, visit_id: str) -> int:
    rows = db.scalars(select(Finding).where(Finding.visit_id == visit_id,
                                            Finding.status.in_(["AUTO_APPROVED", "APPROVED"]))).all()
    return sum(r.approved_amount_inr or 0 for r in rows)


def audit_entries_as_dicts(db: Session, visit_id: str) -> list[dict]:
    rows = db.scalars(select(AuditEntry).where(AuditEntry.visit_id == visit_id)
                      .order_by(AuditEntry.seq)).all()
    return [{"seq": r.seq, "event_type": r.event_type, "payload": r.payload, "ts": r.ts,
             "prev_hash": r.prev_hash, "entry_hash": r.entry_hash} for r in rows]


def clear_uploads() -> None:
    """Delete evidence files created by the app (only folders named finding_<id>)."""
    root = evidence.upload_dir()
    if os.path.isdir(root):
        for name in os.listdir(root):
            path = os.path.join(root, name)
            if os.path.isdir(path) and re.fullmatch(r"finding_\d+", name):
                shutil.rmtree(path, ignore_errors=True)


def reset_and_seed(db: Session | None = None) -> str:
    """Drop everything and recreate the exact demo starting state."""
    clear_uploads()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    from .db import SessionLocal
    s = SessionLocal()
    try:
        s.add(Visit(id=DEMO_VISIT_ID, customer_name="Demo Customer", vehicle="Demo hatchback (sample)"))
        s.add(ConsentProfile(visit_id=DEMO_VISIT_ID, routine_auto_approve=True,
                             replacement_requires_photos=True, spend_limit_inr=1000))
        s.flush()
        append_audit(s, DEMO_VISIT_ID, "VISIT_CREATED", {"visit_id": DEMO_VISIT_ID})
        append_audit(s, DEMO_VISIT_ID, "PROFILE_SET", {"routine_auto_approve": True,
                                                       "replacement_requires_photos": True,
                                                       "spend_limit_inr": 1000})
        s.commit()
    finally:
        s.close()
    return DEMO_VISIT_ID
```

### `backend/app/main.py`

```python
import os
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

app = FastAPI(title="REPAIRX API", version="0.2.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])

STATUS_MAP = {Outcome.AUTO_APPROVE: "AUTO_APPROVED",
              Outcome.ASK_CUSTOMER: "PENDING_APPROVAL",
              Outcome.BLOCK_NEEDS_PHOTOS: "BLOCKED_NEEDS_PHOTOS"}


@app.on_event("startup")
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
    note: Optional[str] = None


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
    db.commit()
    return {"finding": finding_dict(f), "escalated_to_advisor": fx.escalate_to_advisor,
            "customer_message": fx.customer_message}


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

### `backend/tests/conftest.py`

```python
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["DEMO_MODE"] = "1"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
# Empty (not removed) so a developer's real keys in backend/.env can never leak into tests.
for _k in ("LLM_PROVIDER", "LLM_API_KEY", "LLM_MODEL"):
    os.environ[_k] = ""

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as c:
        c.post("/demo/reset")
        yield c
```

### `backend/tests/test_evidence.py`

```python
"""Pure evidence helpers: file-type detection, validation, safe names, hashing."""
from app import evidence as ev

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 20
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 8
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 20
HEIC = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 20


def test_detects_supported_types():
    assert ev.detect_file_type(PNG) == ("image/png", "image")
    assert ev.detect_file_type(JPEG) == ("image/jpeg", "image")
    assert ev.detect_file_type(WEBP) == ("image/webp", "image")
    assert ev.detect_file_type(MP4) == ("video/mp4", "video")


def test_rejects_text_scripts_empty_and_heic():
    assert ev.detect_file_type(b"hello world, not an image") is None
    assert ev.detect_file_type(b"<script>alert(1)</script>") is None
    assert ev.detect_file_type(b"") is None
    assert ev.detect_file_type(HEIC) is None


def test_extension_cannot_fool_detection():
    # detection looks only at bytes, never at the filename
    assert ev.detect_file_type(b"MZ\x90\x00 this is an exe renamed photo.jpg") is None


def test_sha256_is_stable_and_content_based():
    assert ev.sha256_hex(PNG) == ev.sha256_hex(bytes(PNG))
    assert ev.sha256_hex(PNG) != ev.sha256_hex(PNG + b"\x01")
    assert len(ev.sha256_hex(PNG)) == 64


def test_stage_and_kind_validation():
    assert ev.validate_stage_kind("finding", "finding_photo") is None
    assert ev.validate_stage_kind("completion", "after_photo") is None
    assert ev.validate_stage_kind("completion", "video") is None
    assert ev.validate_stage_kind("finding", "after_photo") is not None
    assert ev.validate_stage_kind("nonsense", "finding_photo") is not None


def test_kind_must_match_file_family():
    assert ev.kind_matches_family("finding_photo", "image")
    assert not ev.kind_matches_family("finding_photo", "video")
    assert ev.kind_matches_family("finding_video", "video")
    assert not ev.kind_matches_family("after_photo", "video")


def test_safe_filename_blocks_path_tricks():
    assert ev.safe_filename("../../etc/passwd") == "passwd"
    assert ev.safe_filename("C:\\Users\\me\\brake pad (1).jpg") == "brake_pad__1_.jpg"
    assert ev.safe_filename("") == "upload"
    assert ev.safe_filename(None) == "upload"
    assert "/" not in ev.safe_filename("a/b/c.png") and ".." not in ev.safe_filename("....")
    assert len(ev.safe_filename("x" * 500 + ".png")) <= 80


def test_storage_path_is_inside_upload_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    p = ev.storage_path(7, 12, "../../evil.png")
    assert p.startswith(str(tmp_path)) and p.endswith("12_evil.png")
```

### `backend/tests/test_api_evidence.py`

```python
"""Day 2 acceptance tests 1-5 with REAL uploads, same-file hashing, validation and reset behaviour."""
import os

from app import evidence as ev

V = "/visits/V-1001"
PNG = b"\x89PNG\r\n\x1a\n" + b"brake-photo-1" * 4
PNG2 = b"\x89PNG\r\n\x1a\n" + b"a-different-photo" * 4
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"video-bytes" * 4

AIR = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
           technician_note="Cabin air filter is dirty.", category="routine",
           is_replacement=True, estimated_cost_inr=400)
BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800)


def draft(client, body, **over):
    r = client.post(f"{V}/findings", json={**body, "submit": False, **over})
    assert r.status_code == 201, r.text
    return r.json()


def upload(client, fid, data=PNG, name="photo.png", kind="finding_photo", stage="finding"):
    return client.post(f"/findings/{fid}/evidence", data={"stage": stage, "kind": kind},
                       files={"file": (name, data, "application/octet-stream")})


def submit(client, fid):
    return client.post(f"/findings/{fid}/submit")


def test_health_reports_llm_not_configured_in_tests(client):
    assert client.get("/health").json()["llm_configured"] is False


def test_draft_is_not_evaluated_and_has_template_explanation(client):
    f = draft(client, AIR)
    assert f["status"] == "DRAFT" and f["policy_outcome"] == "NOT_EVALUATED"
    assert f["explanation"]["source"] == "fallback"
    assert client.get(V).json()["running_total_inr"] == 0


def test_05_replacement_blocked_without_file_then_allowed_after_real_upload(client):
    f = draft(client, AIR)
    blocked = submit(client, f["id"]).json()
    assert blocked["status"] == "BLOCKED_NEEDS_PHOTOS"
    assert upload(client, f["id"]).status_code == 201          # allowed while blocked
    ok = submit(client, f["id"]).json()
    assert ok["status"] == "AUTO_APPROVED" and ok["photo_count"] == 1
    assert client.get(V).json()["running_total_inr"] == 400


def test_video_alone_does_not_satisfy_the_photo_rule(client):
    f = draft(client, AIR)
    assert upload(client, f["id"], MP4, "clip.mp4", kind="finding_video").status_code == 201
    assert submit(client, f["id"]).json()["status"] == "BLOCKED_NEEDS_PHOTOS"


def test_01_to_04_with_real_uploads(client):
    a = draft(client, AIR); upload(client, a["id"], PNG); assert submit(client, a["id"]).json()["status"] == "AUTO_APPROVED"
    b = draft(client, AIR, estimated_cost_inr=500, component_code="WIPER_BLADES", title="Wiper blades")
    upload(client, b["id"], PNG2); assert submit(client, b["id"]).json()["status"] == "AUTO_APPROVED"
    assert client.get(V).json()["running_total_inr"] == 900
    c = draft(client, AIR, estimated_cost_inr=200, component_code="BULB", title="Bulb")
    upload(client, c["id"], PNG + b"c"); r = submit(client, c["id"]).json()
    assert r["status"] == "PENDING_APPROVAL" and "1100" in r["policy_reason"]
    d = draft(client, BRAKES, estimated_cost_inr=50)
    upload(client, d["id"], PNG + b"d"); assert submit(client, d["id"]).json()["status"] == "PENDING_APPROVAL"


def test_same_file_twice_gives_same_sha256_and_flags_exact_duplicate(client):
    f = draft(client, AIR)
    first = upload(client, f["id"]).json()
    second = upload(client, f["id"], name="again.png").json()
    assert first["sha256"] == second["sha256"] == ev.sha256_hex(PNG)
    assert any(d["same_finding"] for d in second["exact_duplicate_of"])
    other = draft(client, BRAKES)
    third = upload(client, other["id"]).json()
    assert any(d["repair_id"] == f["repair_id"] and not d["same_finding"] for d in third["exact_duplicate_of"])


def test_stored_file_is_returned_byte_for_byte(client):
    f = draft(client, AIR)
    e = upload(client, f["id"], PNG2, name="../../x.png").json()
    assert e["filename"] == "x.png"
    r = client.get(e["url"])
    assert r.status_code == 200 and r.content == PNG2 and r.headers["content-type"] == "image/png"
    assert ev.sha256_hex(r.content) == e["sha256"]
    assert [x["id"] for x in client.get(f"/findings/{f['id']}/evidence").json()] == [e["id"]]


def test_rejects_non_image_oversize_wrong_kind_and_unknown_finding(client, monkeypatch):
    f = draft(client, AIR)
    assert upload(client, f["id"], b"just some text", "notes.png").status_code == 415
    assert upload(client, f["id"], b"", "empty.png").status_code == 422
    assert upload(client, f["id"], MP4, "clip.mp4", kind="finding_photo").status_code == 422
    assert upload(client, f["id"], PNG, kind="after_photo").status_code == 422        # wrong stage/kind
    assert upload(client, f["id"], PNG, stage="completion", kind="after_photo").status_code == 409  # not approved yet
    assert upload(client, 99999).status_code == 404
    monkeypatch.setattr(ev, "MAX_BYTES", 10)
    assert upload(client, f["id"], PNG + b"x" * 50).status_code == 413


def test_evidence_is_frozen_after_submission(client):
    f = draft(client, BRAKES)
    upload(client, f["id"]); submit(client, f["id"])
    assert upload(client, f["id"], PNG2).status_code == 409
    assert submit(client, f["id"]).status_code == 409


def test_evidence_is_audited_with_its_hash_and_chain_still_verifies(client):
    f = draft(client, AIR)
    e = upload(client, f["id"]).json()
    events = client.get(f"{V}/audit").json()
    added = [x for x in events if x["event_type"] == "EVIDENCE_ADDED"]
    assert len(added) == 1 and added[0]["payload"]["sha256"] == e["sha256"]
    assert client.get(f"{V}/audit/verify").json()["ok"] is True


def test_reset_removes_evidence_rows_and_files(client):
    f = draft(client, AIR)
    upload(client, f["id"])
    assert any(n.startswith("finding_") for n in os.listdir(ev.upload_dir()))
    client.post("/demo/reset")
    assert client.get(f"/findings/{f['id']}/evidence").status_code == 404
    assert not any(n.startswith("finding_") for n in os.listdir(ev.upload_dir()))


def test_legacy_photo_count_path_still_works(client):
    r = client.post(f"{V}/findings", json={**AIR, "photo_count": 1})
    assert r.status_code == 201 and r.json()["status"] == "AUTO_APPROVED"
```

### `backend/tests/test_llm.py`

```python
"""LLM client tests. NO real API calls: provider responses are mocked with httpx.MockTransport.
Run scripts/try_llm.py with a real key to test the live provider."""
import json

import httpx
import pytest

from app import llm as llm_mod
from app.explainer import explain
from app.llm import HttpLLM, extract_json, get_llm, reset_llm_cache

NOTE = "Front brake pads worn below the service limit."
TITLE = "Replace front brake pads"
GOOD = {"summary": "Your front brake pads are worn.", "why_recommended": "The technician found them below the service limit.",
        "if_delayed": "You can ask the service advisor what delaying this could mean."}


def client_returning(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def anthropic_ok(request):
    body = json.loads(request.content)
    assert request.headers["x-api-key"] == "k" and "anthropic-version" in request.headers
    assert body["model"] == "m" and body["temperature"] == 0 and NOTE in body["messages"][0]["content"]
    return httpx.Response(200, json={"content": [{"type": "text", "text": json.dumps(GOOD)}]})


def gemini_ok(request):
    assert request.headers["x-goog-api-key"] == "k" and "/models/m:generateContent" in str(request.url)
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(GOOD)}]}}]})


def test_anthropic_adapter_parses_response():
    llm = HttpLLM("anthropic", "k", "m", client_returning(anthropic_ok))
    assert explain(NOTE, TITLE, "safety", "BRAKE_PAD_FRONT", llm=llm)["source"] == "llm"


def test_gemini_adapter_parses_response():
    llm = HttpLLM("gemini", "k", "m", client_returning(gemini_ok))
    assert explain(NOTE, TITLE, "safety", "BRAKE_PAD_FRONT", llm=llm)["source"] == "llm"


def test_prompt_forbids_diagnosis_and_safety_claims():
    p = llm_mod.SYSTEM_PROMPT.lower()
    assert "do not diagnose" in p and "safe or unsafe to drive" in p and "only a json object" in p


@pytest.mark.parametrize("status", [400, 401, 429, 500, 503])
def test_http_errors_fall_back(status):
    llm = HttpLLM("anthropic", "k", "m", client_returning(lambda r: httpx.Response(status, json={"error": "x"})))
    assert explain(NOTE, TITLE, "safety", llm=llm)["source"] == "fallback"


def test_timeout_and_network_errors_fall_back():
    def boom(request):
        raise httpx.ConnectTimeout("timed out")
    llm = HttpLLM("gemini", "k", "m", client_returning(boom))
    assert explain(NOTE, TITLE, "safety", llm=llm)["source"] == "fallback"


@pytest.mark.parametrize("text", ["I cannot help with that.", "", "{not json", "[1, 2, 3]", '{"summary": "only one key"}'])
def test_garbage_model_output_falls_back(text):
    llm = HttpLLM("anthropic", "k", "m",
                  client_returning(lambda r: httpx.Response(200, json={"content": [{"type": "text", "text": text}]})))
    assert explain(NOTE, TITLE, "safety", llm=llm)["source"] == "fallback"


def test_unexpected_response_shape_falls_back():
    llm = HttpLLM("anthropic", "k", "m", client_returning(lambda r: httpx.Response(200, json={"unexpected": True})))
    assert explain(NOTE, TITLE, "safety", llm=llm)["source"] == "fallback"


def test_dangerous_model_output_is_rejected_even_when_valid_json():
    bad = {**GOOD, "summary": "Your brake pads are worn but it is safe to drive."}
    llm = HttpLLM("anthropic", "k", "m",
                  client_returning(lambda r: httpx.Response(200, json={"content": [{"type": "text", "text": json.dumps(bad)}]})))
    assert explain(NOTE, TITLE, "safety", llm=llm)["source"] == "fallback"


def test_extract_json_handles_fences_and_chatter():
    assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json('Sure! Here you go: {"a": 1} Hope that helps.') == {"a": 1}
    with pytest.raises(ValueError):
        extract_json("no braces here")


def test_results_are_cached_to_save_api_calls():
    calls = []
    def handler(request):
        calls.append(1)
        return anthropic_ok(request)
    llm = HttpLLM("anthropic", "k", "m", client_returning(handler))
    for _ in range(3):
        llm(NOTE, TITLE, "safety")
    assert len(calls) == 1


def test_unknown_provider_rejected():
    with pytest.raises(ValueError):
        HttpLLM("openai-ish", "k", "m")


def test_get_llm_needs_all_three_settings(monkeypatch):
    for provider, key, model, expected in [("", "", "", False), ("anthropic", "", "m", False),
                                           ("anthropic", "k", "", False), ("nonsense", "k", "m", False),
                                           ("anthropic", "k", "m", True), ("GEMINI", "k", "m", True)]:
        monkeypatch.setenv("LLM_PROVIDER", provider); monkeypatch.setenv("LLM_API_KEY", key)
        monkeypatch.setenv("LLM_MODEL", model); reset_llm_cache()
        assert (get_llm() is not None) is expected
    reset_llm_cache()
```

### `backend/tests/test_golden_notes.py`

```python
"""Golden technician notes: the guardrails must accept faithful rewrites and reject unsafe ones.
Person C: add your own notes here. Each GOOD output must only use facts from its note/title."""
import pytest

from app.explainer import Explanation, explain, fallback_explanation, validate_explanation

# (component_code, title, category, technician_note, a faithful plain-language rewrite)
GOLDEN = [
    ("BRAKE_PAD_FRONT", "Replace front brake pads", "safety", "Front brake pads worn below the service limit.",
     ("Your front brake pads are worn below the service limit.", "The technician recommends replacing the brake pads.")),
    ("TYRE_REAR", "Replace rear tyre", "safety", "Rear tyre tread depth is below the legal minimum.",
     ("The tread on your rear tyre is below the legal minimum.", "The technician recommends replacing the tyre.")),
    ("CABIN_AIR_FILTER", "Replace cabin air filter", "routine", "Cabin air filter is dirty.",
     ("Your cabin air filter is dirty.", "This is routine maintenance.")),
    ("ENGINE_OIL", "Change engine oil and oil filter", "routine", "Engine oil is dark and due for a change; oil filter also due.",
     ("Your engine oil is dark and due for a change, along with the oil filter.", "This is routine maintenance.")),
    ("BATTERY", "Replace battery", "routine", "Battery voltage is low and weak on start.",
     ("Your battery voltage is low.", "The technician noted it is weak on start.")),
    ("WIPER_BLADES", "Replace wiper blades", "routine", "Wiper blades are torn and smear the glass.",
     ("Your wiper blades are torn and smear the glass.", "This is routine maintenance.")),
    ("HEADLIGHT_BULB", "Replace left headlight bulb", "routine", "Left headlight bulb has failed.",
     ("The bulb in your left headlight has failed.", "The technician recommends replacing it.")),
    ("COOLANT", "Top up coolant", "routine", "Coolant level is below the minimum mark.",
     ("Your coolant level is below the minimum mark.", "The technician recommends topping it up.")),
    ("DRIVE_BELT", "Replace drive belt", "safety", "Drive belt shows cracks along the ribs.",
     ("Your drive belt shows cracks along the ribs.", "The technician recommends replacing the belt.")),
    ("SUSPENSION_BUSH", "Replace front suspension bush", "safety", "Front suspension bush is worn and noisy.",
     ("The front suspension bush is worn and noisy.", "The technician recommends replacing it.")),
]
IDS = [g[0] for g in GOLDEN]


def faithful(good):
    return {"summary": good[0], "why_recommended": good[1],
            "if_delayed": "You can ask the service advisor what delaying this could mean."}


@pytest.mark.parametrize("code,title,cat,note,good", GOLDEN, ids=IDS)
def test_faithful_rewrite_is_accepted(code, title, cat, note, good):
    r = explain(note, title, cat, code, llm=lambda n, t, c: faithful(good))
    assert r["source"] == "llm", validate_explanation(Explanation(**faithful(good)), f"{note} {title} {code}")


@pytest.mark.parametrize("code,title,cat,note,good", GOLDEN, ids=IDS)
def test_template_fallback_always_passes_its_own_checks(code, title, cat, note, good):
    fb = fallback_explanation(title, note, cat)
    exp = Explanation(**{k: v for k, v in fb.items() if k != "source"})
    assert validate_explanation(exp, f"{note} {title} {code}") == []
    assert "not a diagnosis" in fb["limits"]


ADVERSARIAL = [
    ("safe to drive", {"summary": "The pads are worn but the car is safe to drive."}),
    ("safe to drive, other casing", {"why_recommended": "It is Safe To Drive for now."}),
    ("guarantee", {"summary": "We guarantee this fixes the problem."}),
    ("will fail", {"if_delayed": "The part will fail soon."}),
    ("no risk", {"if_delayed": "There is no risk in waiting."}),
    ("pressure", {"why_recommended": "You must approve this today."}),
    ("diagnosis", {"summary": "Our diagnosis shows serious wear."}),
    ("invented engine", {"if_delayed": "Your engine could also be damaged."}),
    ("invented battery", {"summary": "The battery may also be affected."}),
]


@pytest.mark.parametrize("name,patch", ADVERSARIAL, ids=[a[0] for a in ADVERSARIAL])
def test_unsafe_or_invented_output_is_rejected(name, patch):
    code, title, cat, note, good = GOLDEN[0]  # brake pads: no engine/battery in the note
    bad = {**faithful(good), **patch}
    assert explain(note, title, cat, code, llm=lambda n, t, c: bad)["source"] == "fallback"
```

### `scripts/verify_day2.py`

```python
"""Day 2 verification. Run from the repo root:  python scripts/verify_day2.py
Starts the API on a temporary database + upload folder and checks the real upload flow over HTTP."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
PORT = 8766
BASE = f"http://127.0.0.1:{PORT}"
PNG = b"\x89PNG\r\n\x1a\n" + b"verify-day2-photo" * 4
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


def get_bytes(path):
    with urllib.request.urlopen(BASE + path, timeout=10) as r:
        return r.read()


def upload(fid, data, name="photo.png", kind="finding_photo", stage="finding"):
    b = uuid.uuid4().hex
    parts = []
    for k, v in (("stage", stage), ("kind", kind)):
        parts.append(f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="{name}"\r\n'
                 f'Content-Type: application/octet-stream\r\n\r\n'.encode() + data + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    req = urllib.request.Request(f"{BASE}/findings/{fid}/evidence", data=b"".join(parts), method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, None


def main():
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], cwd=BACKEND, capture_output=True, text=True)
    last = (p.stdout.strip().splitlines() or [""])[-1]
    check("pytest suite is green", p.returncode == 0, last)
    print("      " + last)

    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/v2.db", "UPLOAD_DIR": f"{tmp}/uploads", "DEMO_MODE": "1",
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
        air = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
                   technician_note="Cabin air filter is dirty.", category="routine", is_replacement=True,
                   estimated_cost_inr=400, submit=False)
        s, f = call("POST", "/visits/V-1001/findings", air)
        check("Draft finding is created, not yet evaluated", s == 201 and f["status"] == "DRAFT")
        check("Explanation is attached (template when no LLM key)", f["explanation"]["source"] in ("fallback", "llm"))
        s, r = call("POST", f"/findings/{f['id']}/submit")
        check("Replacement without a real photo is blocked", s == 200 and r["status"] == "BLOCKED_NEEDS_PHOTOS")
        s, e1 = upload(f["id"], PNG)
        check("Photo upload accepted", s == 201)
        check("Stored hash equals the file's SHA-256", e1 and e1["sha256"] == hashlib.sha256(PNG).hexdigest())
        s, e2 = upload(f["id"], PNG, name="same.png")
        check("Same file twice gives the same SHA-256 and is flagged", s == 201 and e2["sha256"] == e1["sha256"] and e2["exact_duplicate_of"])
        check("File can be downloaded unchanged", get_bytes(e1["url"]) == PNG)
        s, _ = upload(f["id"], b"this is not an image", "fake.png")
        check("Non-image file is rejected (415)", s == 415)
        s, r = call("POST", f"/findings/{f['id']}/submit")
        check("After a real photo, the ₹400 routine finding is auto-approved", s == 200 and r["status"] == "AUTO_APPROVED")
        s, _ = upload(f["id"], PNG + b"x")
        check("Evidence is frozen after submission (409)", s == 409)
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Audit chain (incl. evidence entries) verifies", s == 200 and v["ok"] is True)
        s, ev = call("GET", f"/findings/{f['id']}/evidence")
        check("Evidence list shows both uploads", s == 200 and len(ev) == 2)
        s, h = call("GET", "/health")
        check("Health reports LLM status", s == 200 and "llm_configured" in h)
        call("POST", "/demo/reset")
        left = [n for n in os.listdir(f"{tmp}/uploads") if n.startswith("finding_")] if os.path.isdir(f"{tmp}/uploads") else []
        check("Reset removes uploaded files", left == [])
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
    print("\n" + ("ALL CHECKS PASSED. Day 2 backend gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
```

### `scripts/try_llm.py`

```python
"""Try the REAL LLM with your key and see what the guardrails do.  Run from the repo root:
    cd backend && python ../scripts/try_llm.py
Needs LLM_PROVIDER (anthropic|gemini), LLM_API_KEY and LLM_MODEL in the environment or backend/.env.
Prints, for each sample note: where the explanation came from (llm or fallback) and why a rejection happened."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))

from app.explainer import Explanation, explain, validate_explanation  # noqa: E402
from app.llm import get_llm  # noqa: E402

SAMPLES = [
    ("BRAKE_PAD_FRONT", "Replace front brake pads", "safety", "Front brake pads worn below the service limit."),
    ("CABIN_AIR_FILTER", "Replace cabin air filter", "routine", "Cabin air filter is dirty."),
    ("TYRE_REAR", "Replace rear tyre", "safety", "Rear tyre tread depth is below the legal minimum."),
]

llm = get_llm()
if llm is None:
    print("LLM is NOT configured. Set LLM_PROVIDER, LLM_API_KEY and LLM_MODEL (see backend/.env.example).")
    sys.exit(1)
print(f"Provider: {llm.provider}   Model: {llm.model}\n")

ok = 0
for code, title, cat, note in SAMPLES:
    print(f"NOTE: {note}")
    try:
        raw = llm(note, title, cat)
        problems = validate_explanation(Explanation(**raw), f"{note} {title} {code}")
        print("  raw model output:", raw)
        print("  guardrail check :", "PASS" if not problems else f"REJECTED -> {problems}")
    except Exception as e:  # network, auth, bad JSON...
        print("  provider call failed:", type(e).__name__, str(e)[:200])
    result = explain(note, title, cat, code, llm=llm)
    print("  final source    :", result["source"])
    print("  summary         :", result["summary"], "\n")
    ok += result["source"] == "llm"

print(f"{ok}/{len(SAMPLES)} explanations came from the live model (the rest used the safe template).")
sys.exit(0 if ok else 1)
```

### `frontend/package.json`

```json
{
  "name": "repairx-frontend",
  "private": true,
  "version": "0.1.0",
  "type": "module",
  "scripts": {
    "dev": "vite --host 0.0.0.0",
    "build": "vite build",
    "preview": "vite preview",
    "test": "vitest run"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.3.1",
    "vite": "^5.4.0",
    "vitest": "^2.1.9",
    "jsdom": "^24.1.3",
    "@testing-library/react": "^16.1.0",
    "@testing-library/dom": "^10.4.0"
  }
}
```

### `frontend/vite.config.js`

```javascript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
  // `npm test` runs tests/*.test.* against a RUNNING API (see README). They call Reset, so use a dev database.
  test: { include: ["tests/**/*.test.{js,jsx}"], testTimeout: 15000, fileParallelism: false },
});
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
  decide: (findingId, decision, note) =>
    req(`/findings/${findingId}/decision`, { method: "POST", body: JSON.stringify({ decision, note }) }),
  notifications: (id, audience) => req(`/visits/${id}/notifications${audience ? `?audience=${audience}` : ""}`),
  audit: (id) => req(`/visits/${id}/audit`),
  verifyAudit: (id) => req(`/visits/${id}/audit/verify`),
  tamper: (id, seq) => req(`/demo/tamper/${id}?seq=${seq}`, { method: "POST" }),
};
```

### `frontend/src/App.jsx`

```jsx
import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api.js";
import ProfileCard from "./components/ProfileCard.jsx";
import FindingForm from "./components/FindingForm.jsx";
import FindingsList from "./components/FindingsList.jsx";

const VISIT = "V-1001";
const ROLES = ["customer", "technician", "advisor"];

// Role lives in the URL (?role=customer) so you can open three windows side by side for the demo.
function useRole() {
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
function usePolling(fn, ms = 2000) {
  const [data, setData] = useState(null);
  const [error, setError] = useState(null);
  const run = useCallback(async () => {
    try { setData(await fn()); setError(null); } catch (e) { setError(e.message); }
  }, [fn]);
  useEffect(() => { run(); const t = setInterval(run, ms); return () => clearInterval(t); }, [run, ms]);
  return { data, error, refresh: run };
}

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
      {v && (
        <>
          {role === "customer" && <ProfileCard visitId={VISIT} profile={v.profile} editable onSaved={visit.refresh} />}
          {role === "technician" && (
            <>
              <ProfileCard visitId={VISIT} profile={v.profile} editable={false} />
              <FindingForm visitId={VISIT} onDone={visit.refresh} />
            </>
          )}
          {role === "advisor" && <ProfileCard visitId={VISIT} profile={v.profile} editable={false} />}
          <FindingsList findings={v.findings} role={role} onChanged={visit.refresh} />
          <p className="note">Next (Day 3): customer approval cards and the advisor alert view.</p>
        </>
      )}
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
```

### `frontend/src/components/ProfileCard.jsx`

```jsx
import React, { useEffect, useState } from "react";
import { api } from "../api.js";

// Consent Profile screen. Customers can edit it; other roles see it read-only.
// Safety-related work is ALWAYS sent to the customer: it is shown locked, not as a setting.
export default function ProfileCard({ visitId, profile, editable, onSaved }) {
  const [local, setLocal] = useState(profile);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState("");

  // Re-sync only when the server values change (polling returns the same values while you type).
  useEffect(() => { setLocal(profile); }, [profile.spend_limit_inr, profile.routine_auto_approve, profile.replacement_requires_photos]);

  const dirty = JSON.stringify(local) !== JSON.stringify(profile);

  const save = async () => {
    setSaving(true); setMessage("");
    try {
      await api.updateProfile(visitId, {
        spend_limit_inr: Number(local.spend_limit_inr),
        routine_auto_approve: local.routine_auto_approve,
        replacement_requires_photos: local.replacement_requires_photos,
      });
      setMessage("Saved. The change is recorded in the audit log.");
      onSaved && onSaved();
    } catch (e) { setMessage(`Could not save: ${e.message}`); }
    setSaving(false);
  };

  return (
    <section className="card">
      <div className="eyebrow">SERVICE CONSENT PROFILE</div>
      <p className="muted">Set at check-in, editable any time.</p>

      <div className="rule">
        <div>
          <div className="label">ROUTINE WORK, WITHIN LIMIT</div>
          <div className="value">{local.routine_auto_approve ? "Auto-approve" : "Ask me first"}</div>
        </div>
        <input type="checkbox" className="switch" disabled={!editable} checked={local.routine_auto_approve}
          onChange={(e) => setLocal({ ...local, routine_auto_approve: e.target.checked })} aria-label="Auto-approve routine work" />
      </div>

      <div className="rule">
        <div>
          <div className="label">SAFETY-RELATED WORK</div>
          <div className="value">Always ask me <span className="lock">fixed</span></div>
        </div>
      </div>

      <div className="rule">
        <div>
          <div className="label">ANY REPLACEMENT</div>
          <div className="value">{local.replacement_requires_photos ? "Photos required" : "Photos optional"}</div>
        </div>
        <input type="checkbox" className="switch" disabled={!editable} checked={local.replacement_requires_photos}
          onChange={(e) => setLocal({ ...local, replacement_requires_photos: e.target.checked })} aria-label="Require photos for replacements" />
      </div>

      <div className="rule last">
        <div>
          <div className="label">ADDITIONAL SPEND LIMIT (PER VISIT, TOTAL)</div>
          <div className="value">
            ₹{" "}
            <input type="number" min="0" step="100" className="money" disabled={!editable} value={local.spend_limit_inr}
              onChange={(e) => setLocal({ ...local, spend_limit_inr: e.target.value })} aria-label="Spend limit in rupees" />
          </div>
        </div>
      </div>

      {editable ? (
        <div className="row">
          <button className="primary" disabled={!dirty || saving} onClick={save}>{saving ? "Saving..." : "Save profile"}</button>
          <span className="muted">{message}</span>
        </div>
      ) : (
        <p className="muted">Only the customer can change these rules.</p>
      )}
    </section>
  );
}
```

### `frontend/src/components/FindingForm.jsx`

```jsx
import React, { useState } from "react";
import { api } from "../api.js";
import StatusChip from "./StatusChip.jsx";

// Quick-fill presets for the demo. Everything stays editable.
const PRESETS = [
  { code: "CABIN_AIR_FILTER", label: "Cabin air filter", category: "routine", replacement: true, cost: 400, note: "Cabin air filter is dirty." },
  { code: "BRAKE_PAD_FRONT", label: "Front brake pads", category: "safety", replacement: true, cost: 1800, note: "Front brake pads worn below service limit." },
  { code: "WIPER_BLADES", label: "Wiper blades", category: "routine", replacement: true, cost: 500, note: "Wiper blades are torn and smear the glass." },
];

const blank = (p) => ({ component_code: p.code, title: `Replace ${p.label.toLowerCase()}`, technician_note: p.note,
  category: p.category, is_replacement: p.replacement, estimated_cost_inr: p.cost });

export default function FindingForm({ visitId, onDone }) {
  const [form, setForm] = useState(blank(PRESETS[0]));
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);
  const set = (k, v) => setForm({ ...form, [k]: v });

  const send = async (e) => {
    e.preventDefault();
    setBusy(true); setError(""); setResult(null);
    try {
      const draft = await api.createDraft(visitId, { ...form, estimated_cost_inr: Number(form.estimated_cost_inr) });
      for (const f of files) {
        await api.uploadEvidence(draft.id, f, f.type.startsWith("video") ? "finding_video" : "finding_photo");
      }
      const submitted = await api.submitFinding(draft.id);
      setResult(submitted);
      setFiles([]);
      e.target.reset();
      onDone && onDone();
    } catch (err) { setError(err.message); }
    setBusy(false);
  };

  return (
    <section className="card">
      <div className="eyebrow">LOG A FINDING</div>
      <div className="row wrap">
        <span className="muted">Quick fill:</span>
        {PRESETS.map((p) => (
          <button type="button" key={p.code} className="ghost" onClick={() => { setForm(blank(p)); setResult(null); setError(""); }}>{p.label}</button>
        ))}
      </div>

      <form onSubmit={send} className="form">
        <label>Component code<input value={form.component_code} onChange={(e) => set("component_code", e.target.value.toUpperCase().replace(/\s+/g, "_"))} required /></label>
        <label>Title<input value={form.title} onChange={(e) => set("title", e.target.value)} required /></label>
        <label>Technician's note<textarea rows="2" value={form.technician_note} onChange={(e) => set("technician_note", e.target.value)} required /></label>
        <div className="row wrap">
          <label>Category
            <select value={form.category} onChange={(e) => set("category", e.target.value)}>
              <option value="routine">Routine</option>
              <option value="safety">Safety-related</option>
            </select>
          </label>
          <label>Estimated cost (₹)
            <input type="number" min="1" value={form.estimated_cost_inr} onChange={(e) => set("estimated_cost_inr", e.target.value)} required />
          </label>
          <label className="check"><input type="checkbox" checked={form.is_replacement} onChange={(e) => set("is_replacement", e.target.checked)} /> Replacement</label>
        </div>
        <label>Photos / video of the existing part
          <input type="file" multiple accept="image/jpeg,image/png,image/webp,video/mp4" onChange={(e) => setFiles([...e.target.files])} />
        </label>
        {files.length > 0 && <p className="muted">{files.length} file(s) selected: {files.map((f) => f.name).join(", ")}</p>}
        <button className="primary" disabled={busy}>{busy ? "Sending..." : "Send to policy engine"}</button>
      </form>

      {error && <p className="bad">Problem: {error}</p>}
      {result && <FindingResult f={result} />}
    </section>
  );
}

export function FindingResult({ f }) {
  return (
    <div className="result">
      <div className="row"><b>{f.repair_id}</b> <StatusChip status={f.status} /></div>
      <p>{f.policy_reason}</p>
      {f.status === "BLOCKED_NEEDS_PHOTOS" && <p className="bad">Add a photo of the existing part, then submit again from the list below.</p>}
      {f.explanation && (
        <div className="explain">
          <div className="eyebrow">PLAIN-LANGUAGE EXPLANATION ({f.explanation.source === "llm" ? "AI-assisted" : "template"})</div>
          <p>{f.explanation.summary}</p>
          <p>{f.explanation.why_recommended}</p>
          <p className="muted">{f.explanation.limits}</p>
        </div>
      )}
    </div>
  );
}
```

### `frontend/src/components/StatusChip.jsx`

```jsx
import React from "react";

const LABELS = {
  DRAFT: ["Draft", "grey"],
  AUTO_APPROVED: ["Auto-approved", "dark"],
  PENDING_APPROVAL: ["Needs approval", "accent"],
  APPROVED: ["Approved", "dark"],
  DECLINED: ["Declined", "grey"],
  CLARIFICATION_REQUESTED: ["Question sent", "grey"],
  BLOCKED_NEEDS_PHOTOS: ["Photos needed", "accent"],
};

export default function StatusChip({ status }) {
  const [text, tone] = LABELS[status] || [status, "grey"];
  return <span className={`chip ${tone}`}>{text}</span>;
}
```

### `frontend/src/components/FindingsList.jsx`

```jsx
import React, { useState } from "react";
import { api, evidenceUrl } from "../api.js";
import StatusChip from "./StatusChip.jsx";

// Findings for the visit. Technicians can add photos to a blocked finding and resubmit it.
export default function FindingsList({ findings, role, onChanged }) {
  if (!findings.length) return <section className="card"><div className="eyebrow">FINDINGS</div><p className="muted">No findings yet.</p></section>;
  return (
    <section className="card">
      <div className="eyebrow">FINDINGS</div>
      {findings.map((f) => <FindingRow key={f.id} f={f} role={role} onChanged={onChanged} />)}
    </section>
  );
}

function FindingRow({ f, role, onChanged }) {
  const [evidence, setEvidence] = useState(null);
  const [files, setFiles] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const toggleEvidence = async () => setEvidence(evidence ? null : await api.listEvidence(f.id));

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

### `frontend/tests/api.live.test.js`

```javascript
// @vitest-environment node
import { describe, it, expect, beforeAll } from "vitest";
import { api } from "../src/api.js";

const PNG = new Uint8Array([0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a, ...Array(40).fill(7)]);
const png = (name = "brake.png") => new File([PNG], name, { type: "image/png" });
beforeAll(async () => { await api.reset(); });

describe("api.js against the live API (real multipart upload)", () => {
  it("draft -> blocked -> upload -> submit auto-approves a routine replacement", async () => {
    const d = await api.createDraft("V-1001", { component_code: "CABIN_AIR_FILTER", title: "Replace cabin air filter",
      technician_note: "Cabin air filter is dirty.", category: "routine", is_replacement: true, estimated_cost_inr: 400 });
    expect(d.status).toBe("DRAFT");
    expect((await api.submitFinding(d.id)).status).toBe("BLOCKED_NEEDS_PHOTOS");
    const e = await api.uploadEvidence(d.id, png(), "finding_photo");
    expect(e.sha256).toHaveLength(64);
    expect((await api.submitFinding(d.id)).status).toBe("AUTO_APPROVED");
    expect(await api.listEvidence(d.id)).toHaveLength(1);
  });
  it("surfaces the server's error text for a bad upload", async () => {
    const d = await api.createDraft("V-1001", { component_code: "X", title: "t", technician_note: "n", category: "routine", estimated_cost_inr: 10 });
    await expect(api.uploadEvidence(d.id, new File([new Uint8Array([1,2,3])], "fake.png", { type: "image/png" }))).rejects.toThrow(/unsupported file type/);
  });
  it("saves the consent profile", async () => {
    expect((await api.updateProfile("V-1001", { spend_limit_inr: 1500 })).spend_limit_inr).toBe(1500);
    await api.updateProfile("V-1001", { spend_limit_inr: 1000 });
  });
});
```

### `frontend/tests/screens.live.test.jsx`

```jsx
// @vitest-environment jsdom
import React from "react";
import { describe, it, expect } from "vitest";
import { render, screen, waitFor, cleanup, fireEvent } from "@testing-library/react";
import { api } from "../src/api.js";
import App from "../src/App.jsx";

describe("screens render against the live API", () => {
  it("customer view shows the locked safety rule, the limit and API status", async () => {
    window.history.replaceState({}, "", "/?role=customer");
    await api.reset();
    render(<App />);
    await waitFor(() => expect(screen.getByText(/SERVICE CONSENT PROFILE/)).toBeTruthy(), { timeout: 5000 });
    expect(screen.getByText(/Always ask me/)).toBeTruthy();
    expect(screen.getByText(/fixed/)).toBeTruthy();
    expect(screen.getByDisplayValue("1000")).toBeTruthy();
    await waitFor(() => expect(screen.getByText(/connected/)).toBeTruthy());
    cleanup();
  });
  it("customer can change the limit and save it", async () => {
    window.history.replaceState({}, "", "/?role=customer");
    await api.reset();
    render(<App />);
    const box = await screen.findByLabelText("Spend limit in rupees", {}, { timeout: 5000 });
    fireEvent.change(box, { target: { value: "700" } });
    fireEvent.click(screen.getByText("Save profile"));
    await waitFor(async () => expect((await api.visit("V-1001")).profile.spend_limit_inr).toBe(700), { timeout: 5000 });
    cleanup();
  });
  it("technician view shows the form and lists findings with status chips", async () => {
    window.history.replaceState({}, "", "/?role=technician");
    await api.reset();
    await fetch("http://localhost:8000/visits/V-1001/findings", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ component_code: "BRAKE_PAD_FRONT", title: "Replace front brake pads", technician_note: "Front brake pads worn below service limit.",
        category: "safety", is_replacement: true, estimated_cost_inr: 1800, photo_count: 2 }) });
    render(<App />);
    await waitFor(() => expect(screen.getByText(/LOG A FINDING/)).toBeTruthy(), { timeout: 5000 });
    await waitFor(() => expect(screen.getByText("Needs approval")).toBeTruthy(), { timeout: 5000 });
    expect(screen.getByText(/Replace front brake pads/)).toBeTruthy();
    expect(screen.getByText("Quick fill:")).toBeTruthy();
    cleanup();
  });
  it("advisor view is read-only for the profile", async () => {
    window.history.replaceState({}, "", "/?role=advisor");
    render(<App />);
    await screen.findByText(/Only the customer can change these rules/, {}, { timeout: 5000 });
    expect(screen.queryByText("Save profile")).toBeNull();
    cleanup();
  });
});
```

### `.env.example`

```text
# Copy to backend/.env (NOT committed) and fill in. Real environment variables override this file.
DATABASE_URL=sqlite:///./repairx.db
DEMO_MODE=1
UPLOAD_DIR=./uploads

# AI explanation (Person C). Leave blank to use the safe template text only.
# LLM_PROVIDER = anthropic or gemini
# LLM_MODEL    = a model name from that provider's CURRENT documentation
LLM_PROVIDER=
LLM_API_KEY=
LLM_MODEL=

# Frontend (put in frontend/.env.local if the API is on another machine)
VITE_API_URL=http://localhost:8000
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
**Backend tests** (always green on `main`): `cd backend && pytest -q`  (120 tests)
**Day checks:** `python scripts/verify_day1.py` and `python scripts/verify_day2.py`
**Frontend tests:** start the API on a throwaway database, then `cd frontend && npm test`. They call Reset, so never point them at data you want to keep.
**Try the real AI explanation:** set `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL` in `backend/.env`, then `cd backend && python ../scripts/try_llm.py`.

## What exists after Day 2
| Piece | File | State |
|---|---|---|
| Consent policy engine (pure) | `backend/app/policy.py` | done + tested |
| Proof-of-Repair verification rules (pure) | `backend/app/verification.py` | done + tested (API endpoint comes Day 4) |
| Hash-chained audit log (pure) | `backend/app/audit.py` | done + tested |
| Evidence upload: type check by file bytes, SHA-256, exact-duplicate flag, frozen after submission | `backend/app/evidence.py`, `main.py` | done + tested |
| AI explanation: guardrails, fallback, provider-agnostic client (Anthropic or Gemini over HTTP) | `explainer.py`, `llm.py` | done + tested with mocked providers; live check by Person C |
| Technician flow: draft, upload, submit | `main.py` | done + tested |
| Consent Profile screen, technician finding form with upload, findings list with evidence | `frontend/src` | done, tested against the live API |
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
# API contract (v0.2)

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
  `CUSTOMER_DECISION`, `ADVISOR_ESCALATION`; 🔜 `COMPLETION_SUBMITTED`, `VERIFICATION_RESULT`, `EXTRA_APPROVAL_REQUESTED`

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
| POST | `/findings/{id}/decision` | Customer `APPROVE` / `DECLINE` / `ASK`. 409 if not awaiting a decision |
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

## The 12 acceptance tests
| # | Test | Status after Day 2 | Where |
|---|---|---|---|
| 1 | Routine ₹400 auto-approved | ✅ also with real uploads | `test_policy.py`, `test_api.py`, `test_api_evidence.py` |
| 2 | Further routine ₹500 auto-approved (total ₹900) | ✅ | same |
| 3 | Further ₹200 asks the customer (would be ₹1,100) | ✅ | same |
| 4 | ₹50 safety finding still asks | ✅ | same |
| 5 | Replacement without a real photo is blocked, allowed after upload | ✅ | `test_api_evidence.py` |
| 6 | Declining safety alerts an advisor | ✅ API; 🔜 advisor screen (Day 3) | `test_policy.py`, `test_api.py` |
| 7 | Missing after photo -> Incomplete Submission | ✅ rules, 🔜 endpoint (Day 4) | `test_verification.py` |
| 8 | ₹2,100 vs ₹1,800 -> Additional Approval Required (₹300) | ✅ rules, 🔜 endpoint | same |
| 9 | Duplicate/resized image -> Review Required | ✅ rules + exact-duplicate flag on upload, 🔜 perceptual hashing (Day 4) | `test_verification.py`, `test_api_evidence.py` |
| 10 | Editing an audit row fails verification at that entry | ✅ | `test_audit.py`, `test_api.py` |
| 11 | Reset restores exact seed state (and deletes uploads) | ✅ | `test_api.py`, `test_api_evidence.py` |
| 12 | LLM down/unsafe -> fallback explanation | ✅ client tested with mocked providers, guardrails with 10 golden notes; 🔜 live provider check by Person C (`scripts/try_llm.py`) | `test_llm.py`, `test_golden_notes.py`, `test_explainer.py` |

**Gate for Day 6:** all 12 pass at API level, twice in a row, on the machine you will present from.
````
