# REPAIRX Day 1: set up, code, verify

**Goal for today (Sat 28 Nov):** a running project all three of you can start, with the core rules already coded and tested, and the team decisions written down.
**Gate:** `python scripts/verify_day1.py` prints `ALL CHECKS PASSED` on all three machines.

---

## 1. Dependencies

| Tool | Version | Why | Check |
|---|---|---|---|
| Python | 3.10 or newer (built on 3.12) | backend | `python --version` |
| Node.js | 18 or newer (built on 22) | frontend | `node --version` |
| Git | any | sharing code | `git --version` |
| Docker Desktop | optional today, needed for the final Postgres demo | `docker compose up` | `docker --version` |

Python packages (installed from `backend/requirements.txt`): FastAPI 0.110+ (built on 0.165), Uvicorn, SQLAlchemy 2.x (built on 2.1), Pydantic 2.6+, psycopg 3 (Postgres driver, used only in Docker), python-multipart, httpx and pytest.
Frontend packages (installed by `npm install`): React 18, Vite 5, @vitejs/plugin-react.

If `psycopg[binary]` fails to install on someone's machine, delete that line from `requirements.txt` locally. Today's work uses SQLite and does not need it.

## 2. Step by step

### Step 1: one person creates the repo (10 minutes)
**Mac / Linux / Git Bash**
```bash
mkdir repairx && cd repairx
mkdir -p backend/app backend/tests frontend/src scripts docs
git init
```
**Windows PowerShell**
```powershell
mkdir repairx; cd repairx
mkdir backend\app, backend\tests, frontend\src, scripts, docs
git init
```
**Verify:** `git status` works and the folders exist.

### Step 2: create every file from section 5
Copy each code block in section 5 into the path shown in its heading (same folder layout). `backend/app/__init__.py` and `backend/tests/__init__.py` are empty files. Then:
```bash
git add . && git commit -m "Day 1 starter"
```
Push to GitHub and have the other two clone it.
**Verify:** `git ls-files` lists about 32 files across `backend/`, `frontend/`, `scripts/` and `docs/`.

### Step 3: backend setup (each person, 5 minutes)
**Mac / Linux**
```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```
**Windows PowerShell**
```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
(If PowerShell blocks the activation script, run `Set-ExecutionPolicy -Scope Process Bypass` once in that window.)
**Verify:** `pytest -q` prints `51 passed`.

### Step 4: run the API
```bash
uvicorn app.main:app --reload --port 8000
```
**Verify:**
- `http://localhost:8000/health` shows `{"status":"ok","demo_mode":true}`.
- `http://localhost:8000/docs` shows the interactive API page. Use it to try `POST /visits/V-1001/findings` with the sample body from `docs/API_CONTRACT.md`.

### Step 5: run the frontend (second terminal)
```bash
cd frontend
npm install
npm run dev
```
**Verify:**
- `http://localhost:5173` shows REPAIRX with "API: connected".
- Open three windows: `?role=customer`, `?role=technician`, `?role=advisor` (add each to the URL). Click **Reset demo** in one and see all three show the same data within about 2 seconds.

### Step 6: run the automatic Day 1 check (from the repo root, with the backend venv active)
```bash
python scripts/verify_day1.py
```
**Expected output:** every line starts with `PASS`, ending with `ALL CHECKS PASSED. Day 1 gate: green.` The frontend line shows `SKIP` until you have run `npm install`; after that, run it again and it should say `PASS  Frontend builds`.

### Step 7: Docker check (one person, 10 minutes)
```bash
docker compose up
```
**Verify:** `http://localhost:8000/health` works and the frontend loads at `http://localhost:5173`. This path uses Postgres and has not been run yet. If anything fails, write the error down and fix it today, not on demo day.

### Step 8: team decisions (all three, about an hour, write the answers in `README.md`)
1. **Missing-evidence wording.** The engine returns "Incomplete Submission" when mandatory evidence is missing, but slide 3 says "Review required, completion evidence missing". Pick one, and change the other to match. Recommended: keep the engine and edit slide 3.
2. **Demo numbers.** Confirm: filter ₹400, brake pads ₹1,800, limit ₹1,000, cost overrun ₹2,100.
3. **Safety always asks.** Confirm this is fixed and not a setting.
4. **Branch rule.** Small branches, merge to `main` daily, never merge with failing tests.
5. **Who owns what.** A: backend core. B: frontend. C: AI, evidence, integrity and tests.

### Step 9: each person's own task today
- **A (backend):** read `policy.py` and `verification.py` slowly. Try to break them: write three tests that should pass but don't, or rules you disagree with. Bring them to the decisions meeting.
- **B (frontend):** read `docs/API_CONTRACT.md`, then sketch on paper the customer approval card and the technician finding form, using the fields in the API.
- **C (AI/evidence):** choose the LLM provider and create an API key with a spending cap. Store it in a local `.env` file (never commit it). Draft the prompt that returns the `Explanation` JSON (`summary`, `why_recommended`, `if_delayed`), and add 5 new technician notes to `test_explainer.py`.

## 3. Verification checklist (Day 1 gate)
- [ ] `pytest -q` shows 51 passed on all three machines
- [ ] `python scripts/verify_day1.py` shows ALL CHECKS PASSED on all three machines
- [ ] Frontend shows "API: connected" and Reset demo works
- [ ] Three role windows show the same data after Reset
- [ ] Docker run attempted, result written down
- [ ] Decisions from Step 8 written in `README.md`
- [ ] Repo on GitHub, all three can push, `main` is green
- [ ] Person C has an LLM key (with a spending cap) that works locally

## 4. What the code already does
- **Policy engine:** safety always asks. Routine work auto-approves only while the cumulative approved total stays within the limit (inclusive). Replacements without photos are blocked first.
- **Verification rules (not yet connected to an endpoint):** Incomplete Submission, then Additional Approval Required, then Review Required, then Documentation Complete. All reasons are listed.
- **Audit chain:** every event hashes the previous one. Editing an old entry fails at that entry. This is tamper-evident, not tamper-proof.
- **AI explanation guardrails:** a template fallback, plus checks that reject "safe to drive" claims, diagnosis wording and components the technician never mentioned.
- **Known gaps (by design, coming later):** photo evidence is a `photo_count` number until Day 2; the completion endpoint comes on Day 4; the real LLM client is Person C's job on Day 2.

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
httpx>=0.27
pytest>=8.0
# Day 2/4 (Person C): Pillow>=10.0, imagehash>=4.3
```

### `backend/app/__init__.py`

```python

```

### `backend/app/db.py`

```python
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./repairx.db")
_connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=_connect_args, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

### `backend/app/models.py`

