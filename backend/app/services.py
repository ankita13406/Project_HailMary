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
