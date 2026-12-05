"""Day 5: repair record report, rules-based ETA and the ETA simulation buttons.

Read-only report: it only READS what Days 1-4 stored. The only write here is the demo simulation, which is
recorded in the audit chain like any other event."""
import os
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from . import audit, services
from .db import get_db
from .eta import SIM_EVENTS, EtaFinding, estimate_eta, flags_from_events, fmt_minutes
from .models import Completion, Decision, Evidence, Finding, VerificationRecord, Visit

router = APIRouter()

DISCLAIMER = ("Documented, not independently certified. REPAIRX records what was approved, what was submitted and what "
              "was checked. It does not inspect the vehicle or certify the repair.")

STATUS_LABEL = {
    "DOCUMENTED": "Documentation Complete",
    "COMPLETION_REVIEW": "Review Required",
    "ADDITIONAL_APPROVAL_PENDING": "Additional Approval Required",
    "COMPLETION_INCOMPLETE": "Incomplete Submission",
    "AUTO_APPROVED": "Approved by your rules, work not documented yet",
    "APPROVED": "Approved by you, work not documented yet",
    "PENDING_APPROVAL": "Waiting for customer approval",
    "CLARIFICATION_REQUESTED": "Customer question open",
    "DECLINED": "Declined by customer",
    "EXTRA_DECLINED": "Extra charge declined, corrected bill needed",
    "BLOCKED_NEEDS_PHOTOS": "Blocked: photos needed",
    "DRAFT": "Draft",
}


class SimBody(BaseModel):
    event: Literal["part_delayed", "part_arrived", "customer_slow", "customer_replied", "clear"]


def _visit_or_404(db: Session, visit_id: str) -> Visit:
    v = db.get(Visit, visit_id)
    if not v:
        raise HTTPException(404, "visit not found")
    return v


def _compute_eta(db: Session, visit: Visit) -> dict:
    entries = services.audit_entries_as_dicts(db, visit.id)
    events = [e["payload"].get("event") for e in entries if e["event_type"] == "ETA_SIMULATION"]
    flags = flags_from_events([e for e in events if e in SIM_EVENTS])
    items = [EtaFinding(f.component_code, f.status, f.is_replacement) for f in visit.findings]
    r = estimate_eta(items, flags, datetime.now(timezone.utc))
    return {"state": r.state, "minutes": r.minutes, "ready_at": r.ready_at, "headline": r.headline,
            "reasons": r.reasons, "simulation": {"part_delayed": flags.part_delayed, "customer_slow": flags.customer_slow},
            "note": "An estimate from simple rules, not a promise."}


def _ev(e: Evidence) -> dict:
    return {"id": e.id, "kind": e.kind, "stage": e.stage, "filename": e.filename, "sha256": e.sha256,
            "url": f"/evidence/{e.id}/file", "uploaded_at": e.uploaded_at}


def _repair(db: Session, f: Finding) -> dict:
    comp = db.scalars(select(Completion).where(Completion.finding_id == f.id).order_by(Completion.id.desc()).limit(1)).first()
    ver = db.scalars(select(VerificationRecord).where(VerificationRecord.finding_id == f.id)
                     .order_by(VerificationRecord.id.desc()).limit(1)).first()
    ev = db.scalars(select(Evidence).where(Evidence.finding_id == f.id).order_by(Evidence.id)).all()
    decisions = db.scalars(select(Decision).where(Decision.finding_id == f.id).order_by(Decision.id)).all()
    before = [_ev(e) for e in ev if e.stage == "finding"]
    after = [_ev(e) for e in ev if e.stage == "completion" and e.kind == "after_photo"]
    other = [_ev(e) for e in ev if e.stage == "completion" and e.kind != "after_photo"]
    actual = comp.actual_cost_inr if comp else None
    return {
        "repair_id": f.repair_id, "finding_id": f.id, "title": f.title, "component_code": f.component_code,
        "category": f.category, "is_replacement": f.is_replacement, "status": f.status,
        "status_label": STATUS_LABEL.get(f.status, f.status), "technician_note": f.technician_note,
        "explanation": f.explanation, "estimated_cost_inr": f.estimated_cost_inr,
        "approved_amount_inr": f.approved_amount_inr, "actual_cost_inr": actual,
        "cost_difference_inr": None if actual is None or f.approved_amount_inr is None else actual - f.approved_amount_inr,
        "part": None if not comp else {"manufacturer": comp.part_manufacturer, "part_number": comp.part_number},
        "technician_confirmed": bool(comp and comp.technician_confirmed),
        "before_photos": before, "after_photos": after, "other_evidence": other,
        "decisions": [{"actor": d.actor, "decision": d.decision, "amount_inr": d.amount_inr, "note": d.note,
                       "created_at": d.created_at} for d in decisions],
        "verification": None if not ver else {"status": ver.status, "reasons": ver.reasons, "checks": ver.checks,
                                              "extra_authorization_inr": ver.extra_authorization_inr},
    }


@router.get("/visits/{visit_id}/report")
def visit_report(visit_id: str, db: Session = Depends(get_db)):
    v = _visit_or_404(db, visit_id)
    repairs = [_repair(db, f) for f in v.findings if f.status != "DRAFT"]
    documented = [r for r in repairs if r["status"] == "DOCUMENTED"]
    chain = audit.verify_chain(services.audit_entries_as_dicts(db, visit_id))
    intact = bool(chain.get("ok"))
    return {
        "visit": {"id": v.id, "customer_name": v.customer_name, "vehicle": v.vehicle},
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "disclaimer": DISCLAIMER,
        "repairs": repairs,
        "totals": {
            "approved_total_inr": services.running_total(db, visit_id),
            "actual_documented_total_inr": sum(r["actual_cost_inr"] or 0 for r in documented),
            "documented_count": len(documented),
            "open_count": len(repairs) - len(documented),
        },
        "integrity": {"ok": intact, "entries": chain.get("entries", len(services.audit_entries_as_dicts(db, visit_id))),
                      "first_bad_seq": chain.get("first_bad_seq"),
                      "statement": ("The record's hash chain is intact: no entry was altered after it was written. "
                                    "This does not prove the repair was done." if intact else
                                    f"The record was altered at entry {chain.get('first_bad_seq')}. Do not rely on this report.")},
        "eta": _compute_eta(db, v),
    }


@router.get("/visits/{visit_id}/eta")
def visit_eta(visit_id: str, db: Session = Depends(get_db)):
    return _compute_eta(db, _visit_or_404(db, visit_id))


@router.post("/visits/{visit_id}/simulate")
def simulate(visit_id: str, body: SimBody, db: Session = Depends(get_db)):
    """DEMO ONLY: switches the 'part delayed' / 'customer slow' simulation. Recorded in the audit chain."""
    if os.getenv("DEMO_MODE", "1") != "1":
        raise HTTPException(403, "demo mode disabled")
    v = _visit_or_404(db, visit_id)
    before = _compute_eta(db, v)
    services.append_audit(db, visit_id, "ETA_SIMULATION", {"event": body.event})
    db.flush()
    after = _compute_eta(db, v)
    if after["minutes"] != before["minutes"] or after["state"] != before["state"]:
        msg = f"Update on your visit (simulated event: {body.event.replace('_', ' ')}). {after['headline']}"
        services.notify(db, visit_id, "customer", msg)
        services.notify(db, visit_id, "technician", f"ETA changed to about {fmt_minutes(after['minutes'])} ({body.event.replace('_', ' ')}).")
    db.commit()
    return after