```python
"""Database schema. Created with create_all() for hackathon speed (no migrations)."""
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class Visit(Base):
    __tablename__ = "visits"
    id: Mapped[str] = mapped_column(String(20), primary_key=True)
    customer_name: Mapped[str] = mapped_column(String(100))
    vehicle: Mapped[str] = mapped_column(String(100))
    created_at: Mapped[str] = mapped_column(String(40), default=now_iso)
    profile: Mapped["ConsentProfile"] = relationship(back_populates="visit", uselist=False)
    findings: Mapped[list["Finding"]] = relationship(back_populates="visit", order_by="Finding.id")


class ConsentProfile(Base):
    __tablename__ = "consent_profiles"
    visit_id: Mapped[str] = mapped_column(ForeignKey("visits.id"), primary_key=True)
    routine_auto_approve: Mapped[bool] = mapped_column(Boolean, default=True)
    replacement_requires_photos: Mapped[bool] = mapped_column(Boolean, default=True)
    spend_limit_inr: Mapped[int] = mapped_column(Integer, default=1000)
    visit: Mapped[Visit] = relationship(back_populates="profile")


class Finding(Base):
    """One recommended repair. repair_id (RX-0001) identifies it for its whole lifecycle."""
    __tablename__ = "findings"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    repair_id: Mapped[str | None] = mapped_column(String(20), unique=True)
    visit_id: Mapped[str] = mapped_column(ForeignKey("visits.id"))
    component_code: Mapped[str] = mapped_column(String(40))
    title: Mapped[str] = mapped_column(String(120))
    technician_note: Mapped[str] = mapped_column(Text)
    category: Mapped[str] = mapped_column(String(10))            # routine | safety
    is_replacement: Mapped[bool] = mapped_column(Boolean, default=False)
    estimated_cost_inr: Mapped[int] = mapped_column(Integer)
    photo_count: Mapped[int] = mapped_column(Integer, default=0)  # Day-1 stub; Evidence rows replace it
    status: Mapped[str] = mapped_column(String(30))
    policy_outcome: Mapped[str] = mapped_column(String(30))
    policy_reason: Mapped[str] = mapped_column(Text)
    approved_amount_inr: Mapped[int | None] = mapped_column(Integer, nullable=True)
    explanation: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[str] = mapped_column(String(40), default=now_iso)
    visit: Mapped[Visit] = relationship(back_populates="findings")


class Evidence(Base):
    """Photos/videos. stage = 'finding' | 'completion'. kind e.g. finding_photo, after_photo, video."""
    __tablename__ = "evidence"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    finding_id: Mapped[int] = mapped_column(ForeignKey("findings.id"))
    stage: Mapped[str] = mapped_column(String(12))
    kind: Mapped[str] = mapped_column(String(30))
    filename: Mapped[str] = mapped_column(String(200))
    sha256: Mapped[str] = mapped_column(String(64))
    phash: Mapped[str | None] = mapped_column(String(16), nullable=True)
    uploaded_at: Mapped[str] = mapped_column(String(40), default=now_iso)


class Decision(Base):
    __tablename__ = "decisions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    finding_id: Mapped[int] = mapped_column(ForeignKey("findings.id"))
    actor: Mapped[str] = mapped_column(String(20))               # system | customer | advisor
    decision: Mapped[str] = mapped_column(String(30))
    amount_inr: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[str] = mapped_column(String(40), default=now_iso)


class Completion(Base):
    __tablename__ = "completions"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    finding_id: Mapped[int] = mapped_column(ForeignKey("findings.id"))
    component_code: Mapped[str] = mapped_column(String(40))
    actual_cost_inr: Mapped[int] = mapped_column(Integer)
    part_manufacturer: Mapped[str | None] = mapped_column(String(80), nullable=True)
    part_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    technician_confirmed: Mapped[bool] = mapped_column(Boolean, default=False)
    submitted_at: Mapped[str] = mapped_column(String(40), default=now_iso)


class VerificationRecord(Base):
    __tablename__ = "verification_records"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    finding_id: Mapped[int] = mapped_column(ForeignKey("findings.id"))
    status: Mapped[str] = mapped_column(String(40))
    reasons: Mapped[list] = mapped_column(JSON)
    checks: Mapped[dict] = mapped_column(JSON)
    extra_authorization_inr: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[str] = mapped_column(String(40), default=now_iso)


class AuditEntry(Base):
    """Append-only hash-chained log (one chain per visit)."""
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    visit_id: Mapped[str] = mapped_column(ForeignKey("visits.id"))
    seq: Mapped[int] = mapped_column(Integer)
    event_type: Mapped[str] = mapped_column(String(40))
    payload: Mapped[dict] = mapped_column(JSON)
    ts: Mapped[str] = mapped_column(String(40))
    prev_hash: Mapped[str] = mapped_column(String(64))
    entry_hash: Mapped[str] = mapped_column(String(64))


class Notification(Base):
    """In-app notifications. channel 'sms_sim' = simulated SMS shown in a log panel."""
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    visit_id: Mapped[str] = mapped_column(ForeignKey("visits.id"))
    audience: Mapped[str] = mapped_column(String(20))            # customer | technician | advisor
    channel: Mapped[str] = mapped_column(String(10), default="in_app")
    message: Mapped[str] = mapped_column(Text)
    created_at: Mapped[str] = mapped_column(String(40), default=now_iso)
```

### `backend/app/policy.py`

