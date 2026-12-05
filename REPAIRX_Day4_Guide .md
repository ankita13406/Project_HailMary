# REPAIRX Day 4: completion proof, verification, extra approval, reused-photo detection

**Today is Wednesday 2 December (deadline Monday 7 December).** This is the core of your Proof-of-Repair idea.
**Gate:** `pytest -q` shows **153 passed**, `python scripts\verify_all.py` shows `ALL CHECKS PASSED`, `npm test` shows **18 passed**, and the browser checks in Step 5 work.

## What changes
- **Completion proof:** after the work, the technician uploads an after photo (and optionally the removed part), enters the final cost and part details, confirms completion, and submits.
- **Verification (plain rules, no AI):** the system compares what was submitted with what the customer approved and gives one of four results, with every reason listed:
  1. **Incomplete Submission**: mandatory evidence or part details missing, or completion not confirmed.
  2. **Additional Approval Required**: final cost above the approved amount, or different work.
  3. **Review Required**: a reused or near-identical image, or a part number not valid for that part.
  4. **Documentation Complete**: every check passed.
- **Extra approval:** a higher final bill is **not** approved until the customer approves it. Approve: the amount is added, the documents are re-checked. Decline: the advisor is alerted and the technician can submit a corrected bill.
- **Reused-photo detection:** a perceptual hash catches the same photo reused (for example the before photo as the after photo), resized, re-saved or slightly brightened. It warns at upload and again at verification.
- **Screens:** technician completion form, a verification panel showing the five checks, the customer's extra-approval card, and an advisor "documentation review" list.
- **More reliable frontend tests:** several tests now accept a sentence that appears in two places (for example the banner and the notification list). They failed on a slower PC before this fix, although the app was fine. Waits are also longer, but only matter on slow machines.
- **Safeguards:** the status bar shows "Reused-photo check: on/off" so a missing Pillow cannot silently switch detection off. The Day 1-3 check scripts are now safe on Windows pipes, and `verify_all.py` includes Day 4.

## Dependencies added
**Pillow** (image library). It is now in `requirements.txt`. If you already ran `pip install Pillow imagehash`, that is fine: `imagehash` is not used.

## Step by step

### Step 1: save your work and merge Day 3
```powershell
cd "D:\Tek Qubit\repairx"
git add . ; git commit -m "Save before Day 4"
```
If you have not yet merged `day2-evidence` into `main` on GitHub, do that first, then `git checkout main` and `git pull`.

