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