```python
"""Consent policy engine. PURE FUNCTIONS ONLY: no database, no AI, fully unit-testable.

Rule order (first match wins):
  1. Replacement without photos (when the profile requires photos)  -> BLOCK_NEEDS_PHOTOS
  2. Safety-related work                                            -> ASK_CUSTOMER (always, not configurable)
  3. Routine work: auto-approve on AND running_total + cost <= limit -> AUTO_APPROVE
  4. Anything else                                                  -> ASK_CUSTOMER

running_total = sum of amounts already approved (auto or by the customer) in this visit.
Pending, declined or blocked items do NOT count.
"""
from dataclasses import dataclass
from enum import Enum


class Category(str, Enum):
    ROUTINE = "routine"
    SAFETY = "safety"


class Outcome(str, Enum):
    AUTO_APPROVE = "AUTO_APPROVE"
    ASK_CUSTOMER = "ASK_CUSTOMER"
    BLOCK_NEEDS_PHOTOS = "BLOCK_NEEDS_PHOTOS"


class CustomerDecision(str, Enum):
    APPROVE = "APPROVE"
    DECLINE = "DECLINE"
    ASK = "ASK"


@dataclass(frozen=True)
class Profile:
    routine_auto_approve: bool = True
    replacement_requires_photos: bool = True
    spend_limit_inr: int = 1000  # cumulative additional-spend cap per visit


@dataclass(frozen=True)
class FindingInput:
    category: Category
    is_replacement: bool
    estimated_cost_inr: int
    has_photos: bool


@dataclass(frozen=True)
class PolicyResult:
    outcome: Outcome
    reason: str
    running_total_after_inr: int


def evaluate(finding: FindingInput, profile: Profile, running_total_inr: int) -> PolicyResult:
    if finding.estimated_cost_inr <= 0:
        raise ValueError("estimated_cost_inr must be positive")
    if running_total_inr < 0:
        raise ValueError("running_total_inr cannot be negative")

    if finding.is_replacement and profile.replacement_requires_photos and not finding.has_photos:
        return PolicyResult(Outcome.BLOCK_NEEDS_PHOTOS,
                            "Replacement needs photo evidence before it can be sent to the customer.",
                            running_total_inr)

    if finding.category == Category.SAFETY:
        return PolicyResult(Outcome.ASK_CUSTOMER,
                            "Safety-related work always needs the customer's approval.",
                            running_total_inr)

    if not profile.routine_auto_approve:
        return PolicyResult(Outcome.ASK_CUSTOMER,
                            "Customer chose to approve all additional work manually.",
                            running_total_inr)

    new_total = running_total_inr + finding.estimated_cost_inr
    if new_total <= profile.spend_limit_inr:
        return PolicyResult(Outcome.AUTO_APPROVE,
                            f"Routine work within the visit limit (running total {new_total} of {profile.spend_limit_inr}).",
                            new_total)

    return PolicyResult(Outcome.ASK_CUSTOMER,
                        f"Would raise the visit total to {new_total}, above the limit of {profile.spend_limit_inr}.",
                        running_total_inr)


@dataclass(frozen=True)
class DecisionEffects:
    finding_status: str
    approved: bool
    escalate_to_advisor: bool
    customer_message: str


def decision_effects(category: Category, decision: CustomerDecision) -> DecisionEffects:
    if decision == CustomerDecision.APPROVE:
        return DecisionEffects("APPROVED", True, False, "Approved. The decision has been recorded.")
    if decision == CustomerDecision.ASK:
        return DecisionEffects("CLARIFICATION_REQUESTED", False, False,
                               "Your question has been sent to the service advisor.")
    # DECLINE
    if category == Category.SAFETY:
        return DecisionEffects(
            "DECLINED", False, True,
            "You declined a safety-related repair. A service advisor will contact you. "
            "REPAIRX cannot tell you whether the vehicle is safe to drive.")
    return DecisionEffects("DECLINED", False, False, "Declined. The decision has been recorded.")
```

### `backend/app/audit.py`

```python
"""Append-only, hash-chained audit log. PURE FUNCTIONS: tamper-EVIDENT, not tamper-proof.

entry_hash = SHA256(prev_hash | event_type | canonical_json(payload) | ts_iso)
Altering any earlier entry breaks verification from that entry onward.
Anyone with database write access could recompute the whole chain, so this shows
that records were not changed afterwards; it does not prove the submissions were truthful.
"""
import hashlib
import json

GENESIS_HASH = "0" * 64


def canonical_json(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_hash(prev_hash: str, event_type: str, payload: dict, ts_iso: str) -> str:
    raw = "|".join([prev_hash, event_type, canonical_json(payload), ts_iso])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def build_entry(prev_hash: str, seq: int, event_type: str, payload: dict, ts_iso: str) -> dict:
    return {
        "seq": seq,
        "event_type": event_type,
        "payload": payload,
        "ts": ts_iso,
        "prev_hash": prev_hash,
        "entry_hash": compute_hash(prev_hash, event_type, payload, ts_iso),
    }


def verify_chain(entries: list[dict]) -> dict:
    """entries must be ordered by seq. Returns {ok, checked, first_bad_seq, reason}."""
    prev = GENESIS_HASH
    for i, e in enumerate(entries):
        if e["prev_hash"] != prev:
            return {"ok": False, "checked": i, "first_bad_seq": e["seq"],
                    "reason": "prev_hash does not match the previous entry"}
        expected = compute_hash(e["prev_hash"], e["event_type"], e["payload"], e["ts"])
        if e["entry_hash"] != expected:
            return {"ok": False, "checked": i, "first_bad_seq": e["seq"],
                    "reason": "entry content does not match its hash (entry was altered)"}
        prev = e["entry_hash"]
    return {"ok": True, "checked": len(entries), "first_bad_seq": None, "reason": None}
```

### `backend/app/verification.py`