### Step 2: apply this guide's code
Save this file as `REPAIRX_Day4_Guide.md` next to `extract_guide.py` and run:
```powershell
python extract_guide.py REPAIRX_Day4_Guide.md --force
git status
```
**Verify:** 31 files changed or added. (Ignore the tool's closing "Expected 32 files": that number is for Day 1.)

### Step 3: install the new dependency
```powershell
cd backend
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -c "import PIL; print('Pillow', PIL.__version__)"
```
**Verify:** it prints `Pillow <version>`.

### Step 4: run everything (stop your API first: Ctrl+C in its window)
```powershell
cd "D:\Tek Qubit\repairx"
python scripts\verify_all.py
```
**Verify:** `153 passed`, Day 1 to Day 4 HTTP checks all `PASS`, frontend build and `18 passed` frontend tests, and `ALL CHECKS PASSED` (warnings about commit and push are fine until Step 7).

### Step 5: check it in the browser (about 15 minutes)
Start the API (`uvicorn app.main:app --reload --port 8000` in `backend`) and the frontend (`npm run dev` in `frontend`). Open three browser windows: `?role=customer`, `?role=technician`, `?role=advisor`. The status bar must say **Reused-photo check: on**. Press **Reset demo**.

**You need three DIFFERENT photos** (from your earlier image set): `brake_pads_worn.png` (before), `brake_pads_new_installed.png` (after), and a resized copy of the first one, `brake_pads_worn_copy.png`. Make the copy in Paint: Resize to 50%, Save as.

| Do this | Expect |
|---|---|
| **A. Setup.** Technician: Quick fill **Front brake pads**, add `brake_pads_worn.png`, send. Customer: **Approve** | Finding shows approved. A **SUBMIT COMPLETION PROOF** form appears under it in the technician window |
| **B. Incomplete.** Technician: fill Part manufacturer `Brand X`, Part number `ABC123`, tick the confirmation, **do not** choose an after photo, **Submit completion proof** | Panel: **Incomplete Submission**, the check "Required evidence submitted" shows ✗, reason "Missing mandatory evidence: after_photo". The technician's notifications say it is incomplete |
| **C. Fixed.** Choose `brake_pads_new_installed.png` as the After photo, **Submit completion proof** again | **Documentation Complete**, all five checks ✓, text "Documentation check only. REPAIRX does not inspect the work or certify the repair or the vehicle". Customer's notifications say the same, and "not an inspection" |
| **D. Overrun.** Reset demo. Repeat A. Then in the form set Final cost to `2100`, pick the after photo, confirm, part details, submit | **Additional Approval Required**. Customer window: **EXTRA APPROVAL NEEDED**, YOU APPROVED ₹1800, FINAL BILL ₹2100, EXTRA ₹300, and "cannot treat this as approved unless you approve it". The header total stays ₹1800 |
| **E. Approve extra.** Customer: **Approve extra ₹300** | Status **Documented**, verification **Documentation Complete**, header total ₹2100. Decision history shows the extra approval |
| **F. Decline extra.** Reset, repeat D, customer: **Decline extra** | Advisor window shows "The customer declined the extra charge". Header total stays ₹1800. Technician: set Final cost back to `1800`, submit | **Documentation Complete** |
| **G. Reused photo.** Reset, repeat A. Technician: use `brake_pads_worn.png` (the BEFORE photo) as the After photo and submit | **Review Required**, ✗ "No reused or near-identical images". Advisor window: **DOCUMENTATION REVIEW (1)** with the reason |
| **H. Resized copy.** Reset, repeat A. Use `brake_pads_worn_copy.png` (the 50% copy) as the After photo | Same result: **Review Required** |
| **I. Bad part number.** Reset, repeat A, correct after photo, Part number `ZZZ999` | **Review Required**, reason "Part number ZZZ999 is not listed for BRAKE_PAD_FRONT" |
| **J. Record.** Any window: **Verify record**, then **Demo: tamper with entry 3** | Intact first, then altered at entry 3. **Show entries** lists COMPLETION_SUBMITTED and VERIFICATION_RESULT |

If a row behaves differently, send me the row letter, what you saw, and a screenshot.

### Step 6: frontend tests (API running on a throwaway database)
```powershell
cd "D:\Tek Qubit\repairx\frontend"
$env:VITE_API_URL="http://localhost:8000"
npm test
```
**Verify:** `Tests  18 passed (18)`.

### Step 7: commit and push
```powershell
cd "D:\Tek Qubit\repairx"
git add .
git commit -m "Day 4: completion proof, verification, extra approval, reused-photo detection"
git push
git tag day4-verified
git push --tags
```

## Day 4 gate
- [ ] `verify_all.py`: ALL CHECKS PASSED (153 backend, Day 1-4 checks, 18 frontend tests)
- [ ] Step 5 rows A to J work in the browser
- [ ] The status bar shows "Reused-photo check: on"
- [ ] Pushed, tagged `day4-verified`

## Say these limits out loud (judges will ask)
- Reused-photo detection catches the same photo reused, resized, re-saved or brightened (measured 0 to 2 bits of difference against a threshold of 5; different photos measured 20 or more). It does **not** catch a 10% crop (about 12 bits), a rotated copy, or a new photo of the same part. A dishonest shop can still upload a plausible fake.
- Verification checks **documents against what the customer approved**. It does not inspect the work, certify the repair, or say the vehicle is safe.
- "Review Required" has no resolve button yet: the advisor sees it and follows up. That is future work.

## Remaining schedule
| Day | Build | Verify |
|---|---|---|
| **Fri 4 Dec** | Before/after report screen with print view, one simulation button, all 12 acceptance tests automated. **Feature freeze Friday night** | `verify_all.py` green twice in a row, plus a timed run of the demo script |
| **Sat 5 Dec** | Bug fixes only. Three rehearsals, backup screen recording, update deck slides 3 and 6 to match what really works, jury Q&A | recording plays on a second machine |
| **Sun 6 Dec** | Final regression on a fresh clone, submission package, **submit by evening** | confirmation screenshot |
| **Mon 7 Dec** | Deadline day: buffer only | |

Cut order if you fall behind: QR receipt, then the simulation button, then PDF download (keep the print view), then the live LLM (keep the template). Never cut the policy engine, the verification statuses, the audit chain or the tamper test.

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
Pillow>=10.0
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
import math
import os
import re
from io import BytesIO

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


# ---------- perceptual hash (finds reused / resized / re-saved copies of the same photo) ----------
# 64-bit pHash using only Pillow: grayscale -> 32x32 -> 2D DCT -> keep the 8x8 low frequencies -> bit = above median.
# Similar-looking images give hashes that differ in only a few bits. It does NOT recognise a new photo of the same part.
_PH_SIZE = 32
_PH_COS = [[math.cos((2 * x + 1) * u * math.pi / (2 * _PH_SIZE)) for x in range(_PH_SIZE)] for u in range(8)]
_MAX_PIXELS = 50_000_000


def compute_phash(data: bytes):
    """Returns a 16-hex-character perceptual hash, or None if the bytes are not a decodable image."""
    try:
        from PIL import Image
        im = Image.open(BytesIO(data))
        if im.size[0] * im.size[1] > _MAX_PIXELS:   # refuse decompression bombs
            return None
        im.load()
        resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
        px = list(im.convert("L").resize((_PH_SIZE, _PH_SIZE), resample).tobytes())   # one byte per pixel (works in every Pillow version)
        rows = [px[i * _PH_SIZE:(i + 1) * _PH_SIZE] for i in range(_PH_SIZE)]
        tmp = [[sum(r[x] * _PH_COS[u][x] for x in range(_PH_SIZE)) for u in range(8)] for r in rows]       # 32 x 8
        dct = [[sum(tmp[y][u] * _PH_COS[v][y] for y in range(_PH_SIZE)) for u in range(8)] for v in range(8)]  # 8 x 8
        vals = [dct[v][u] for v in range(8) for u in range(8)]
        median = sorted(vals[1:])[len(vals[1:]) // 2]  # ignore the DC (average brightness) term
        return f"{int(''.join('1' if x > median else '0' for x in vals), 2):016x}"
    except Exception:
        return None


def phash_available() -> bool:
    """False when Pillow is not installed: the reused-photo check would then be silently off, so /health reports it."""
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False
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
    """Sum of every amount the customer approved (or the rules auto-approved) in this visit.
    approved_amount_inr is only ever set on approval, so it stays counted after completion, extra approvals included."""
    rows = db.scalars(select(Finding).where(Finding.visit_id == visit_id,
                                            Finding.approved_amount_inr.is_not(None))).all()
    return sum(r.approved_amount_inr for r in rows)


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
from .models import (AuditEntry, Completion, ConsentProfile, Decision, Evidence, Finding, Notification,
                     VerificationRecord, Visit)
from .policy import (Category, CustomerDecision, FindingInput, Outcome, Profile,
                     decision_effects, evaluate)
from .verification import (PHASH_DUPLICATE_MAX_DISTANCE, ApprovedRepair, CompletionSubmission, VStatus,
                           hamming_hex, verify_completion)

DEMO_MODE = os.getenv("DEMO_MODE", "1") == "1"

STATUS_MAP = {Outcome.AUTO_APPROVE: "AUTO_APPROVED",
              Outcome.ASK_CUSTOMER: "PENDING_APPROVAL",
              Outcome.BLOCK_NEEDS_PHOTOS: "BLOCKED_NEEDS_PHOTOS"}

# Completion stage: a finding can be (re)submitted for completion from these statuses.
COMPLETABLE = ("AUTO_APPROVED", "APPROVED", "COMPLETION_INCOMPLETE", "COMPLETION_REVIEW",
               "ADDITIONAL_APPROVAL_PENDING", "EXTRA_DECLINED")
STATUS_FOR_VERIFICATION = {VStatus.COMPLETE: "DOCUMENTED", VStatus.REVIEW: "COMPLETION_REVIEW",
                           VStatus.ADDITIONAL: "ADDITIONAL_APPROVAL_PENDING", VStatus.INCOMPLETE: "COMPLETION_INCOMPLETE"}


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


class CompletionBody(BaseModel):
    component_code: Optional[str] = Field(default=None, max_length=40)   # defaults to the approved component
    actual_cost_inr: int = Field(gt=0)
    part_manufacturer: Optional[str] = Field(default=None, max_length=80)
    part_number: Optional[str] = Field(default=None, max_length=40)
    technician_confirmed: bool = False


class ExtraDecisionBody(BaseModel):
    decision: Literal["APPROVE", "DECLINE"]
    note: Optional[str] = Field(default=None, max_length=500)


class AdvisorReplyBody(BaseModel):
    message: str = Field(min_length=1, max_length=500)
    reopen: bool = False  # only for a declined safety repair: let the customer decide again


def verification_dict(v: Optional[VerificationRecord]) -> Optional[dict]:
    if not v:
        return None
    return {"id": v.id, "status": v.status, "reasons": v.reasons, "checks": v.checks,
            "extra_authorization_inr": v.extra_authorization_inr, "created_at": v.created_at}


def latest_verification(db: Session, finding_id: int) -> Optional[VerificationRecord]:
    return db.scalars(select(VerificationRecord).where(VerificationRecord.finding_id == finding_id)
                      .order_by(VerificationRecord.id.desc()).limit(1)).first()


def finding_dict(f: Finding, verification: Optional[dict] = None) -> dict:
    return {"verification": verification, "id": f.id, "repair_id": f.repair_id, "visit_id": f.visit_id,
            "component_code": f.component_code, "title": f.title,
            "technician_note": f.technician_note, "category": f.category,
            "is_replacement": f.is_replacement, "estimated_cost_inr": f.estimated_cost_inr,
            "photo_count": f.photo_count, "status": f.status,
            "policy_outcome": f.policy_outcome, "policy_reason": f.policy_reason,
            "approved_amount_inr": f.approved_amount_inr, "explanation": f.explanation,
            "created_at": f.created_at}


def evidence_dict(e: Evidence, extra: Optional[dict] = None) -> dict:
    d = {"id": e.id, "finding_id": e.finding_id, "stage": e.stage, "kind": e.kind,
         "filename": e.filename, "sha256": e.sha256, "phash": e.phash, "uploaded_at": e.uploaded_at,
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
    return {"status": "ok", "demo_mode": DEMO_MODE, "llm_configured": get_llm() is not None,
            "image_hashing": ev.phash_available()}


@app.post("/demo/reset")
def demo_reset():
    return {"visit_id": services.reset_and_seed(), "status": "reset"}


@app.get("/visits/{visit_id}")
def get_visit(visit_id: str, db: Session = Depends(get_db)):
    v = get_visit_or_404(db, visit_id)
    return {"id": v.id, "customer_name": v.customer_name, "vehicle": v.vehicle,
            "profile": profile_dict(v.profile),
            "running_total_inr": services.running_total(db, visit_id),
            "findings": [finding_dict(f, verification_dict(latest_verification(db, f.id))) for f in v.findings]}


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
    allowed_status = {"finding": ("DRAFT", "BLOCKED_NEEDS_PHOTOS"), "completion": COMPLETABLE}[stage]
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

    phash = ev.compute_phash(data) if family == "image" else None
    # near-duplicate flag: a very similar image already exists (this or another finding)
    similar = []
    if phash:
        for other in db.scalars(select(Evidence).where(Evidence.phash.is_not(None))).all():
            d = hamming_hex(phash, other.phash)
            if d <= PHASH_DUPLICATE_MAX_DISTANCE:
                of = db.get(Finding, other.finding_id)
                similar.append({"evidence_id": other.id, "repair_id": of.repair_id if of else None,
                                "stage": other.stage, "distance": d, "same_finding": other.finding_id == f.id})
    row = Evidence(finding_id=f.id, stage=stage, kind=kind, filename=ev.safe_filename(file.filename), sha256=sha, phash=phash)
    db.add(row)
    db.flush()
    path = ev.storage_path(f.id, row.id, row.filename)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as out:
        out.write(data)
    f.photo_count = photo_count(db, f.id)
    services.append_audit(db, f.visit_id, "EVIDENCE_ADDED",
                          {"repair_id": f.repair_id, "evidence_id": row.id, "stage": stage, "kind": kind,
                           "filename": row.filename, "sha256": sha, "phash": phash})
    db.commit()
    return evidence_dict(row, {"exact_duplicate_of": duplicates, "similar_images": similar})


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


def run_verification(db: Session, f: Finding, comp: Completion) -> VerificationRecord:
    """Runs the deterministic Proof-of-Repair rules for the latest completion submission and records the result.
    It checks DOCUMENTATION against what the customer approved. It never certifies the repair."""
    comp_evidence = db.scalars(select(Evidence).where(Evidence.finding_id == f.id, Evidence.stage == "completion")).all()
    earlier = db.scalars(select(Evidence).where(~((Evidence.finding_id == f.id) & (Evidence.stage == "completion")))).all()
    approved = ApprovedRepair(f.component_code, Category(f.category), f.is_replacement, f.approved_amount_inr)
    sub = CompletionSubmission(
        component_code=comp.component_code, actual_cost_inr=comp.actual_cost_inr,
        technician_confirmed=comp.technician_confirmed, evidence_kinds=frozenset(e.kind for e in comp_evidence),
        part_number=comp.part_number, part_manufacturer=comp.part_manufacturer,
        new_image_hashes=tuple(e.phash for e in comp_evidence if e.phash),
        prior_image_hashes=tuple(e.phash for e in earlier if e.phash))
    out = verify_completion(approved, sub)
    rec = VerificationRecord(finding_id=f.id, status=out.status.value, reasons=out.reasons, checks=out.checks,
                             extra_authorization_inr=out.extra_authorization_inr)
    db.add(rec)
    db.flush()
    f.status = STATUS_FOR_VERIFICATION[out.status]
    services.append_audit(db, f.visit_id, "VERIFICATION_RESULT",
                          {"repair_id": f.repair_id, "status": out.status.value, "reasons": len(out.reasons),
                           "extra_authorization_inr": out.extra_authorization_inr})
    if out.status == VStatus.COMPLETE:
        services.notify(db, f.visit_id, "customer",
                        f"{f.title}: Documentation Complete. The documents match what you approved. This is a documentation check, not an inspection of the work.")
    elif out.status == VStatus.INCOMPLETE:
        services.notify(db, f.visit_id, "technician", f"{f.repair_id} completion is incomplete: " + " ".join(out.reasons))
    elif out.status == VStatus.REVIEW:
        services.notify(db, f.visit_id, "advisor", f"{f.repair_id} needs review: " + " ".join(out.reasons))
        services.notify(db, f.visit_id, "technician", f"{f.repair_id} needs review: " + " ".join(out.reasons))
    else:
        services.append_audit(db, f.visit_id, "EXTRA_APPROVAL_REQUESTED",
                              {"repair_id": f.repair_id, "extra_authorization_inr": out.extra_authorization_inr})
        what = f"an extra \u20b9{out.extra_authorization_inr}" if out.extra_authorization_inr else "a change to the approved work"
        services.notify(db, f.visit_id, "customer",
                        f"Your approval is needed for {what} on {f.title}. It is not approved unless you approve it.")
    return rec


@app.post("/findings/{finding_id}/completion")
def submit_completion(finding_id: int, body: CompletionBody, db: Session = Depends(get_db)):
    """Technician submits completion details. Completion photos are uploaded first (stage 'completion')."""
    f = db.get(Finding, finding_id)
    if not f:
        raise HTTPException(404, "finding not found")
    if f.status not in COMPLETABLE:
        raise HTTPException(409, f"finding is {f.status}; completion can only be submitted for approved work")
    comp = Completion(finding_id=f.id, component_code=body.component_code or f.component_code,
                      actual_cost_inr=body.actual_cost_inr, part_manufacturer=(body.part_manufacturer or "").strip() or None,
                      part_number=(body.part_number or "").strip() or None, technician_confirmed=body.technician_confirmed)
    db.add(comp)
    db.flush()
    services.append_audit(db, f.visit_id, "COMPLETION_SUBMITTED",
                          {"repair_id": f.repair_id, "component_code": comp.component_code,
                           "actual_cost_inr": comp.actual_cost_inr, "part_number": comp.part_number,
                           "technician_confirmed": comp.technician_confirmed})
    rec = run_verification(db, f, comp)
    db.commit()
    return {"finding": finding_dict(f, verification_dict(rec)), "verification": verification_dict(rec),
            "completion": {"id": comp.id, "actual_cost_inr": comp.actual_cost_inr, "component_code": comp.component_code,
                           "part_manufacturer": comp.part_manufacturer, "part_number": comp.part_number,
                           "technician_confirmed": comp.technician_confirmed, "submitted_at": comp.submitted_at}}


@app.get("/findings/{finding_id}/completion")
def get_completion(finding_id: int, db: Session = Depends(get_db)):
    f = db.get(Finding, finding_id)
    if not f:
        raise HTTPException(404, "finding not found")
    comp = db.scalars(select(Completion).where(Completion.finding_id == f.id).order_by(Completion.id.desc()).limit(1)).first()
    ev_rows = db.scalars(select(Evidence).where(Evidence.finding_id == f.id, Evidence.stage == "completion").order_by(Evidence.id)).all()
    return {"finding_id": f.id, "repair_id": f.repair_id, "status": f.status,
            "approved_amount_inr": f.approved_amount_inr,
            "completion": None if not comp else {
                "id": comp.id, "actual_cost_inr": comp.actual_cost_inr, "component_code": comp.component_code,
                "part_manufacturer": comp.part_manufacturer, "part_number": comp.part_number,
                "technician_confirmed": comp.technician_confirmed, "submitted_at": comp.submitted_at},
            "verification": verification_dict(latest_verification(db, f.id)),
            "evidence": [evidence_dict(e) for e in ev_rows]}


@app.post("/findings/{finding_id}/extra-decision")
def extra_decision(finding_id: int, body: ExtraDecisionBody, db: Session = Depends(get_db)):
    """Customer approves or declines the extra amount / changed scope found at completion."""
    f = db.get(Finding, finding_id)
    if not f:
        raise HTTPException(404, "finding not found")
    if f.status != "ADDITIONAL_APPROVAL_PENDING":
        raise HTTPException(409, f"finding is {f.status}; there is no extra approval waiting")
    rec = latest_verification(db, f.id)
    comp = db.scalars(select(Completion).where(Completion.finding_id == f.id).order_by(Completion.id.desc()).limit(1)).first()
    extra = rec.extra_authorization_inr if rec else 0
    db.add(Decision(finding_id=f.id, actor="customer", decision="EXTRA_" + body.decision, amount_inr=extra or None, note=body.note))
    services.append_audit(db, f.visit_id, "EXTRA_DECISION",
                          {"repair_id": f.repair_id, "decision": body.decision, "extra_authorization_inr": extra})
    if body.decision == "APPROVE":
        if extra:
            f.approved_amount_inr = (f.approved_amount_inr or 0) + extra
        if comp and comp.component_code != f.component_code:
            services.append_audit(db, f.visit_id, "SCOPE_CHANGE_APPROVED",
                                  {"repair_id": f.repair_id, "from": f.component_code, "to": comp.component_code})
            f.component_code = comp.component_code
        services.notify(db, f.visit_id, "customer", f"You approved the extra on {f.title}. The decision is recorded.")
        rec = run_verification(db, f, comp)      # re-check the documents against the new approval
    else:
        f.status = "EXTRA_DECLINED"
        services.notify(db, f.visit_id, "customer", f"You declined the extra on {f.title}. The dealership has been told.")
        services.notify(db, f.visit_id, "advisor", f"Customer declined the extra \u20b9{extra} on {f.repair_id} ({f.title}). Please follow up.")
        services.notify(db, f.visit_id, "technician", f"Customer declined the extra on {f.repair_id}. Correct the final cost and submit again.")
    db.commit()
    return {"finding": finding_dict(f, verification_dict(latest_verification(db, f.id))),
            "verification": verification_dict(latest_verification(db, f.id))}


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

### `backend/tests/imaging.py`

```python
"""Helpers that create realistic test images (random shapes) and altered copies of them."""
import random
from io import BytesIO

from PIL import Image, ImageDraw, ImageEnhance


def make_image(seed: int, size=(320, 240)) -> Image.Image:
    r = random.Random(seed)
    im = Image.new("RGB", size, (r.randint(40, 200),) * 3)
    d = ImageDraw.Draw(im)
    for _ in range(25):
        x0, y0 = r.randint(0, size[0] - 40), r.randint(0, size[1] - 40)
        d.rectangle([x0, y0, x0 + r.randint(20, 140), y0 + r.randint(20, 110)], fill=tuple(r.randint(0, 255) for _ in range(3)))
    for _ in range(8):
        x0, y0 = r.randint(0, size[0] - 80), r.randint(0, size[1] - 80)
        d.ellipse([x0, y0, x0 + r.randint(30, 80), y0 + r.randint(30, 80)], outline=tuple(r.randint(0, 255) for _ in range(3)), width=4)
    return im


def to_bytes(im: Image.Image, fmt="PNG", **kw) -> bytes:
    out = BytesIO()
    im.save(out, fmt, **kw)
    return out.getvalue()


def photo(seed: int) -> bytes:
    return to_bytes(make_image(seed))


def resized(seed: int, factor=0.5) -> bytes:
    im = make_image(seed)
    return to_bytes(im.resize((int(im.width * factor), int(im.height * factor))))


def jpeg(seed: int, quality=60) -> bytes:
    return to_bytes(make_image(seed), "JPEG", quality=quality)


def brighter(seed: int) -> bytes:
    return to_bytes(ImageEnhance.Brightness(make_image(seed)).enhance(1.2))
```

### `backend/tests/test_phash.py`

```python
"""Perceptual hash: reused, resized or re-saved copies are close; different photos are far apart."""
from app.evidence import compute_phash
from app.verification import PHASH_DUPLICATE_MAX_DISTANCE, hamming_hex

from .imaging import brighter, jpeg, photo, resized


def dist(a: bytes, b: bytes) -> int:
    return hamming_hex(compute_phash(a), compute_phash(b))


def test_hash_has_16_hex_characters():
    h = compute_phash(photo(1))
    assert len(h) == 16 and int(h, 16) >= 0


def test_identical_image_has_distance_zero():
    assert dist(photo(1), photo(1)) == 0


def test_resized_resaved_and_brightened_copies_are_within_the_duplicate_threshold():
    for copy in (resized(1, 0.5), resized(1, 0.25), jpeg(1, 70), jpeg(1, 40), brighter(1)):
        assert dist(photo(1), copy) <= PHASH_DUPLICATE_MAX_DISTANCE


def test_different_photos_are_far_apart():
    distances = [dist(photo(1), photo(s)) for s in range(2, 14)]
    assert min(distances) > PHASH_DUPLICATE_MAX_DISTANCE + 8        # clear gap, not a borderline call


def test_not_an_image_or_broken_image_gives_none():
    assert compute_phash(b"hello world") is None
    assert compute_phash(b"\x89PNG\r\n\x1a\n" + b"junk" * 20) is None
    assert compute_phash(b"") is None
```

### `backend/tests/test_api_completion.py`

```python
"""Day 4 acceptance tests 7, 8, 9 at API level, with real uploaded images: completion proof, verification,
extra approval, reused / resized photos, and the audit trail."""
from .imaging import brighter, jpeg, photo, resized

V = "/visits/V-1001"
BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800)
AIR = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
           technician_note="Cabin air filter is dirty.", category="routine", is_replacement=True, estimated_cost_inr=400)
GOOD = dict(actual_cost_inr=1800, part_manufacturer="Brand X", part_number="ABC123", technician_confirmed=True)


def upload(client, fid, data, stage, kind, name="p.png"):
    r = client.post(f"/findings/{fid}/evidence", data={"stage": stage, "kind": kind}, files={"file": (name, data, "application/octet-stream")})
    assert r.status_code == 201, r.text
    return r.json()


def approved(client, body=BRAKES, seed=1):
    """A finding with a real 'before' photo, approved by the customer (or auto-approved)."""
    d = client.post(f"{V}/findings", json={**body, "submit": False}).json()
    upload(client, d["id"], photo(seed), "finding", "finding_photo")
    f = client.post(f"/findings/{d['id']}/submit").json()
    if f["status"] == "PENDING_APPROVAL":
        f = client.post(f"/findings/{d['id']}/decision", json={"decision": "APPROVE"}).json()["finding"]
    assert f["status"] in ("APPROVED", "AUTO_APPROVED"), f
    return f


def complete(client, fid, **body):
    return client.post(f"/findings/{fid}/completion", json={**GOOD, **body})


def status_of(client, fid):
    return next(f for f in client.get(V).json()["findings"] if f["id"] == fid)["status"]


def notes(client, aud):
    return [n["message"] for n in client.get(f"{V}/notifications", params={"audience": aud}).json()]


# ---- test 7: missing mandatory evidence ----
def test_07_missing_after_photo_is_incomplete_submission(client):
    f = approved(client)
    r = complete(client, f["id"])
    assert r.status_code == 200
    v = r.json()["verification"]
    assert v["status"] == "Incomplete Submission" and not v["checks"]["evidence_complete"]
    assert any("after_photo" in x for x in v["reasons"])
    assert status_of(client, f["id"]) == "COMPLETION_INCOMPLETE"
    assert any("incomplete" in m for m in notes(client, "technician"))


def test_07b_adding_the_after_photo_and_resubmitting_completes_the_documentation(client):
    f = approved(client)
    complete(client, f["id"])
    upload(client, f["id"], photo(2), "completion", "after_photo")
    v = complete(client, f["id"]).json()["verification"]
    assert v["status"] == "Documentation Complete" and all(v["checks"].values())
    assert status_of(client, f["id"]) == "DOCUMENTED"
    assert any("not an inspection" in m for m in notes(client, "customer"))


def test_part_details_and_confirmation_are_mandatory(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    assert complete(client, f["id"], part_number="").json()["verification"]["status"] == "Incomplete Submission"
    assert complete(client, f["id"], technician_confirmed=False).json()["verification"]["status"] == "Incomplete Submission"


# ---- test 8: cost overrun needs fresh authorization ----
def test_08_cost_2100_vs_1800_requires_extra_approval_of_300(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    v = complete(client, f["id"], actual_cost_inr=2100).json()["verification"]
    assert v["status"] == "Additional Approval Required" and v["extra_authorization_inr"] == 300
    assert status_of(client, f["id"]) == "ADDITIONAL_APPROVAL_PENDING"
    assert any("₹300" in m and "not approved unless you approve" in m for m in notes(client, "customer"))
    assert client.get(V).json()["running_total_inr"] == 1800            # the extra is NOT counted until approved


def test_08b_customer_approves_the_extra_and_documentation_completes(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"], actual_cost_inr=2100)
    r = client.post(f"/findings/{f['id']}/extra-decision", json={"decision": "APPROVE"}).json()
    assert r["verification"]["status"] == "Documentation Complete"
    assert r["finding"]["approved_amount_inr"] == 2100 and r["finding"]["status"] == "DOCUMENTED"
    assert client.get(V).json()["running_total_inr"] == 2100
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert "EXTRA_APPROVAL_REQUESTED" in events and "EXTRA_DECISION" in events
    assert client.get(f"{V}/audit/verify").json()["ok"] is True


def test_08c_declined_extra_alerts_advisor_and_technician_can_correct_the_bill(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"], actual_cost_inr=2100)
    client.post(f"/findings/{f['id']}/extra-decision", json={"decision": "DECLINE", "note": "Too much"})
    assert status_of(client, f["id"]) == "EXTRA_DECLINED"
    assert any("declined the extra" in m for m in notes(client, "advisor"))
    assert client.get(V).json()["running_total_inr"] == 1800
    v = complete(client, f["id"], actual_cost_inr=1800).json()["verification"]       # corrected bill
    assert v["status"] == "Documentation Complete" and status_of(client, f["id"]) == "DOCUMENTED"


def test_lower_final_cost_is_fine(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    assert complete(client, f["id"], actual_cost_inr=1500).json()["verification"]["status"] == "Documentation Complete"


def test_changed_scope_needs_approval_and_approval_updates_the_record(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    v = complete(client, f["id"], component_code="BRAKE_ROTOR_FRONT", part_number="BP-1001").json()["verification"]
    assert v["status"] == "Additional Approval Required" and not v["checks"]["repair_matches"] and v["extra_authorization_inr"] == 0
    assert "a change to the approved work" in " ".join(notes(client, "customer"))
    client.post(f"/findings/{f['id']}/extra-decision", json={"decision": "APPROVE"})
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert "SCOPE_CHANGE_APPROVED" in events


# ---- test 9: reused, resized or re-saved photos ----
def test_09_reusing_the_before_photo_as_the_after_photo_needs_review(client):
    f = approved(client, seed=1)
    upload(client, f["id"], photo(1), "completion", "after_photo")                  # same image as the BEFORE photo
    v = complete(client, f["id"]).json()["verification"]
    assert v["status"] == "Review Required" and not v["checks"]["no_duplicate_images"]
    assert status_of(client, f["id"]) == "COMPLETION_REVIEW"
    assert any("needs review" in m for m in notes(client, "advisor"))


def test_09b_resized_and_resaved_copies_are_caught_too(client):
    for make_copy in (lambda: resized(1, 0.5), lambda: jpeg(1, 60), lambda: brighter(1)):
        client.post("/demo/reset")
        f = approved(client, seed=1)
        e = upload(client, f["id"], make_copy(), "completion", "after_photo")
        assert e["similar_images"] and e["similar_images"][0]["same_finding"]      # flagged already at upload
        assert complete(client, f["id"]).json()["verification"]["status"] == "Review Required"


def test_09c_a_photo_reused_from_another_repair_is_caught(client):
    brakes = approved(client, seed=1)
    air = approved(client, AIR, seed=5)
    upload(client, air["id"], photo(1), "completion", "after_photo")                # brake photo used for the filter job
    v = complete(client, air["id"], actual_cost_inr=400, part_number="CAF-200").json()["verification"]
    assert v["status"] == "Review Required"


def test_09d_a_genuinely_different_photo_passes(client):
    f = approved(client, seed=1)
    e = upload(client, f["id"], photo(2), "completion", "after_photo")
    assert e["similar_images"] == [] and e["phash"]
    assert complete(client, f["id"]).json()["verification"]["status"] == "Documentation Complete"


def test_unknown_part_number_needs_review(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    assert complete(client, f["id"], part_number="ZZZ999").json()["verification"]["status"] == "Review Required"


# ---- rules, guards and records ----
def test_incomplete_outranks_other_problems_but_every_reason_is_listed(client):
    f = approved(client)
    v = complete(client, f["id"], actual_cost_inr=2100, part_number="ZZZ999").json()["verification"]
    assert v["status"] == "Incomplete Submission" and v["extra_authorization_inr"] == 300
    assert len(v["reasons"]) >= 3


def test_completion_guards(client):
    d = client.post(f"{V}/findings", json={**BRAKES, "submit": False}).json()
    assert complete(client, d["id"]).status_code == 409                              # draft: nothing approved yet
    assert complete(client, 99999).status_code == 404
    f = approved(client)
    assert client.post(f"/findings/{f['id']}/completion", json={**GOOD, "actual_cost_inr": 0}).status_code == 422
    assert client.post(f"/findings/{f['id']}/extra-decision", json={"decision": "APPROVE"}).status_code == 409
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"])
    assert complete(client, f["id"]).status_code == 409                              # DOCUMENTED is final


def test_completion_photos_can_be_added_while_waiting_for_corrections(client):
    f = approved(client)
    complete(client, f["id"])                                                         # incomplete
    r = client.post(f"/findings/{f['id']}/evidence", data={"stage": "completion", "kind": "after_photo"},
                    files={"file": ("a.png", photo(3), "application/octet-stream")})
    assert r.status_code == 201


def test_visit_payload_and_completion_endpoint_show_the_verification(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"], actual_cost_inr=2100)
    row = next(x for x in client.get(V).json()["findings"] if x["id"] == f["id"])
    assert row["verification"]["status"] == "Additional Approval Required"
    c = client.get(f"/findings/{f['id']}/completion").json()
    assert c["completion"]["actual_cost_inr"] == 2100 and c["approved_amount_inr"] == 1800
    assert [e["kind"] for e in c["evidence"]] == ["after_photo"]
    assert client.get("/findings/99999/completion").status_code == 404


def test_approved_amount_stays_counted_after_documentation_and_audit_chain_is_intact(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"])
    assert client.get(V).json()["running_total_inr"] == 1800
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert events.count("COMPLETION_SUBMITTED") == 1 and "VERIFICATION_RESULT" in events
    assert client.get(f"{V}/audit/verify").json()["ok"] is True
    client.post("/demo/tamper/V-1001", params={"seq": len(events)})
    assert client.get(f"{V}/audit/verify").json()["ok"] is False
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
    h = client.get("/health").json()
    assert h["llm_configured"] is False
    assert h["image_hashing"] is True      # Pillow is installed, so the reused-photo check is on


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

### `scripts/verify_day1.py`

```python
"""Day 1 verification. Run from the repo root:  python scripts/verify_day1.py
Starts the API on a temporary database, exercises the core flow over real HTTP, and prints PASS/FAIL.
Needs: Python 3.10+, backend dependencies installed (pip install -r backend/requirements.txt)."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import urllib.error

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # the rupee sign breaks cp1252 pipes on Windows

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
PORT = 8765
BASE = f"http://127.0.0.1:{PORT}"
results = []


def check(name, ok, detail=""):
    results.append((name, ok, detail))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""))


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        return e.code, None


def main():
    check("Python 3.10 or newer", sys.version_info >= (3, 10), sys.version.split()[0])

    # 1. unit + API tests
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], cwd=BACKEND,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    last = (p.stdout.strip().splitlines() or [""])[-1]
    check("pytest suite is green", p.returncode == 0, last)
    print("      " + last)

    # 2. real server
    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/verify.db", "DEMO_MODE": "1"}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)],
                              cwd=BACKEND, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        up = False
        for _ in range(40):
            try:
                if call("GET", "/health")[0] == 200:
                    up = True
                    break
            except Exception:
                time.sleep(0.25)
        check("API starts and /health answers", up)
        if not up:
            return

        call("POST", "/demo/reset")
        air = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
                   technician_note="Cabin air filter is dirty.", category="routine",
                   is_replacement=True, estimated_cost_inr=400, photo_count=1)
        brakes = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
                      technician_note="Front brake pads worn below service limit.", category="safety",
                      is_replacement=True, estimated_cost_inr=1800, photo_count=2)

        s, f1 = call("POST", "/visits/V-1001/findings", air)
        check("Routine ₹400 is auto-approved", s == 201 and f1["status"] == "AUTO_APPROVED")
        s, f2 = call("POST", "/visits/V-1001/findings", brakes)
        check("Safety ₹1,800 is sent to the customer", s == 201 and f2["status"] == "PENDING_APPROVAL")
        s, f3 = call("POST", "/visits/V-1001/findings", {**air, "photo_count": 0, "title": "No photo"})
        check("Replacement without photo is blocked", s == 201 and f3["status"] == "BLOCKED_NEEDS_PHOTOS")
        s, r = call("POST", f"/findings/{f2['id']}/decision", {"decision": "DECLINE"})
        check("Declining a safety repair escalates to an advisor", s == 200 and r["escalated_to_advisor"])
        s, notes = call("GET", "/visits/V-1001/notifications?audience=advisor")
        check("Advisor notification exists", s == 200 and len(notes) >= 1)
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Audit chain verifies before tampering", s == 200 and v["ok"] is True)
        call("POST", "/demo/tamper/V-1001?seq=3")
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Tampering is detected at the exact entry", s == 200 and v["ok"] is False and v["first_bad_seq"] == 3)
        call("POST", "/demo/reset")
        s, v = call("GET", "/visits/V-1001")
        check("Reset restores the clean demo state", s == 200 and v["findings"] == [] and v["running_total_inr"] == 0)
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Audit chain verifies after reset", s == 200 and v["ok"] is True)
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
        shutil.rmtree(tmp, ignore_errors=True)

    # 3. frontend build (only if Node is installed and dependencies are installed)
    fe = os.path.join(ROOT, "frontend")
    npm = shutil.which("npm")
    if npm and os.path.isdir(os.path.join(fe, "node_modules")):
        b = subprocess.run([npm, "run", "build"], cwd=fe, capture_output=True, text=True, encoding="utf-8", errors="replace", shell=(os.name == "nt"))
        check("Frontend builds", b.returncode == 0, b.stderr[-200:])
    else:
        print("SKIP  Frontend build (run `npm install` in frontend/ first, then re-run this script)")


if __name__ == "__main__":
    main()
    failed = [r for r in results if not r[1]]
    print("\n" + ("ALL CHECKS PASSED. Day 1 gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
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

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # the rupee sign breaks cp1252 pipes on Windows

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
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], cwd=BACKEND, capture_output=True, text=True, encoding="utf-8", errors="replace")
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
        b = subprocess.run([npm, "run", "build"], cwd=fe, capture_output=True, text=True, encoding="utf-8", errors="replace", shell=(os.name == "nt"))
        check("Frontend builds", b.returncode == 0, b.stderr[-200:])
    else:
        print("SKIP  Frontend build (run `npm install` in frontend/ first)")


if __name__ == "__main__":
    main()
    failed = [r for r in results if not r[1]]
    print("\n" + ("ALL CHECKS PASSED. Day 2 backend gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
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

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # the rupee sign breaks cp1252 pipes on Windows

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
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], cwd=BACKEND, capture_output=True, text=True, encoding="utf-8", errors="replace")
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
        b = subprocess.run([npm, "run", "build"], cwd=fe, capture_output=True, text=True, encoding="utf-8", errors="replace", shell=(os.name == "nt"))
        check("Frontend builds", b.returncode == 0, b.stderr[-200:])
    else:
        print("SKIP  Frontend build (run `npm install` in frontend/ first)")


if __name__ == "__main__":
    main()
    failed = [r for r in results if not r[1]]
    print("\n" + ("ALL CHECKS PASSED. Day 3 backend gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
```

### `scripts/verify_day4.py`

```python
"""Day 4 verification. Run from the repo root:  python scripts/verify_day4.py
Starts the API on a temporary database and walks the Proof-of-Repair flows over real HTTP with real generated images.
Needs Pillow (pip install -r backend/requirements.txt)."""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from io import BytesIO

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
PORT = 8768
BASE = f"http://127.0.0.1:{PORT}"
results = []


def check(name, ok, detail=""):
    results.append((name, ok))
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""))


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            return r.status, json.loads(r.read().decode() or "null")
    except urllib.error.HTTPError as e:
        return e.code, None


def upload(fid, data, stage, kind):
    b = uuid.uuid4().hex
    parts = [f'--{b}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode() for k, v in (("stage", stage), ("kind", kind))]
    parts.append(f'--{b}\r\nContent-Disposition: form-data; name="file"; filename="p.png"\r\nContent-Type: application/octet-stream\r\n\r\n'.encode() + data + b"\r\n")
    parts.append(f"--{b}--\r\n".encode())
    req = urllib.request.Request(f"{BASE}/findings/{fid}/evidence", data=b"".join(parts), method="POST",
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read().decode())


def make_image(seed):
    from PIL import Image, ImageDraw
    r = random.Random(seed)
    im = Image.new("RGB", (320, 240), (r.randint(40, 200),) * 3)
    d = ImageDraw.Draw(im)
    for _ in range(25):
        x0, y0 = r.randint(0, 280), r.randint(0, 200)
        d.rectangle([x0, y0, x0 + r.randint(20, 140), y0 + r.randint(20, 110)], fill=tuple(r.randint(0, 255) for _ in range(3)))
    return im


def png(seed, scale=1.0, fmt="PNG"):
    im = make_image(seed)
    if scale != 1.0:
        im = im.resize((int(im.width * scale), int(im.height * scale)))
    out = BytesIO()
    im.save(out, fmt, **({"quality": 60} if fmt == "JPEG" else {}))
    return out.getvalue()


BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800)
GOOD = dict(actual_cost_inr=1800, part_manufacturer="Brand X", part_number="ABC123", technician_confirmed=True)


def approved_brakes(seed=1):
    f = call("POST", "/visits/V-1001/findings", {**BRAKES, "submit": False})[1]
    upload(f["id"], png(seed), "finding", "finding_photo")
    call("POST", f"/findings/{f['id']}/submit")
    call("POST", f"/findings/{f['id']}/decision", {"decision": "APPROVE"})
    return f["id"]


def main():
    try:
        import PIL  # noqa: F401
    except ImportError:
        check("Pillow is installed", False, "run: pip install -r backend/requirements.txt")
        return
    p = subprocess.run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], cwd=BACKEND, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    last = (p.stdout.strip().splitlines() or [""])[-1]
    check("pytest suite is green", p.returncode == 0, last)
    print("      " + last)

    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/v4.db", "UPLOAD_DIR": f"{tmp}/uploads", "DEMO_MODE": "1",
           "LLM_PROVIDER": "", "LLM_API_KEY": "", "LLM_MODEL": "", "PYTHONUTF8": "1"}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)], cwd=BACKEND, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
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

        # test 7: missing after photo, then fixed
        call("POST", "/demo/reset")
        fid = approved_brakes()
        s, r = call("POST", f"/findings/{fid}/completion", GOOD)
        check("Test 7: no after photo -> Incomplete Submission", s == 200 and r["verification"]["status"] == "Incomplete Submission")
        upload(fid, png(2), "completion", "after_photo")
        s, r = call("POST", f"/findings/{fid}/completion", GOOD)
        check("Adding a different after photo -> Documentation Complete", r["verification"]["status"] == "Documentation Complete")

        # test 8: cost overrun
        call("POST", "/demo/reset")
        fid = approved_brakes()
        upload(fid, png(2), "completion", "after_photo")
        s, r = call("POST", f"/findings/{fid}/completion", {**GOOD, "actual_cost_inr": 2100})
        v = r["verification"]
        check("Test 8: final cost 2100 vs 1800 -> Additional Approval Required, extra 300",
              v["status"] == "Additional Approval Required" and v["extra_authorization_inr"] == 300)
        check("The extra 300 is NOT counted until the customer approves", call("GET", "/visits/V-1001")[1]["running_total_inr"] == 1800)
        s, r = call("POST", f"/findings/{fid}/extra-decision", {"decision": "APPROVE"})
        check("Customer approves the extra -> documentation completes at 2100",
              r["verification"]["status"] == "Documentation Complete" and r["finding"]["approved_amount_inr"] == 2100)

        # test 9: reused / resized / re-saved photos
        for label, make in (("the same photo", lambda: png(1)), ("a 50% resized copy", lambda: png(1, 0.5)),
                            ("a re-saved JPEG copy", lambda: png(1, 1.0, "JPEG"))):
            call("POST", "/demo/reset")
            fid = approved_brakes(seed=1)
            e = upload(fid, make(), "completion", "after_photo")
            s, r = call("POST", f"/findings/{fid}/completion", GOOD)
            check(f"Test 9: {label} reused as the after photo -> Review Required",
                  r["verification"]["status"] == "Review Required" and bool(e["similar_images"]))
        call("POST", "/demo/reset")
        fid = approved_brakes(seed=1)
        e = upload(fid, png(2), "completion", "after_photo")
        s, r = call("POST", f"/findings/{fid}/completion", GOOD)
        check("A genuinely different photo is not flagged", e["similar_images"] == [] and r["verification"]["status"] == "Documentation Complete")

        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Audit chain (evidence, completion, verification entries) verifies", s == 200 and v["ok"] is True)
        n = len(call("GET", "/visits/V-1001/audit")[1])
        call("POST", f"/demo/tamper/V-1001?seq={n}")
        s, v = call("GET", "/visits/V-1001/audit/verify")
        check("Tampering with the last entry is detected", s == 200 and v["ok"] is False and v["first_bad_seq"] == n)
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
        b = subprocess.run([npm, "run", "build"], cwd=fe, capture_output=True, text=True, encoding="utf-8", errors="replace", shell=(os.name == "nt"))
        check("Frontend builds", b.returncode == 0, b.stderr[-200:])
    else:
        print("SKIP  Frontend build (run `npm install` in frontend/ first)")


if __name__ == "__main__":
    main()
    failed = [r for r in results if not r[1]]
    print("\n" + ("ALL CHECKS PASSED. Day 4 backend gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
```

### `scripts/verify_all.py`

```python
"""REPAIRX full verification. Save as scripts/verify_all.py, then run from the repo root with the backend venv active:
    python scripts/verify_all.py
Runs: backend tests, the Day 1-3 HTTP checks, the frontend build, the frontend screen tests (against its OWN temporary
API and database, never yours), and a Git safety check (no secrets or junk tracked, nothing unpushed).
Exit code 0 = no FAIL (WARN and SKIP do not fail the run)."""
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
FRONTEND = os.path.join(ROOT, "frontend")
NPM = shutil.which("npm")
IS_WIN = os.name == "nt"
rows = []


def report(status, name, detail=""):
    rows.append(status)
    print(f"{status:<5} {name}" + (f"  ({detail})" if detail else ""))


def run(cmd, cwd, env=None, timeout=600):
    # Force UTF-8 for the child process and for reading its output. Without this, Windows pipes use cp1252,
    # which cannot print the rupee sign used in the check names, and the child crashes.
    child_env = {**(env if env is not None else os.environ), "PYTHONUTF8": "1", "PYTHONIOENCODING": "utf-8"}
    return subprocess.run(cmd, cwd=cwd, env=child_env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                          timeout=timeout, shell=IS_WIN and cmd[0] == NPM)


def last_line(text):
    lines = [l for l in (text or "").strip().splitlines() if l.strip()]
    return lines[-1] if lines else ""


def port_free(port):
    with socket.socket() as s:
        s.settimeout(0.5)
        return s.connect_ex(("127.0.0.1", port)) != 0


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


SECRET_PATTERNS = [
    (re.compile(r"LLM_API_KEY[ \t]*=[ \t]*(?!paste|your|<|x{3})\S{8,}"), "LLM_API_KEY with a value"),
    (re.compile(r"sk-ant-[A-Za-z0-9_-]{10,}"), "Anthropic-style key"),
    (re.compile(r"sk-[A-Za-z0-9]{24,}"), "OpenAI-style key"),
    (re.compile(r"AIza[0-9A-Za-z_-]{30,}"), "Google-style key"),
    (re.compile(r"postgresql(\+\w+)?://[^\s:@/]+:(?!YOUR_PASSWORD|PASSWORD|password|pw\b|repairx\b)[^\s@/]{4,}@"), "database URL with a password"),
]
JUNK = re.compile(r"(^|/)(\.env|node_modules|\.venv|uploads)(/|$)|\.db$|\.sqlite3?$|\.pem$")


def check_git():
    if not shutil.which("git") or git("rev-parse", "--is-inside-work-tree").returncode != 0:
        print("SKIP  Git checks (not a Git repository, or git not installed)")
        return
    tracked = git("ls-files").stdout.splitlines()
    junk = [f for f in tracked if JUNK.search(f) and not f.endswith(".env.example")]
    report("PASS" if not junk else "FAIL", "No secrets files or junk are tracked by Git", ", ".join(junk[:5]))
    hits = []
    for f in tracked:
        if f.endswith((".png", ".jpg", ".jpeg", ".webp", ".mp4", ".zip", ".lock")) or "package-lock" in f:
            continue
        try:
            text = open(os.path.join(ROOT, f), encoding="utf-8", errors="ignore").read()
        except OSError:
            continue
        for pat, label in SECRET_PATTERNS:
            if pat.search(text):
                hits.append(f"{f}: {label}")
    report("PASS" if not hits else "FAIL", "No API keys or database passwords inside tracked files", "; ".join(hits[:3]))
    dirty = git("status", "--porcelain").stdout.strip()
    report("PASS" if not dirty else "WARN", "Everything is committed", "uncommitted changes: run git add . and git commit" if dirty else "")
    sb = git("status", "-sb").stdout.splitlines()[0] if git("status", "-sb").stdout else ""
    if "..." not in sb:
        report("WARN", "Branch is pushed to GitHub", "no upstream: run git push -u origin <branch>")
    elif "ahead" in sb:
        report("WARN", "Branch is pushed to GitHub", "commits not pushed yet: run git push")
    else:
        report("PASS", "Branch is pushed to GitHub", sb)


def main():
    report("PASS" if sys.version_info >= (3, 10) else "FAIL", "Python 3.10 or newer", sys.version.split()[0])

    p = run([sys.executable, "-m", "pytest", "-q", "-W", "ignore"], BACKEND)
    report("PASS" if p.returncode == 0 else "FAIL", "Backend test suite", last_line(p.stdout))

    for day in (1, 2, 3, 4):
        script = os.path.join(ROOT, "scripts", f"verify_day{day}.py")
        if not os.path.exists(script):
            print(f"SKIP  Day {day} HTTP checks (scripts/verify_day{day}.py missing)")
            continue
        r = run([sys.executable, script], ROOT)
        ok = r.returncode == 0
        fails = [l for l in r.stdout.splitlines() if l.startswith("FAIL")]
        reason = "; ".join(fails[:3]) or last_line(r.stderr) or last_line(r.stdout)   # always show WHY it failed
        report("PASS" if ok else "FAIL", f"Day {day} HTTP checks", reason if not ok else "")

    if not NPM or not os.path.isdir(os.path.join(FRONTEND, "node_modules")):
        print("SKIP  Frontend build and tests (run `npm install` in frontend/ first)")
    else:
        b = run([NPM, "run", "build"], FRONTEND)
        report("PASS" if b.returncode == 0 else "FAIL", "Frontend build", last_line(b.stderr))
        if not port_free(8000):
            print("SKIP  Frontend screen tests: something is already using port 8000 (probably your running API).")
            print("      The tests reset the database, so they refuse to run against it. Stop your API and run this again.")
        else:
            tmp = tempfile.mkdtemp()
            env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/all.db", "UPLOAD_DIR": f"{tmp}/up", "DEMO_MODE": "1",
                   "LLM_PROVIDER": "", "LLM_API_KEY": "", "LLM_MODEL": ""}
            api = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", "8000"], cwd=BACKEND, env=env,
                                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                up = False
                for _ in range(40):
                    try:
                        urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=2)
                        up = True
                        break
                    except Exception:
                        time.sleep(0.25)
                if not up:
                    report("FAIL", "Temporary API for frontend tests started")
                else:
                    t = run([NPM, "test"], FRONTEND, env={**os.environ, "VITE_API_URL": "http://localhost:8000"})
                    out = (t.stdout or "") + "\n" + (t.stderr or "")
                    summary = [l.strip() for l in out.splitlines() if l.strip().startswith("Tests") and ("passed" in l or "failed" in l)]
                    why = [l.strip() for l in out.splitlines()
                           if l.strip().startswith(("×", "FAIL")) or "TestingLibraryElementError" in l or "AssertionError" in l or "ECONNREFUSED" in l]
                    detail = (summary[-1] if summary else last_line(out)) + ("  |  " + "  ;  ".join(why[:3]) if t.returncode != 0 and why else "")
                    report("PASS" if t.returncode == 0 else "FAIL", "Frontend screen tests", detail)
            finally:
                api.terminate()
                try:
                    api.wait(timeout=5)
                except Exception:
                    api.kill()
                shutil.rmtree(tmp, ignore_errors=True)

    check_git()


if __name__ == "__main__":
    main()
    fails, warns = rows.count("FAIL"), rows.count("WARN")
    print()
    if fails:
        print(f"{fails} CHECK(S) FAILED. Do not move on until these are fixed.")
    elif warns:
        print(f"No failures, but {warns} warning(s) above (usually: commit or push). Fix them, then run again.")
    else:
        print("ALL CHECKS PASSED. Safe to move to the next day.")
    sys.exit(1 if fails else 0)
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
  // Day 4: completion proof, verification result, extra approval
  submitCompletion: (findingId, body) => req(`/findings/${findingId}/completion`, { method: "POST", body: JSON.stringify(body) }),
  completion: (findingId) => req(`/findings/${findingId}/completion`),
  extraDecision: (findingId, decision, note) =>
    req(`/findings/${findingId}/extra-decision`, { method: "POST", body: JSON.stringify({ decision, note }) }),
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
        {health.data && (health.data.image_hashing
          ? <span className="muted"> · Reused-photo check: on</span>
          : <span className="bad"> · Reused-photo check: OFF (run pip install -r requirements.txt)</span>)}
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
.verif { border:1px solid var(--line); border-radius:10px; padding:10px 14px; margin:10px 0; background:#FAFAFB; }
.checks, .reasons { margin:6px 0; padding-left:0; list-style:none; font-size:14px; }
.checks li.yes { color:var(--ink); } .checks li.no { color:var(--accent-dark); font-weight:600; }
.reasons { padding-left:18px; list-style:disc; color:var(--accent-dark); }
.completion { border-top:1px dashed var(--line); margin-top:10px; padding-top:10px; }
.amounts { display:flex; gap:28px; flex-wrap:wrap; margin:8px 0; } .price.accent { color:var(--accent-dark); }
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
  DOCUMENTED: ["Documented", "dark"],
  COMPLETION_INCOMPLETE: ["Incomplete submission", "accent"],
  COMPLETION_REVIEW: ["Review required", "accent"],
  ADDITIONAL_APPROVAL_PENDING: ["Extra approval needed", "accent"],
  EXTRA_DECLINED: ["Extra declined", "grey"],
};

export default function StatusChip({ status }) {
  const [text, tone] = LABELS[status] || [status, "grey"];
  return <span className={`chip ${tone}`}>{text}</span>;
}
```

### `frontend/src/components/VerificationPanel.jsx`

```jsx
import React from "react";

const TONE = {
  "Documentation Complete": "dark",
  "Review Required": "accent",
  "Additional Approval Required": "accent",
  "Incomplete Submission": "grey",
};
const CHECKS = [
  ["repair_matches", "Completed work matches what was approved"],
  ["evidence_complete", "Required evidence submitted"],
  ["cost_matches", "Final cost within the approved amount"],
  ["part_documented", "Part details documented and valid"],
  ["no_duplicate_images", "No reused or near-identical images"],
];

// Shows the result of the documentation checks. It never says the repair itself was inspected or certified.
export default function VerificationPanel({ v }) {
  if (!v) return null;
  return (
    <div className="verif">
      <div className="row"><b>Proof of repair:</b> <span className={`chip ${TONE[v.status] || "grey"}`}>{v.status}</span></div>
      <ul className="checks">
        {CHECKS.map(([key, label]) => (
          <li key={key} className={v.checks[key] ? "yes" : "no"}><span aria-hidden="true">{v.checks[key] ? "✓" : "✗"}</span> {label}</li>
        ))}
      </ul>
      {v.reasons.length > 0 && <ul className="reasons">{v.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul>}
      <p className="muted small">Documentation check only. REPAIRX does not inspect the work or certify the repair or the vehicle.</p>
    </div>
  );
}
```

### `frontend/src/components/CompletionForm.jsx`

```jsx
import React, { useEffect, useState } from "react";
import { api } from "../api.js";
import VerificationPanel from "./VerificationPanel.jsx";

// Technician: submit proof that the approved work was done. Photos are uploaded first, then the details.
export default function CompletionForm({ f, onDone }) {
  const [cost, setCost] = useState(f.approved_amount_inr ?? f.estimated_cost_inr);
  const [maker, setMaker] = useState("");
  const [partNo, setPartNo] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [afterFile, setAfterFile] = useState(null);
  const [removedFile, setRemovedFile] = useState(null);
  const [existing, setExisting] = useState([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [result, setResult] = useState(null);

  useEffect(() => { api.completion(f.id).then((c) => setExisting(c.evidence)).catch(() => {}); }, [f.id, f.status]);
  const hasAfter = existing.some((e) => e.kind === "after_photo");

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError("");
    try {
      if (afterFile) await api.uploadEvidence(f.id, afterFile, "after_photo", "completion");
      if (removedFile) await api.uploadEvidence(f.id, removedFile, "removed_part_photo", "completion");
      const r = await api.submitCompletion(f.id, {
        actual_cost_inr: Number(cost), part_manufacturer: maker.trim() || null, part_number: partNo.trim() || null,
        technician_confirmed: confirmed,
      });
      setResult(r.verification);
      setAfterFile(null); setRemovedFile(null);
      e.target.reset();
      onDone && onDone();
    } catch (err) { setError(err.message); }
    setBusy(false);
  };

  return (
    <form className="completion form" onSubmit={submit}>
      <div className="eyebrow">SUBMIT COMPLETION PROOF</div>
      <p className="muted">{hasAfter ? `After photo already uploaded (${existing.filter((x) => x.kind === "after_photo").length}).` : "No after photo uploaded yet."}</p>
      <div className="row wrap">
        <label>Final cost (₹)<input type="number" min="1" value={cost} onChange={(e) => setCost(e.target.value)} required /></label>
        <label>Part manufacturer<input value={maker} onChange={(e) => setMaker(e.target.value)} placeholder="e.g. Brand X" /></label>
        <label>Part number<input value={partNo} onChange={(e) => setPartNo(e.target.value)} placeholder="e.g. ABC123" /></label>
      </div>
      <label>After photo (the finished work)<input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setAfterFile(e.target.files[0] || null)} /></label>
      <label>Removed old part photo (optional)<input type="file" accept="image/jpeg,image/png,image/webp" onChange={(e) => setRemovedFile(e.target.files[0] || null)} /></label>
      <label className="check"><input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} /> I confirm the approved work is complete</label>
      <div className="row"><button className="primary" disabled={busy}>{busy ? "Submitting..." : "Submit completion proof"}</button></div>
      {error && <p className="bad">Problem: {error}</p>}
      {result && <VerificationPanel v={result} />}
    </form>
  );
}
```

### `frontend/src/components/ExtraApprovalCard.jsx`

```jsx
import React, { useEffect, useState } from "react";
import { api, evidenceUrl } from "../api.js";

// The customer decides about an extra amount (or changed work) found at completion. Not approved unless approved here.
export default function ExtraApprovalCard({ f, onDecided }) {
  const [data, setData] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => { api.completion(f.id).then(setData).catch(() => {}); }, [f.id, f.status]);
  const extra = f.verification?.extra_authorization_inr || 0;
  const actual = data?.completion?.actual_cost_inr;

  const decide = async (decision) => {
    setBusy(true); setError("");
    try { await api.extraDecision(f.id, decision); onDecided(f, decision); }
    catch (e) { setError(e.message); }
    setBusy(false);
  };

  return (
    <div className="approval">
      <div className="row between"><div className="eyebrow">EXTRA APPROVAL NEEDED</div><span className="muted">{f.repair_id}</span></div>
      <h3>{f.title}</h3>
      {extra > 0 ? (
        <div className="amounts">
          <div><div className="label">YOU APPROVED</div><div className="price">₹{f.approved_amount_inr}</div></div>
          <div><div className="label">FINAL BILL</div><div className="price">₹{actual ?? "..."}</div></div>
          <div><div className="label">EXTRA TO APPROVE</div><div className="price accent">₹{extra}</div></div>
        </div>
      ) : (
        <p><b>The completed work differs from what you approved.</b></p>
      )}
      <p className="reason">The dealership cannot treat this as approved unless you approve it.</p>
      {f.verification?.reasons?.length > 0 && <ul className="reasons">{f.verification.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul>}
      {data?.evidence?.length > 0 && (
        <div className="thumbs">
          {data.evidence.map((e) => <a key={e.id} href={evidenceUrl(e.url)} target="_blank" rel="noreferrer"><img src={evidenceUrl(e.url)} alt={e.filename} /></a>)}
        </div>
      )}
      <div className="row wrap">
        <button className="primary" disabled={busy} onClick={() => decide("APPROVE")}>{extra > 0 ? `Approve extra ₹${extra}` : "Approve changed work"}</button>
        <button className="outline" disabled={busy} onClick={() => decide("DECLINE")}>Decline extra</button>
      </div>
      {error && <p className="bad">Problem: {error}</p>}
    </div>
  );
}
```

### `frontend/src/components/FindingsList.jsx`

```jsx
import React, { useState } from "react";
import { api, evidenceUrl } from "../api.js";
import StatusChip from "./StatusChip.jsx";
import VerificationPanel from "./VerificationPanel.jsx";
import CompletionForm from "./CompletionForm.jsx";

// the technician can submit completion proof from these statuses
const CAN_COMPLETE = ["AUTO_APPROVED", "APPROVED", "COMPLETION_INCOMPLETE", "EXTRA_DECLINED"];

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
      <VerificationPanel v={f.verification} />
      {role === "technician" && CAN_COMPLETE.includes(f.status) && <CompletionForm f={f} onDone={onChanged} />}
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

### `frontend/src/components/CustomerView.jsx`

```jsx
import React, { useState } from "react";
import ProfileCard from "./ProfileCard.jsx";
import ApprovalCard from "./ApprovalCard.jsx";
import ExtraApprovalCard from "./ExtraApprovalCard.jsx";
import FindingsList from "./FindingsList.jsx";
import NotificationFeed from "./NotificationFeed.jsx";

const WAITING = ["PENDING_APPROVAL", "CLARIFICATION_REQUESTED"];
const EXTRA = "ADDITIONAL_APPROVAL_PENDING";

export default function CustomerView({ visit, onChanged }) {
  const [flash, setFlash] = useState(null);
  const waiting = visit.findings.filter((f) => WAITING.includes(f.status));
  const extras = visit.findings.filter((f) => f.status === EXTRA);
  const rest = visit.findings.filter((f) => !WAITING.includes(f.status) && f.status !== EXTRA && f.status !== "DRAFT");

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
      {extras.length > 0 && (
        <section className="card">
          <div className="eyebrow">EXTRA APPROVAL NEEDED ({extras.length})</div>
          {extras.map((f) => (
            <ExtraApprovalCard key={f.id} f={f} onDecided={(g, d) => {
              setFlash({ id: g.id, text: d === "APPROVE" ? `${g.repair_id}: Extra approved. The documents are being re-checked.` : `${g.repair_id}: Extra declined. The dealership has been told.`, warn: false });
              onChanged();
            }} />
          ))}
        </section>
      )}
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
import VerificationPanel from "./VerificationPanel.jsx";

const needsAdvisor = (f) => f.status === "CLARIFICATION_REQUESTED" || (f.status === "DECLINED" && f.category === "safety");

export default function AdvisorView({ visit, onChanged }) {
  const attention = visit.findings.filter(needsAdvisor);
  const reviews = visit.findings.filter((f) => f.status === "COMPLETION_REVIEW" || f.status === "EXTRA_DECLINED");
  const rest = visit.findings.filter((f) => !needsAdvisor(f) && !reviews.includes(f) && f.status !== "DRAFT");
  return (
    <>
      <section className="card">
        <div className="eyebrow">NEEDS YOUR ATTENTION ({attention.length})</div>
        {attention.length === 0 && <p className="muted">No open questions or declined safety repairs.</p>}
        {attention.map((f) => <AttentionItem key={f.id} f={f} onChanged={onChanged} />)}
      </section>
      <section className="card">
        <div className="eyebrow">DOCUMENTATION REVIEW ({reviews.length})</div>
        {reviews.length === 0 && <p className="muted">No completion documents need review.</p>}
        {reviews.map((f) => (
          <div className="attention" key={f.id}>
            <div className="row between"><b>{f.repair_id} · {f.title}</b><StatusChip status={f.status} /></div>
            {f.status === "EXTRA_DECLINED" && <p><b>The customer declined the extra charge.</b> Please follow up. The technician can submit a corrected bill.</p>}
            <VerificationPanel v={f.verification} />
          </div>
        ))}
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

### `frontend/tests/completion.live.test.jsx`

```jsx
// @vitest-environment jsdom
import React from "react";
import { describe, it, expect, beforeEach } from "vitest";
import { render, screen, waitFor, cleanup, fireEvent } from "@testing-library/react";
import { api } from "../src/api.js";
import App from "../src/App.jsx";

const BASE = "http://localhost:8000";
const BRAKES = { component_code: "BRAKE_PAD_FRONT", title: "Replace front brake pads", technician_note: "Front brake pads worn below service limit.",
  category: "safety", is_replacement: true, estimated_cost_inr: 1800 };
const json = (path, method, body) => fetch(`${BASE}${path}`, { method, headers: { "Content-Type": "application/json" }, body: body && JSON.stringify(body) }).then((r) => r.json());

// jsdom's FormData cannot be sent by Node's fetch, so fixtures build the multipart body by hand.
async function rawUpload(findingId, stage, kind, salt) {
  const b = "----vitest" + Math.random().toString(16).slice(2);
  const payload = Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), Buffer.from(`photo-${salt}-`.repeat(8))]);
  const head = Buffer.from(`--${b}\r\nContent-Disposition: form-data; name="stage"\r\n\r\n${stage}\r\n--${b}\r\nContent-Disposition: form-data; name="kind"\r\n\r\n${kind}\r\n--${b}\r\nContent-Disposition: form-data; name="file"; filename="p.png"\r\nContent-Type: application/octet-stream\r\n\r\n`);
  const body = Buffer.concat([head, payload, Buffer.from(`\r\n--${b}--\r\n`)]);
  const r = await fetch(`${BASE}/findings/${findingId}/evidence`, { method: "POST", headers: { "Content-Type": `multipart/form-data; boundary=${b}` }, body });
  if (r.status !== 201) throw new Error(`upload failed ${r.status}`);
}
async function approvedBrakes() {
  const d = await json("/visits/V-1001/findings", "POST", { ...BRAKES, submit: false });
  await rawUpload(d.id, "finding", "finding_photo", "before");
  await json(`/findings/${d.id}/submit`, "POST");
  await json(`/findings/${d.id}/decision`, "POST", { decision: "APPROVE" });
  return d;
}
const GOOD = { actual_cost_inr: 1800, part_manufacturer: "Brand X", part_number: "ABC123", technician_confirmed: true };
const open = (role) => { window.history.replaceState({}, "", `/?role=${role}`); return render(<App />); };
const finding = async (id) => (await api.visit("V-1001")).findings.find((f) => f.id === id);

beforeEach(async () => { cleanup(); await api.reset(); });

describe("customer: extra approval when the final bill is higher", () => {
  it("shows approved vs final vs extra, and approving documents the work", async () => {
    const d = await approvedBrakes();
    await rawUpload(d.id, "completion", "after_photo", "after");
    await json(`/findings/${d.id}/completion`, "POST", { ...GOOD, actual_cost_inr: 2100 });
    open("customer");
    await screen.findByText("EXTRA APPROVAL NEEDED (1)", {}, { timeout: 15000 });
    expect(screen.getAllByText("₹300").length).toBeGreaterThan(0);
    expect(screen.getAllByText(/cannot treat this as approved unless you approve it/).length).toBeGreaterThan(0);
    fireEvent.click(screen.getByRole("button", { name: "Approve extra ₹300" }));
    await waitFor(async () => expect((await finding(d.id)).status).toBe("DOCUMENTED"), { timeout: 15000 });
    expect((await finding(d.id)).approved_amount_inr).toBe(2100);
    expect((await api.visit("V-1001")).running_total_inr).toBe(2100);
  });

  it("declining the extra alerts the advisor and nothing extra is approved", async () => {
    const d = await approvedBrakes();
    await rawUpload(d.id, "completion", "after_photo", "after");
    await json(`/findings/${d.id}/completion`, "POST", { ...GOOD, actual_cost_inr: 2100 });
    open("customer");
    await screen.findByText("EXTRA APPROVAL NEEDED (1)", {}, { timeout: 15000 });
    fireEvent.click(screen.getByRole("button", { name: "Decline extra" }));
    await waitFor(async () => expect((await finding(d.id)).status).toBe("EXTRA_DECLINED"), { timeout: 15000 });
    expect((await api.visit("V-1001")).running_total_inr).toBe(1800);
    expect((await api.notifications("V-1001", "advisor")).some((n) => /declined the extra/.test(n.message))).toBe(true);
  });
});

describe("technician: completion proof form", () => {
  it("an unconfirmed submission without an after photo is reported as incomplete, then completes once fixed", async () => {
    const d = await approvedBrakes();
    open("technician");
    await screen.findByText("SUBMIT COMPLETION PROOF", {}, { timeout: 15000 });
    expect(screen.getAllByText(/No after photo uploaded yet/).length).toBeGreaterThan(0);
    fireEvent.change(screen.getByPlaceholderText("e.g. Brand X"), { target: { value: "Brand X" } });
    fireEvent.change(screen.getByPlaceholderText("e.g. ABC123"), { target: { value: "ABC123" } });
    fireEvent.click(screen.getByRole("button", { name: "Submit completion proof" }));
    await screen.findAllByText("Incomplete Submission", {}, { timeout: 15000 });   // form result and findings list
    expect((await screen.findAllByText(/Missing mandatory evidence: after_photo/)).length).toBeGreaterThan(0);
    expect((await finding(d.id)).status).toBe("COMPLETION_INCOMPLETE");

    await rawUpload(d.id, "completion", "after_photo", "after");          // technician adds the photo
    fireEvent.click(screen.getByLabelText(/I confirm the approved work is complete/));
    fireEvent.click(screen.getByRole("button", { name: "Submit completion proof" }));
    await waitFor(async () => expect((await finding(d.id)).status).toBe("DOCUMENTED"), { timeout: 15000 });
    await screen.findAllByText("Documentation Complete", {}, { timeout: 15000 });
    expect(screen.getAllByText(/does not inspect the work or certify the repair/).length).toBeGreaterThan(0);
  });
});

describe("advisor: documentation review", () => {
  it("a part number that is not valid for the component shows up for review with the reason", async () => {
    const d = await approvedBrakes();
    await rawUpload(d.id, "completion", "after_photo", "after");
    await json(`/findings/${d.id}/completion`, "POST", { ...GOOD, part_number: "ZZZ999" });
    open("advisor");
    await screen.findByText("DOCUMENTATION REVIEW (1)", {}, { timeout: 15000 });
    expect((await screen.findAllByText(/Part number ZZZ999 is not listed/)).length).toBeGreaterThan(0);   // panel and notification
    expect((await screen.findAllByText("Review Required")).length).toBeGreaterThan(0);
  });
});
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

  it("completion proof end to end with real multipart uploads, then an extra approval", async () => {
    const mk = async (cost) => {
      const d = await api.createDraft("V-1001", { component_code: "BRAKE_PAD_FRONT", title: "Replace front brake pads",
        technician_note: "Front brake pads worn below service limit.", category: "safety", is_replacement: true, estimated_cost_inr: 1800 });
      await api.uploadEvidence(d.id, new File([new Uint8Array([0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a, ...Array(30).fill(cost % 250)])], "before.png"), "finding_photo");
      await api.submitFinding(d.id);
      await api.decide(d.id, "APPROVE");
      await api.uploadEvidence(d.id, new File([new Uint8Array([0x89,0x50,0x4e,0x47,0x0d,0x0a,0x1a,0x0a, ...Array(30).fill((cost + 9) % 250)])], "after.png"), "after_photo", "completion");
      return d;
    };
    const good = { actual_cost_inr: 1800, part_manufacturer: "Brand X", part_number: "ABC123", technician_confirmed: true };
    const a = await mk(1800);
    expect((await api.submitCompletion(a.id, good)).verification.status).toBe("Documentation Complete");
    const b = await mk(2100);
    const over = await api.submitCompletion(b.id, { ...good, actual_cost_inr: 2100 });
    expect(over.verification.status).toBe("Additional Approval Required");
    expect(over.verification.extra_authorization_inr).toBe(300);
    const done = await api.extraDecision(b.id, "APPROVE");
    expect(done.verification.status).toBe("Documentation Complete");
    expect((await api.completion(b.id)).evidence).toHaveLength(1);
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
**Backend tests** (always green on `main`): `cd backend && pytest -q`  (153 tests)
**Day checks:** `python scripts/verify_day1.py` ... `verify_day4.py`, or everything at once: `python scripts/verify_all.py`
**Frontend tests:** start the API on a throwaway database, then `cd frontend && npm test`. They call Reset, so never point them at data you want to keep.
**Try the real AI explanation:** set `LLM_PROVIDER`, `LLM_API_KEY`, `LLM_MODEL` in `backend/.env`, then `cd backend && python ../scripts/try_llm.py`.

## What exists after Day 4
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
| Completion proof: after photo, part details, final cost, technician confirmation; deterministic verification with 4 statuses | `main.py` (`/completion`), `verification.py` | done + tested |
| Extra approval: a higher final bill or changed work is NOT approved until the customer approves; documents are re-checked afterwards | `/extra-decision`, `ExtraApprovalCard.jsx` | done + tested |
| Perceptual image hash on upload (reused, resized or re-saved photos), flagged at upload and again at verification | `evidence.py` (Pillow only) | done + tested |
| Technician completion form, verification panel with the 5 checks, advisor documentation review | `CompletionForm.jsx`, `VerificationPanel.jsx`, `AdvisorView.jsx` | done + tested |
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

## Day 4 checklist (gate: all ticked before Day 5)
- [ ] `pip install -r backend/requirements.txt` done (adds Pillow); the status bar says "Reused-photo check: on"
- [ ] `pytest -q` shows 153 passed; `python scripts/verify_day4.py` shows ALL CHECKS PASSED
- [ ] `npm test` in `frontend/` shows 18 passed (API running on a throwaway database)
- [ ] Technician: completion with no after photo -> "Incomplete Submission" with the reason; add a different photo and resubmit -> "Documentation Complete"
- [ ] Final cost ₹2,100 against ₹1,800 -> "Additional Approval Required"; the customer window shows "EXTRA APPROVAL NEEDED" with ₹300; approving finishes at "Documentation Complete" and the header total becomes ₹2,100
- [ ] Reusing the before photo as the after photo, or a resized or re-saved copy -> "Review Required"; a different photo passes
- [ ] The advisor window lists "DOCUMENTATION REVIEW" items with the reasons

## Remaining schedule (corrected: today is Wed 2 Dec, deadline Mon 7 Dec)
| Day | Build | Verify |
|---|---|---|
| Wed 2 Dec (today) | Day 3 above | the checklist above |
| Thu 3 Dec | Completion proof, verification, extra approval, perceptual hashing (**this is Day 4**) | the Day 4 checklist |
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
- Reused-photo detection uses a perceptual hash: it catches the same photo reused, resized, re-saved or slightly brightened (measured distance 0 to 2 bits against a threshold of 5; different photos measured 20 or more). It does NOT catch a 10% crop (about 12 bits), a rotated copy, or a new photo of the same part, and a dishonest shop can still upload a plausible fake.
- Verification is a documentation check against what the customer approved. It never certifies a repair or the vehicle's safety. A "Review Required" result has no resolve action yet; the advisor sees it and follows up by phone (future work).
- Parts catalog and work-order events are simulated.
- Uploaded files are stored on the disk of the machine running the API (`UPLOAD_DIR`). For the demo, run ONE API and point every window at it.
- The AI explanation client was tested with mocked provider responses. Only `scripts/try_llm.py` with a real key proves the live provider works. The template fallback is always used when the model fails or breaks a rule.
- `docker-compose.yml` and the Postgres path were written but not run in the build environment: run `docker compose up` once today and fix anything that surprises you.
````

### `docs/API_CONTRACT.md`

````markdown
# API contract (v0.4)

Base URL `http://localhost:8000`. JSON everywhere except uploads (multipart). Money = whole rupees (int). Timestamps = ISO-8601 UTC strings.
✅ = implemented and tested. 🔜 = planned (owner, target day). Change this file when you change an endpoint.

## Enums
- `category`: `routine` | `safety`
- Finding `status`: `DRAFT`, `AUTO_APPROVED`, `PENDING_APPROVAL`, `APPROVED`, `DECLINED`, `CLARIFICATION_REQUESTED`, `BLOCKED_NEEDS_PHOTOS`,
  and after completion: `COMPLETION_INCOMPLETE`, `COMPLETION_REVIEW`, `ADDITIONAL_APPROVAL_PENDING`, `EXTRA_DECLINED`, `DOCUMENTED`
- `policy_outcome`: `NOT_EVALUATED` | `AUTO_APPROVE` | `ASK_CUSTOMER` | `BLOCK_NEEDS_PHOTOS`
- Evidence `stage`/`kind`: stage `finding` -> `finding_photo`, `finding_video`; stage `completion` -> `after_photo`, `removed_part_photo`, `video`
- Verification status: `Documentation Complete` | `Review Required` | `Additional Approval Required` | `Incomplete Submission`
- Audit `event_type`: `VISIT_CREATED`, `PROFILE_SET`, `PROFILE_UPDATED`, `FINDING_LOGGED`, `EVIDENCE_ADDED`, `POLICY_EVALUATED`,
  `CUSTOMER_DECISION`, `ADVISOR_ESCALATION`, `ADVISOR_REPLY`, `ADVISOR_FOLLOW_UP`, `COMPLETION_SUBMITTED`, `VERIFICATION_RESULT`, `EXTRA_APPROVAL_REQUESTED`, `EXTRA_DECISION`, `SCOPE_CHANGE_APPROVED`

## ✅ Implemented
| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | `{status, demo_mode, llm_configured, image_hashing}` (`image_hashing:false` means Pillow is missing and the reused-photo check is off) |
| POST | `/demo/reset` | Drop and reseed demo state, delete uploaded files. `{visit_id, status}` |
| GET | `/visits/{id}` | Visit, `profile`, `running_total_inr` (every approved amount, extras included), `findings[]` (each with its latest `verification` or null) |
| PUT | `/visits/{id}/profile` | Body (all optional): `spend_limit_inr`, `routine_auto_approve`, `replacement_requires_photos`. Audited. |
| POST | `/visits/{id}/findings` | Create a finding. `submit:false` -> `DRAFT` (use the upload flow below). `submit:true` (default) evaluates the policy at once (uses the `photo_count` stand-in; kept for tests/scripts). |
| POST | `/findings/{id}/evidence` | Multipart upload (see below). Only while `DRAFT` / `BLOCKED_NEEDS_PHOTOS` (stage `finding`). |
| GET | `/findings/{id}/evidence` | List evidence rows with `url` |
| GET | `/evidence/{id}/file` | The stored file, byte for byte |
| POST | `/findings/{id}/submit` | Run the consent policy using the evidence actually uploaded. 409 unless `DRAFT`/`BLOCKED_NEEDS_PHOTOS`. |
| POST | `/findings/{id}/completion` | Technician submits `{component_code?, actual_cost_inr, part_manufacturer, part_number, technician_confirmed}`. Completion photos are uploaded first (stage `completion`, kind `after_photo` / `removed_part_photo`). Runs the verification rules. Allowed from approved or already-submitted-but-open statuses; 409 otherwise (a `DOCUMENTED` finding is final). Returns `{finding, verification, completion}`. |
| GET | `/findings/{id}/completion` | Latest completion, latest verification and the completion evidence. Used by the report screen. |
| POST | `/findings/{id}/extra-decision` | Customer `APPROVE` / `DECLINE` the extra amount or changed work (only while `ADDITIONAL_APPROVAL_PENDING`, else 409). Approve adds the extra to the approved amount and re-checks the documents. Decline sets `EXTRA_DECLINED` and alerts the advisor; the technician may submit a corrected bill. |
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
 "sha256":"<64 hex chars of the exact file bytes>","phash":"a5e9633656523563","uploaded_at":"...","url":"/evidence/1/file",
 "exact_duplicate_of":[{"evidence_id":1,"repair_id":"RX-0001","same_finding":true}],
 "similar_images":[{"evidence_id":1,"repair_id":"RX-0001","stage":"finding","distance":0,"same_finding":true}]}
```
`exact_duplicate_of` lists earlier uploads with identical bytes; `similar_images` lists earlier images whose perceptual hash is within 5 bits (resized, re-saved or reused copies; `phash` is `null` for videos and undecodable files). Both are flags, not rejections. Evidence for stage `completion` is accepted while the finding is approved or open for correction.
Errors: 404 unknown finding · 409 evidence not allowed in the finding's current status · 413 file over 10 MB · 415 not a JPEG/PNG/WebP/MP4 (checked by file bytes, not extension; iPhone HEIC is rejected with a hint) · 422 empty file, bad stage/kind, or kind does not match the file (photo kind with a video, etc.).

### POST /findings/{id}/decision
Request `{"decision":"DECLINE","note":"optional"}` ->
`{"finding":{...},"escalated_to_advisor":true,"customer_message":"..."}`

### POST /findings/{id}/completion
Request `{"actual_cost_inr":2100,"part_manufacturer":"Brand X","part_number":"ABC123","technician_confirmed":true}` ->
```json
{"verification":{"status":"Additional Approval Required","extra_authorization_inr":300,
 "checks":{"repair_matches":true,"evidence_complete":true,"cost_matches":false,"part_documented":true,"no_duplicate_images":true},
 "reasons":["Final cost 2100 exceeds approved 1800 by 300; fresh customer authorization required."]},
 "finding":{"status":"ADDITIONAL_APPROVAL_PENDING"}}
```
Status precedence: Incomplete Submission > Additional Approval Required > Review Required > Documentation Complete. Every reason is listed.

### POST /findings/{id}/advisor-reply
Request `{"message":"Within the week.","reopen":false}` -> the finding (status `PENDING_APPROVAL` after a question; unchanged `DECLINED` after a follow-up unless `reopen` is true).

### GET /visits/{id}/audit/verify
`{"ok":false,"checked":2,"first_bad_seq":3,"reason":"entry content does not match its hash (entry was altered)"}`

## 🔜 Planned
| Method | Path | Owner / day | Notes |
|---|---|---|---|
| GET | `/findings/{id}/report` | Day 5 | One call for the before/after report screen (finding + evidence, decisions, completion, verification checks and reasons, audit entries). Can be assembled today from `/visits/{id}`, `/findings/{id}/evidence`, `/findings/{id}/completion` and `/findings/{id}/decisions`. |
| POST | `/demo/simulate` | Day 5 | `{event:"PART_DELAYED"\|"CUSTOMER_SLOW"}` -> updates an ETA notification. |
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
| # | Test | Status after Day 4 | Where |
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
````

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
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 15000 });
    expect(screen.getAllByText("Replace front brake pads").length).toBeGreaterThan(0);
    expect(screen.getAllByText("₹1800").length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Safety-related work always needs/).length).toBeGreaterThan(0);
    fireEvent.click(screen.getByRole("button", { name: "Approve" }));
    await screen.findByText(/Approved\. The decision has been recorded/, {}, { timeout: 15000 });
    expect(await status(f.id)).toBe("APPROVED");
    expect((await api.visit("V-1001")).running_total_inr).toBe(1800);
  });

  it("declining a safety repair needs a confirmation, warns, and escalates to the advisor", async () => {
    const f = await create();
    open("customer");
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 15000 });
    fireEvent.click(screen.getByRole("button", { name: "Decline" }));
    expect(await status(f.id)).toBe("PENDING_APPROVAL");          // nothing sent yet: confirmation first
    await screen.findByText(/cannot tell you whether the vehicle is safe to drive/);
    fireEvent.click(screen.getByRole("button", { name: "Confirm decline" }));
    await waitFor(async () => expect(await status(f.id)).toBe("DECLINED"), { timeout: 15000 });
    await screen.findAllByText(/advisor will contact you/, {}, { timeout: 15000 });   // banner and notification list
    const adv = await api.notifications("V-1001", "advisor");
    expect(adv.some((n) => /declined safety-related repair/.test(n.message))).toBe(true);
  });

  it("customer can go back from the decline confirmation without declining", async () => {
    const f = await create();
    open("customer");
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 15000 });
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
    await screen.findByText("APPROVAL NEEDED", {}, { timeout: 15000 });
    fireEvent.click(screen.getByRole("button", { name: "Ask" }));
    fireEvent.change(screen.getByPlaceholderText("Type your question"), { target: { value: "Is it urgent?" } });
    fireEvent.click(screen.getByRole("button", { name: "Send question" }));
    await waitFor(async () => expect(await status(f.id)).toBe("CLARIFICATION_REQUESTED"), { timeout: 15000 });
    // the question box closes and the card confirms what was sent (regression: it used to stay open)
    await waitFor(() => expect(screen.queryByPlaceholderText("Type your question")).toBeNull(), { timeout: 15000 });
    await screen.findByText(/Question sent to the service advisor/, {}, { timeout: 15000 });
    await screen.findByText(/You asked: .Is it urgent\?./, {}, { timeout: 15000 });
    // and the customer's own notification list confirms it too
    await screen.findByText(/Your question about Replace front brake pads was sent to the service advisor/, {}, { timeout: 15000 });
    customer.unmount();

    open("advisor");
    await screen.findAllByText(/Is it urgent\?/, {}, { timeout: 15000 });          // attention item and notification list
    fireEvent.change(screen.getByPlaceholderText("Your reply to the customer"), { target: { value: "Yes, within the week." } });
    fireEvent.click(screen.getByRole("button", { name: "Send reply" }));
    await waitFor(async () => expect(await status(f.id)).toBe("PENDING_APPROVAL"), { timeout: 15000 });
    cleanup();

    open("customer");
    await screen.findAllByText(/Yes, within the week\./, {}, { timeout: 15000 });   // in the notification feed and on the card
    await screen.findByText(/Advisor:/, {}, { timeout: 15000 });
    fireEvent.click(await screen.findByRole("button", { name: "Approve" }));
    await waitFor(async () => expect(await status(f.id)).toBe("APPROVED"), { timeout: 15000 });
  });

  it("advisor can log a follow-up and reopen a declined safety repair", async () => {
    const f = await create();
    await api.decide(f.id, "DECLINE");
    open("advisor");
    await screen.findByText(/Customer declined a safety-related repair/, {}, { timeout: 15000 });
    fireEvent.change(screen.getByPlaceholderText("Note about your follow-up"), { target: { value: "Called, will rethink." } });
    fireEvent.click(screen.getByRole("button", { name: "Log follow-up and reopen for customer" }));
    await waitFor(async () => expect(await status(f.id)).toBe("PENDING_APPROVAL"), { timeout: 15000 });
  });
});

describe("tamper-evident record panel", () => {
  it("verify says intact, the demo tamper button breaks it at entry 3", async () => {
    await create();
    open("customer");
    await screen.findByText("TAMPER-EVIDENT RECORD", {}, { timeout: 15000 });
    fireEvent.click(screen.getByRole("button", { name: "Verify record" }));
    await screen.findByText(/Record intact/, {}, { timeout: 15000 });
    fireEvent.click(screen.getByRole("button", { name: "Demo: tamper with entry 3" }));
    await screen.findByText(/Record altered at entry 3/, {}, { timeout: 15000 });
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
    await waitFor(() => expect(screen.getAllByText(/SERVICE CONSENT PROFILE/).length).toBeGreaterThan(0), { timeout: 15000 });
    expect(screen.getAllByText(/Always ask me/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/fixed/).length).toBeGreaterThan(0);
    expect(screen.getByDisplayValue("1000")).toBeTruthy();
    await waitFor(() => expect(screen.getAllByText(/connected/).length).toBeGreaterThan(0));
    cleanup();
  });
  it("customer can change the limit and save it", async () => {
    window.history.replaceState({}, "", "/?role=customer");
    await api.reset();
    render(<App />);
    const box = await screen.findByLabelText("Spend limit in rupees", {}, { timeout: 15000 });
    fireEvent.change(box, { target: { value: "700" } });
    fireEvent.click(screen.getByText("Save profile"));
    await waitFor(async () => expect((await api.visit("V-1001")).profile.spend_limit_inr).toBe(700), { timeout: 15000 });
    cleanup();
  });
  it("technician view shows the form and lists findings with status chips", async () => {
    window.history.replaceState({}, "", "/?role=technician");
    await api.reset();
    await fetch("http://localhost:8000/visits/V-1001/findings", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ component_code: "BRAKE_PAD_FRONT", title: "Replace front brake pads", technician_note: "Front brake pads worn below service limit.",
        category: "safety", is_replacement: true, estimated_cost_inr: 1800, photo_count: 2 }) });
    render(<App />);
    await waitFor(() => expect(screen.getAllByText(/LOG A FINDING/).length).toBeGreaterThan(0), { timeout: 15000 });
    await waitFor(() => expect(screen.getAllByText("Needs approval").length).toBeGreaterThan(0), { timeout: 15000 });
    expect(screen.getAllByText(/Replace front brake pads/).length).toBeGreaterThan(0);
    expect(screen.getAllByText("Quick fill:").length).toBeGreaterThan(0);
    cleanup();
  });
  it("advisor view is read-only for the profile", async () => {
    window.history.replaceState({}, "", "/?role=advisor");
    render(<App />);
    await screen.findByText(/Only the customer can change these rules/, {}, { timeout: 15000 });
    expect(screen.queryByText("Save profile")).toBeNull();
    cleanup();
  });
});
```

### `frontend/vite.config.js`

```javascript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: { port: 5173 },
  // `npm test` runs tests/*.test.* against a RUNNING API (see README). They call Reset, so use a dev database.
  test: { include: ["tests/**/*.test.{js,jsx}"], testTimeout: 60000, fileParallelism: false },
});
```
