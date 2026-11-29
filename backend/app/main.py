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