```python
"""Proof-of-Repair verification. PURE, deterministic rules: no LLM involved.

It checks DOCUMENTATION against what the customer approved. It does NOT certify the repair
or the vehicle's safety.

Status precedence (highest first):
  1. Incomplete Submission        mandatory evidence / fields missing, or technician has not confirmed
  2. Additional Approval Required scope differs from approval, or actual cost > approved amount
  3. Review Required              duplicate image, or part number not valid for the component
  4. Documentation Complete       every check passed
"""
from dataclasses import dataclass, field
from enum import Enum

from .policy import Category


class VStatus(str, Enum):
    COMPLETE = "Documentation Complete"
    REVIEW = "Review Required"
    ADDITIONAL = "Additional Approval Required"
    INCOMPLETE = "Incomplete Submission"


# Evidence kinds a technician can attach at completion.
AFTER_PHOTO = "after_photo"          # newly installed / completed work (mandatory)
REMOVED_PART_PHOTO = "removed_part_photo"  # optional
VIDEO = "video"                      # optional

MANDATORY_EVIDENCE = {Category.SAFETY: {AFTER_PHOTO}, Category.ROUTINE: {AFTER_PHOTO}}

# Small demo parts catalog (SIMULATED). component_code -> valid part numbers
PARTS_CATALOG = {
    "BRAKE_PAD_FRONT": {"ABC123", "BP-1001", "BP-1002"},
    "CABIN_AIR_FILTER": {"CAF-200", "CAF-210"},
}

PHASH_DUPLICATE_MAX_DISTANCE = 5  # bits out of 64


@dataclass(frozen=True)
class ApprovedRepair:
    component_code: str
    category: Category
    is_replacement: bool
    approved_amount_inr: int


@dataclass(frozen=True)
class CompletionSubmission:
    component_code: str
    actual_cost_inr: int
    technician_confirmed: bool
    evidence_kinds: frozenset  # kinds present, e.g. {"after_photo"}
    part_number: str | None = None
    part_manufacturer: str | None = None
    new_image_hashes: tuple = ()          # perceptual hashes (16 hex chars) of this submission's images
    prior_image_hashes: tuple = ()        # perceptual hashes of images from earlier repairs/findings


@dataclass
class VerificationOutcome:
    status: VStatus
    reasons: list = field(default_factory=list)
    extra_authorization_inr: int = 0
    checks: dict = field(default_factory=dict)


def hamming_hex(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def find_duplicates(new_hashes, prior_hashes, max_distance=PHASH_DUPLICATE_MAX_DISTANCE):
    """Returns list of (new_index, 'prior'|'new', other_index, distance) for near-duplicates."""
    dups = []
    for i, h in enumerate(new_hashes):
        for j, p in enumerate(prior_hashes):
            d = hamming_hex(h, p)
            if d <= max_distance:
                dups.append((i, "prior", j, d))
        for j in range(i + 1, len(new_hashes)):
            d = hamming_hex(h, new_hashes[j])
            if d <= max_distance:
                dups.append((i, "new", j, d))
    return dups


def verify_completion(approved: ApprovedRepair, sub: CompletionSubmission) -> VerificationOutcome:
    reasons: list[str] = []
    checks = {"repair_matches": True, "evidence_complete": True, "cost_matches": True,
              "part_documented": True, "no_duplicate_images": True}

    # --- 1. completeness
    missing = MANDATORY_EVIDENCE[approved.category] - set(sub.evidence_kinds)
    if missing:
        checks["evidence_complete"] = False
        reasons.append("Missing mandatory evidence: " + ", ".join(sorted(missing)))
    if approved.is_replacement and not (sub.part_number and sub.part_manufacturer):
        checks["part_documented"] = False
        reasons.append("Part manufacturer and part number are required for a replacement.")
    if not sub.technician_confirmed:
        checks["evidence_complete"] = False
        reasons.append("Technician has not confirmed completion.")
    incomplete = (not checks["evidence_complete"]) or (not checks["part_documented"])

    # --- 2. scope and cost
    extra = 0
    additional = False
    if sub.component_code != approved.component_code:
        checks["repair_matches"] = False
        additional = True
        reasons.append(f"Completed component {sub.component_code} differs from approved {approved.component_code}.")
    if sub.actual_cost_inr > approved.approved_amount_inr:
        checks["cost_matches"] = False
        additional = True
        extra = sub.actual_cost_inr - approved.approved_amount_inr
        reasons.append(f"Final cost {sub.actual_cost_inr} exceeds approved {approved.approved_amount_inr} by {extra}; fresh customer authorization required.")
    elif sub.actual_cost_inr < approved.approved_amount_inr:
        reasons.append(f"Final cost {sub.actual_cost_inr} is below the approved {approved.approved_amount_inr} (informational).")

    # --- 3. review flags
    review = False
    if find_duplicates(sub.new_image_hashes, sub.prior_image_hashes):
        checks["no_duplicate_images"] = False
        review = True
        reasons.append("A submitted image closely matches an earlier image (possible reuse).")
    valid_parts = PARTS_CATALOG.get(approved.component_code)
    if sub.part_number and valid_parts is not None and sub.part_number not in valid_parts:
        checks["part_documented"] = False
        review = True
        reasons.append(f"Part number {sub.part_number} is not listed for {approved.component_code}.")

    if incomplete:
        status = VStatus.INCOMPLETE
    elif additional:
        status = VStatus.ADDITIONAL
    elif review:
        status = VStatus.REVIEW
    else:
        status = VStatus.COMPLETE
    return VerificationOutcome(status, reasons, extra, checks)
```

### `backend/app/explainer.py`

```python
"""AI repair explanation: LLM rewrites the TECHNICIAN'S note into plain language.
Guardrails: strict schema, forbidden-phrase check, no components the technician did not mention,
and a deterministic template fallback so the demo never depends on the API being up.

Day 2 (Person C): implement an `llm(note, title, category) -> dict` client and pass it to explain().
"""
import re
from typing import Callable, Optional

from pydantic import BaseModel

LIMITS_TEXT = "This explains the technician's note in plain language. It is not a diagnosis."

FORBIDDEN_PATTERNS = [r"safe to drive", r"guarantee", r"will (fail|break)", r"no risk",
                      r"definitely", r"you must", r"\bdiagnos"]
COMPONENT_WORDS = ["brake", "pad", "rotor", "disc", "tyre", "tire", "engine", "battery", "filter", "oil",
                   "clutch", "suspension", "coolant", "radiator", "wiper", "bulb", "belt", "spark",
                   "transmission", "exhaust", "steering", "axle"]


class Explanation(BaseModel):
    summary: str
    why_recommended: str
    if_delayed: str
    limits: str = LIMITS_TEXT


def validate_explanation(exp: Explanation, source_text: str) -> list[str]:
    """Returns a list of violations (empty = OK). source_text = technician note + title + component."""
    problems = []
    free_text = " ".join([exp.summary, exp.why_recommended, exp.if_delayed]).lower()
    for pat in FORBIDDEN_PATTERNS:
        if re.search(pat, free_text):
            problems.append(f"forbidden phrase: {pat}")
    src = source_text.lower()
    for w in COMPONENT_WORDS:
        pattern = r"\b" + w + r"s?\b"
        if re.search(pattern, free_text) and not re.search(pattern, src):
            problems.append(f"mentions component not in technician note: {w}")
    return problems


def fallback_explanation(title: str, note: str, category: str) -> dict:
    why = ("The technician marked this as safety-related, so your approval is required."
           if category == "safety" else "The technician marked this as routine maintenance.")
    return {
        "summary": f"The technician recommends: {title}.",
        "why_recommended": f"{why} Technician's note: {note}",
        "if_delayed": "Ask your service advisor what delaying this repair could mean.",
        "limits": LIMITS_TEXT,
        "source": "fallback",
    }


def explain(note: str, title: str, category: str, component_code: str = "",
            llm: Optional[Callable[[str, str, str], dict]] = None) -> dict:
    if llm is not None:
        try:
            exp = Explanation(**llm(note, title, category))
            if not validate_explanation(exp, f"{note} {title} {component_code}"):
                return {**exp.model_dump(), "source": "llm"}
        except Exception:  # any LLM/API/schema failure -> deterministic fallback
            pass
    return fallback_explanation(title, note, category)
```

### `backend/app/services.py`

