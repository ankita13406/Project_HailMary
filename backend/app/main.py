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
from .report import router as report_router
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


app = FastAPI(title="REPAIRX API", version="0.5.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.include_router(report_router)   # Day 5: report, ETA, simulation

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