```python
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import audit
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


def reset_and_seed(db: Session | None = None) -> str:
    """Drop everything and recreate the exact demo starting state."""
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

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import audit, services
from .db import Base, engine, get_db
from .explainer import explain
from .models import ConsentProfile, Decision, Finding, Notification, Visit, AuditEntry
from .policy import (Category, CustomerDecision, FindingInput, Outcome, Profile,
                     decision_effects, evaluate)

DEMO_MODE = os.getenv("DEMO_MODE", "1") == "1"

app = FastAPI(title="REPAIRX API", version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
def _startup():
    Base.metadata.create_all(engine)
    from .db import SessionLocal
    s = SessionLocal()
    try:
        if not s.get(Visit, services.DEMO_VISIT_ID):
            services.reset_and_seed()
    finally:
        s.close()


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
    photo_count: int = Field(default=0, ge=0)  # Day-1 stub for evidence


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


def profile_dict(p: ConsentProfile) -> dict:
    return {"routine_auto_approve": p.routine_auto_approve,
            "replacement_requires_photos": p.replacement_requires_photos,
            "spend_limit_inr": p.spend_limit_inr, "safety_always_ask": True}


def get_visit_or_404(db: Session, visit_id: str) -> Visit:
    v = db.get(Visit, visit_id)
    if not v:
        raise HTTPException(404, "visit not found")
    return v


# ---------- endpoints ----------
@app.get("/health")
def health():
    return {"status": "ok", "demo_mode": DEMO_MODE}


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
    p = v.profile
    profile = Profile(p.routine_auto_approve, p.replacement_requires_photos, p.spend_limit_inr)
    total = services.running_total(db, visit_id)
    result = evaluate(FindingInput(Category(body.category), body.is_replacement,
                                   body.estimated_cost_inr, body.photo_count > 0), profile, total)

    status_map = {Outcome.AUTO_APPROVE: "AUTO_APPROVED",
                  Outcome.ASK_CUSTOMER: "PENDING_APPROVAL",
                  Outcome.BLOCK_NEEDS_PHOTOS: "BLOCKED_NEEDS_PHOTOS"}
    f = Finding(visit_id=visit_id, component_code=body.component_code, title=body.title,
                technician_note=body.technician_note, category=body.category,
                is_replacement=body.is_replacement, estimated_cost_inr=body.estimated_cost_inr,
                photo_count=body.photo_count, status=status_map[result.outcome],
                policy_outcome=result.outcome.value, policy_reason=result.reason,
                approved_amount_inr=body.estimated_cost_inr if result.outcome == Outcome.AUTO_APPROVE else None,
                explanation=explain(body.technician_note, body.title, body.category, body.component_code))
    db.add(f)
    db.flush()
    f.repair_id = f"RX-{f.id:04d}"

    services.append_audit(db, visit_id, "FINDING_LOGGED",
                          {"repair_id": f.repair_id, "component_code": f.component_code,
                           "category": f.category, "estimated_cost_inr": f.estimated_cost_inr})
    services.append_audit(db, visit_id, "POLICY_EVALUATED",
                          {"repair_id": f.repair_id, "outcome": result.outcome.value, "reason": result.reason})
    if result.outcome == Outcome.AUTO_APPROVE:
        db.add(Decision(finding_id=f.id, actor="system", decision="AUTO_APPROVED", amount_inr=f.estimated_cost_inr))
        services.notify(db, visit_id, "customer", f"{f.title} (₹{f.estimated_cost_inr}) was auto-approved under your rules.")
    elif result.outcome == Outcome.ASK_CUSTOMER:
        services.notify(db, visit_id, "customer", f"Approval needed: {f.title} (₹{f.estimated_cost_inr}).")
    else:
        services.notify(db, visit_id, "technician", f"Add photos before sending: {f.title}.")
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

### `backend/tests/__init__.py`

```python

```

### `backend/tests/conftest.py`

```python
import os
import tempfile

_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["DEMO_MODE"] = "1"

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as c:
        c.post("/demo/reset")
        yield c
```

### `backend/tests/test_policy.py`

```python
"""Acceptance tests 1-6 at the pure-function level."""
from app.policy import (Category, CustomerDecision, FindingInput, Outcome, Profile,
                        decision_effects, evaluate)

P = Profile()  # auto-approve routine, photos required for replacements, limit 1000


def f(cat=Category.ROUTINE, cost=400, repl=False, photos=True):
    return FindingInput(cat, repl, cost, photos)


def test_01_routine_400_auto_approved():
    r = evaluate(f(cost=400), P, 0)
    assert r.outcome == Outcome.AUTO_APPROVE and r.running_total_after_inr == 400


def test_02_second_routine_500_auto_approved_total_900():
    r = evaluate(f(cost=500), P, 400)
    assert r.outcome == Outcome.AUTO_APPROVE and r.running_total_after_inr == 900


def test_03_next_200_goes_to_customer_total_would_be_1100():
    r = evaluate(f(cost=200), P, 900)
    assert r.outcome == Outcome.ASK_CUSTOMER
    assert "1100" in r.reason and r.running_total_after_inr == 900


def test_limit_is_inclusive():
    assert evaluate(f(cost=100), P, 900).outcome == Outcome.AUTO_APPROVE


def test_04_safety_always_asks_even_when_tiny():
    assert evaluate(f(Category.SAFETY, cost=50), P, 0).outcome == Outcome.ASK_CUSTOMER


def test_05_replacement_without_photos_blocked_before_anything_else():
    assert evaluate(f(cost=400, repl=True, photos=False), P, 0).outcome == Outcome.BLOCK_NEEDS_PHOTOS
    assert evaluate(f(Category.SAFETY, cost=1800, repl=True, photos=False), P, 0).outcome == Outcome.BLOCK_NEEDS_PHOTOS
    assert evaluate(f(cost=400, repl=True, photos=True), P, 0).outcome == Outcome.AUTO_APPROVE


def test_photo_rule_can_be_switched_off():
    p = Profile(replacement_requires_photos=False)
    assert evaluate(f(cost=400, repl=True, photos=False), p, 0).outcome == Outcome.AUTO_APPROVE


def test_manual_mode_asks_for_routine():
    assert evaluate(f(cost=10), Profile(routine_auto_approve=False), 0).outcome == Outcome.ASK_CUSTOMER


def test_06_declining_safety_escalates_to_advisor():
    fx = decision_effects(Category.SAFETY, CustomerDecision.DECLINE)
    assert fx.escalate_to_advisor and fx.finding_status == "DECLINED"
    assert "safe to drive" in fx.customer_message  # warns, never claims safety


def test_declining_routine_does_not_escalate():
    assert not decision_effects(Category.ROUTINE, CustomerDecision.DECLINE).escalate_to_advisor


def test_approve_and_ask_effects():
    assert decision_effects(Category.SAFETY, CustomerDecision.APPROVE).approved
    assert decision_effects(Category.SAFETY, CustomerDecision.ASK).finding_status == "CLARIFICATION_REQUESTED"


def test_invalid_input_rejected():
    import pytest
    with pytest.raises(ValueError):
        evaluate(f(cost=0), P, 0)
```

### `backend/tests/test_verification.py`

```python
"""Acceptance tests 7-9: Proof-of-Repair verification rules."""
from app.policy import Category
from app.verification import (AFTER_PHOTO, ApprovedRepair, CompletionSubmission, VStatus,
                              find_duplicates, hamming_hex, verify_completion)

BRAKES = ApprovedRepair("BRAKE_PAD_FRONT", Category.SAFETY, True, 1800)


def sub(**kw):
    base = dict(component_code="BRAKE_PAD_FRONT", actual_cost_inr=1800, technician_confirmed=True,
                evidence_kinds=frozenset({AFTER_PHOTO}), part_number="ABC123", part_manufacturer="Brand X")
    base.update(kw)
    return CompletionSubmission(**base)


def test_all_checks_pass_is_documentation_complete():
    r = verify_completion(BRAKES, sub())
    assert r.status == VStatus.COMPLETE and all(r.checks.values())


def test_07_missing_after_photo_is_incomplete_submission():
    r = verify_completion(BRAKES, sub(evidence_kinds=frozenset()))
    assert r.status == VStatus.INCOMPLETE and not r.checks["evidence_complete"]


def test_missing_part_details_is_incomplete():
    assert verify_completion(BRAKES, sub(part_number=None)).status == VStatus.INCOMPLETE


def test_unconfirmed_completion_is_incomplete():
    assert verify_completion(BRAKES, sub(technician_confirmed=False)).status == VStatus.INCOMPLETE


def test_08_cost_2100_vs_1800_needs_additional_approval_of_300():
    r = verify_completion(BRAKES, sub(actual_cost_inr=2100))
    assert r.status == VStatus.ADDITIONAL and r.extra_authorization_inr == 300
    assert not r.checks["cost_matches"]


def test_lower_cost_is_fine_but_noted():
    r = verify_completion(BRAKES, sub(actual_cost_inr=1500))
    assert r.status == VStatus.COMPLETE and any("below" in x for x in r.reasons)


def test_different_component_needs_additional_approval():
    r = verify_completion(BRAKES, sub(component_code="BRAKE_ROTOR_FRONT"))
    assert r.status == VStatus.ADDITIONAL and not r.checks["repair_matches"]


def test_09_reused_image_is_review_required():
    h = "ffff0000ffff0000"
    r = verify_completion(BRAKES, sub(new_image_hashes=(h,), prior_image_hashes=("ffff0000ffff0001",)))
    assert r.status == VStatus.REVIEW and not r.checks["no_duplicate_images"]


def test_09b_same_photo_submitted_twice_in_one_submission():
    h = "abcdabcdabcdabcd"
    assert verify_completion(BRAKES, sub(new_image_hashes=(h, h))).status == VStatus.REVIEW


def test_different_images_pass():
    r = verify_completion(BRAKES, sub(new_image_hashes=("0000000000000000",),
                                      prior_image_hashes=("ffffffffffffffff",)))
    assert r.status == VStatus.COMPLETE


def test_unknown_part_number_is_review_required():
    assert verify_completion(BRAKES, sub(part_number="ZZZ999")).status == VStatus.REVIEW


def test_precedence_incomplete_beats_additional_and_review():
    r = verify_completion(BRAKES, sub(evidence_kinds=frozenset(), actual_cost_inr=2100, part_number="ZZZ999"))
    assert r.status == VStatus.INCOMPLETE and r.extra_authorization_inr == 300  # all reasons still reported


def test_precedence_additional_beats_review():
    r = verify_completion(BRAKES, sub(actual_cost_inr=2100, part_number="ZZZ999"))
    assert r.status == VStatus.ADDITIONAL


def test_hamming_and_duplicates_helpers():
    assert hamming_hex("0000000000000000", "000000000000000f") == 4
    assert find_duplicates(("0" * 16,), ("f" * 16,)) == []
```

### `backend/tests/test_audit.py`

```python
"""Acceptance test 10 at the pure level: tamper-evident chain."""
import copy

from app import audit


def make_chain(n=4):
    entries, prev = [], audit.GENESIS_HASH
    for i in range(1, n + 1):
        e = audit.build_entry(prev, i, "EVENT", {"i": i, "amount": 100 * i}, f"2026-12-01T10:00:0{i}+00:00")
        entries.append(e)
        prev = e["entry_hash"]
    return entries


def test_valid_chain_verifies():
    assert audit.verify_chain(make_chain())["ok"] is True


def test_editing_a_payload_breaks_at_that_entry():
    chain = make_chain()
    chain[1]["payload"]["amount"] = 1
    r = audit.verify_chain(chain)
    assert r["ok"] is False and r["first_bad_seq"] == 2


def test_removing_an_entry_is_detected():
    chain = make_chain()
    del chain[1]
    r = audit.verify_chain(chain)
    assert r["ok"] is False and r["first_bad_seq"] == 3


def test_reordering_is_detected():
    chain = make_chain()
    chain[1], chain[2] = chain[2], chain[1]
    assert audit.verify_chain(chain)["ok"] is False


def test_canonical_json_is_key_order_independent():
    assert audit.canonical_json({"a": 1, "b": 2}) == audit.canonical_json({"b": 2, "a": 1})


def test_known_limit_whole_chain_can_be_recomputed():
    """Documented limitation: someone with DB write access can rebuild a consistent chain."""
    chain = make_chain()
    forged, prev = [], audit.GENESIS_HASH
    for e in copy.deepcopy(chain):
        e["payload"]["amount"] = 0
        e = audit.build_entry(prev, e["seq"], e["event_type"], e["payload"], e["ts"])
        forged.append(e)
        prev = e["entry_hash"]
    assert audit.verify_chain(forged)["ok"] is True  # tamper-EVIDENT, not tamper-proof
```

### `backend/tests/test_explainer.py`

```python
"""Acceptance test 12: the AI explanation never blocks or endangers the demo."""
from app.explainer import explain, fallback_explanation

NOTE = "Front brake pads worn below the service limit."


def good_llm(note, title, cat):
    return {"summary": "Your front brake pads are worn.", "why_recommended": "The technician found them below the service limit.",
            "if_delayed": "Ask your advisor what delaying this could mean."}


def test_12_llm_down_uses_fallback():
    def broken(*a):
        raise TimeoutError("API unreachable")
    r = explain(NOTE, "Replace front brake pads", "safety", "BRAKE_PAD_FRONT", llm=broken)
    assert r["source"] == "fallback" and NOTE in r["why_recommended"]


def test_no_llm_uses_fallback():
    assert explain(NOTE, "Replace front brake pads", "safety")["source"] == "fallback"


def test_good_llm_output_accepted():
    assert explain(NOTE, "Replace front brake pads", "safety", "BRAKE_PAD_FRONT", llm=good_llm)["source"] == "llm"


def test_safe_to_drive_claim_rejected():
    bad = lambda n, t, c: {**good_llm(n, t, c), "summary": "Your brake pads are worn but it is safe to drive."}
    assert explain(NOTE, "Replace front brake pads", "safety", llm=bad)["source"] == "fallback"


def test_diagnosis_wording_rejected():
    bad = lambda n, t, c: {**good_llm(n, t, c), "why_recommended": "Our diagnosis shows pad wear."}
    assert explain(NOTE, "Replace front brake pads", "safety", llm=bad)["source"] == "fallback"


def test_invented_component_rejected():
    bad = lambda n, t, c: {**good_llm(n, t, c), "if_delayed": "Your engine could also be damaged."}
    assert explain(NOTE, "Replace front brake pads", "safety", llm=bad)["source"] == "fallback"


def test_schema_violation_falls_back():
    assert explain(NOTE, "Replace front brake pads", "safety", llm=lambda *a: {"summary": "only this"})["source"] == "fallback"


def test_fallback_passes_its_own_validator():
    from app.explainer import Explanation, validate_explanation
    fb = fallback_explanation("Replace front brake pads", NOTE, "safety")
    exp = Explanation(**{k: v for k, v in fb.items() if k != "source"})
    assert validate_explanation(exp, NOTE + " Replace front brake pads") == []
```

### `backend/tests/test_api.py`

```python
"""Acceptance tests 1-6, 10, 11 through the real API + database (SQLite in tests, Postgres in Docker)."""
V = "/visits/V-1001"

AIR = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
           technician_note="Cabin air filter is dirty.", category="routine",
           is_replacement=True, estimated_cost_inr=400, photo_count=1)
BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800, photo_count=2)


def post(client, body, **over):
    r = client.post(f"{V}/findings", json={**body, **over})
    assert r.status_code == 201, r.text
    return r.json()


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_01_02_03_running_total_across_findings(client):
    a = post(client, AIR)
    assert a["status"] == "AUTO_APPROVED" and a["repair_id"] == "RX-0001"
    b = post(client, AIR, estimated_cost_inr=500, component_code="WIPER_BLADES", title="Wiper blades")
    assert b["status"] == "AUTO_APPROVED"
    assert client.get(V).json()["running_total_inr"] == 900
    c = post(client, AIR, estimated_cost_inr=200, component_code="BULB", title="Bulb")
    assert c["status"] == "PENDING_APPROVAL" and "1100" in c["policy_reason"]
    assert client.get(V).json()["running_total_inr"] == 900  # pending does not count


def test_04_safety_always_asks(client):
    assert post(client, BRAKES, estimated_cost_inr=50)["status"] == "PENDING_APPROVAL"


def test_05_replacement_without_photo_blocked_then_allowed(client):
    assert post(client, AIR, photo_count=0)["status"] == "BLOCKED_NEEDS_PHOTOS"
    assert post(client, AIR, photo_count=1)["status"] == "AUTO_APPROVED"


def test_approval_counts_toward_total(client):
    b = post(client, BRAKES)
    r = client.post(f"/findings/{b['id']}/decision", json={"decision": "APPROVE"}).json()
    assert r["finding"]["status"] == "APPROVED" and r["finding"]["approved_amount_inr"] == 1800
    assert client.get(V).json()["running_total_inr"] == 1800


def test_06_declining_safety_alerts_advisor(client):
    b = post(client, BRAKES)
    r = client.post(f"/findings/{b['id']}/decision", json={"decision": "DECLINE"}).json()
    assert r["escalated_to_advisor"] is True and "safe to drive" in r["customer_message"]
    notes = client.get(f"{V}/notifications", params={"audience": "advisor"}).json()
    assert any("declined" in n["message"].lower() for n in notes)


def test_decision_on_finalised_finding_conflicts(client):
    a = post(client, AIR)  # already auto-approved
    assert client.post(f"/findings/{a['id']}/decision", json={"decision": "APPROVE"}).status_code == 409


def test_profile_update_changes_policy_and_is_audited(client):
    client.put(f"{V}/profile", json={"spend_limit_inr": 300})
    assert post(client, AIR)["status"] == "PENDING_APPROVAL"  # 400 > 300
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert "PROFILE_UPDATED" in events


def test_explanation_is_attached_and_never_claims_diagnosis(client):
    e = post(client, BRAKES)["explanation"]
    assert e["source"] in ("fallback", "llm") and "not a diagnosis" in e["limits"]


def test_10_tamper_test_detects_edit_at_exact_entry(client):
    post(client, AIR)
    post(client, BRAKES)
    assert client.get(f"{V}/audit/verify").json()["ok"] is True
    assert client.post("/demo/tamper/V-1001", params={"seq": 3}).json()["tampered_seq"] == 3
    r = client.get(f"{V}/audit/verify").json()
    assert r["ok"] is False and r["first_bad_seq"] == 3


def test_11_reset_restores_exact_seed_state(client):
    post(client, AIR)
    post(client, BRAKES)
    client.post("/demo/tamper/V-1001", params={"seq": 3})
    client.post("/demo/reset")
    v = client.get(V).json()
    assert v["findings"] == [] and v["running_total_inr"] == 0 and v["profile"]["spend_limit_inr"] == 1000
    assert len(client.get(f"{V}/audit").json()) == 2
    assert client.get(f"{V}/audit/verify").json()["ok"] is True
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
                       capture_output=True, text=True)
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
        b = subprocess.run([npm, "run", "build"], cwd=fe, capture_output=True, text=True, shell=(os.name == "nt"))
        check("Frontend builds", b.returncode == 0, b.stderr[-200:])
    else:
        print("SKIP  Frontend build (run `npm install` in frontend/ first, then re-run this script)")


if __name__ == "__main__":
    main()
    failed = [r for r in results if not r[1]]
    print("\n" + ("ALL CHECKS PASSED. Day 1 gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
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
    "preview": "vite preview"
  },
  "dependencies": {
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@vitejs/plugin-react": "^4.3.1",
    "vite": "^5.4.0"
  }
}
```

### `frontend/vite.config.js`

```javascript
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({ plugins: [react()], server: { port: 5173 } });
```

### `frontend/index.html`

```html
<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>REPAIRX</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
```

### `frontend/src/main.jsx`

```jsx
import React from "react";
import { createRoot } from "react-dom/client";
import App from "./App.jsx";
import "./styles.css";

createRoot(document.getElementById("root")).render(<App />);
```

### `frontend/src/api.js`

```javascript
// Single place for API calls. Person B: add new calls here so screens stay thin.
const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function req(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!res.ok) throw new Error(`${res.status} ${await res.text()}`);
  return res.json();
}

export const api = {
  health: () => req("/health"),
  reset: () => req("/demo/reset", { method: "POST" }),
  visit: (id) => req(`/visits/${id}`),
  updateProfile: (id, body) => req(`/visits/${id}/profile`, { method: "PUT", body: JSON.stringify(body) }),
  createFinding: (id, body) => req(`/visits/${id}/findings`, { method: "POST", body: JSON.stringify(body) }),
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

      <section className="card">
        <b>API:</b> {health.error ? <span className="bad">unreachable ({health.error})</span> : health.data ? <span className="ok">connected</span> : "checking..."}
        <button className="ghost" onClick={async () => { await api.reset(); visit.refresh(); }}>Reset demo</button>
      </section>

      <section className="card">
        <h2>{role} view (Day 1 scaffold)</h2>
        {visit.data ? (
          <>
            <p>Visit {visit.data.id} · {visit.data.vehicle}</p>
            <p>Consent profile: routine auto-approve = {String(visit.data.profile.routine_auto_approve)}, limit = ₹{visit.data.profile.spend_limit_inr}, safety work always asks.</p>
            <p>Running total of approved extras: ₹{visit.data.running_total_inr} · Findings: {visit.data.findings.length}</p>
            <p className="note">Next (Day 2+): replace this panel with the real {role} screen. See docs/API_CONTRACT.md.</p>
          </>
        ) : <p>Loading...</p>}
      </section>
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
.ok { color:#2f7d4f; font-weight:600; } .bad { color:var(--accent-dark); font-weight:600; }
.ghost { float:right; border:1px solid var(--accent); color:var(--accent); background:#fff; border-radius:8px; padding:6px 12px; cursor:pointer; }
.note { color:var(--muted); font-size:14px; }
```

### `backend/Dockerfile`

```dockerfile
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### `docker-compose.yml`

```yaml
services:
  db:
    image: postgres:16
    environment:
      POSTGRES_USER: repairx
      POSTGRES_PASSWORD: repairx
      POSTGRES_DB: repairx
    ports: ["5432:5432"]
    volumes: ["pgdata:/var/lib/postgresql/data"]
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U repairx"]
      interval: 3s
      timeout: 3s
      retries: 10

  backend:
    build: ./backend
    environment:
      DATABASE_URL: postgresql+psycopg://repairx:repairx@db:5432/repairx
      DEMO_MODE: "1"
    ports: ["8000:8000"]
    depends_on:
      db:
        condition: service_healthy
    volumes: ["./backend:/app"]
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  frontend:
    image: node:20
    working_dir: /app
    environment:
      VITE_API_URL: http://localhost:8000
    ports: ["5173:5173"]
    volumes: ["./frontend:/app"]
    command: sh -c "npm install && npm run dev"

volumes:
  pgdata:
```

### `.env.example`

```text
# Backend
DATABASE_URL=sqlite:///./repairx.db
DEMO_MODE=1
# Day 2 (Person C): LLM provider key goes here. NEVER commit the real key.
LLM_API_KEY=
# Frontend
VITE_API_URL=http://localhost:8000
```

### `.gitignore`

```text
node_modules/
dist/
__pycache__/
.pytest_cache/
*.db
.env
uploads/
```

### The three documents (create these too, exactly as shown)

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
````

### `docs/API_CONTRACT.md`

````markdown
# API contract (v0.1)

Base URL `http://localhost:8000`. JSON everywhere. Money = whole rupees (int). Timestamps = ISO-8601 UTC strings.
✅ = implemented and tested on Day 1. 🔜 = planned (owner, target day). Change this file when you change an endpoint.

## Enums
- `category`: `routine` | `safety`
- Finding `status`: `AUTO_APPROVED`, `PENDING_APPROVAL`, `APPROVED`, `DECLINED`, `CLARIFICATION_REQUESTED`, `BLOCKED_NEEDS_PHOTOS`
  🔜 `COMPLETION_SUBMITTED`, `ADDITIONAL_APPROVAL_PENDING`, `DOCUMENTED`
- `policy_outcome`: `AUTO_APPROVE` | `ASK_CUSTOMER` | `BLOCK_NEEDS_PHOTOS`
- Verification status: `Documentation Complete` | `Review Required` | `Additional Approval Required` | `Incomplete Submission`
- Audit `event_type`: `VISIT_CREATED`, `PROFILE_SET`, `PROFILE_UPDATED`, `FINDING_LOGGED`, `POLICY_EVALUATED`,
  `CUSTOMER_DECISION`, `ADVISOR_ESCALATION`; 🔜 `EVIDENCE_ADDED`, `COMPLETION_SUBMITTED`, `VERIFICATION_RESULT`, `EXTRA_APPROVAL_REQUESTED`

## ✅ Implemented
| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | `{status, demo_mode}` |
| POST | `/demo/reset` | Drop and reseed demo state. Returns `{visit_id, status}` |
| GET | `/visits/{id}` | Visit, `profile`, `running_total_inr`, `findings[]` |
| PUT | `/visits/{id}/profile` | Body (all optional): `spend_limit_inr`, `routine_auto_approve`, `replacement_requires_photos`. Audited. |
| POST | `/visits/{id}/findings` | Technician logs a finding; policy engine decides. 201 + finding |
| POST | `/findings/{id}/decision` | Customer `APPROVE` / `DECLINE` / `ASK`. 409 if not awaiting a decision |
| GET | `/visits/{id}/notifications?audience=` | `customer` / `technician` / `advisor` |
| GET | `/visits/{id}/audit` | Ordered chain entries |
| GET | `/visits/{id}/audit/verify` | `{ok, checked, first_bad_seq, reason}` |
| POST | `/demo/tamper/{id}?seq=3` | DEMO ONLY: silently edits one audit entry (for the live tamper test) |

### POST /visits/{id}/findings
Request
```json
{"component_code":"BRAKE_PAD_FRONT","title":"Replace front brake pads",
 "technician_note":"Front brake pads worn below service limit.",
 "category":"safety","is_replacement":true,"estimated_cost_inr":1800,"photo_count":2}
```
(`photo_count` is a Day-1 stand-in for uploaded evidence; Day 2 replaces it with real uploads.)
Response 201
```json
{"id":2,"repair_id":"RX-0002","status":"PENDING_APPROVAL","policy_outcome":"ASK_CUSTOMER",
 "policy_reason":"Safety-related work always needs the customer's approval.","approved_amount_inr":null,
 "explanation":{"summary":"...","why_recommended":"...","if_delayed":"...","limits":"...","source":"fallback"},
 "...": "other finding fields"}
```
### POST /findings/{id}/decision
Request `{"decision":"DECLINE","note":"optional"}` ->
`{"finding":{...},"escalated_to_advisor":true,"customer_message":"..."}`

### GET /visits/{id}/audit/verify
`{"ok":false,"checked":2,"first_bad_seq":3,"reason":"entry content does not match its hash (entry was altered)"}`

## 🔜 Planned
| Method | Path | Owner / day | Notes |
|---|---|---|---|
| POST | `/findings/{id}/evidence` | C / Day 2 | multipart `file`, `stage` (`finding`\|`completion`), `kind` (`finding_photo`, `after_photo`, `removed_part_photo`, `video`). Stores SHA-256 (+ perceptual hash Day 4). Replaces `photo_count`. Audited with the file hash. |
| POST | `/findings/{id}/completion` | A / Day 4 | `{component_code, actual_cost_inr, part_manufacturer, part_number, technician_confirmed}`. Runs `verify_completion`; stores a verification record; if `Additional Approval Required` creates an extra-approval request for the difference. |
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
````
