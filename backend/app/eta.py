"""Rules-based ETA. PURE and deterministic: no AI, no hidden state.

It is an ESTIMATE from simple rules, not a promise. The simulation flags ("part delayed", "customer slow") come from
the audit log, so every change is recorded and tamper-evident.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta

# Minutes of workshop time per component (SIMULATED demo values).
BASE_MINUTES = {"BRAKE_PAD_FRONT": 180, "CABIN_AIR_FILTER": 30}
DEFAULT_MINUTES = 90
APPROVAL_WAIT_MIN = 30          # assumed time for the customer to answer one approval
CUSTOMER_SLOW_EXTRA_MIN = 120   # added when the customer is slow to respond
PART_DELAY_MIN = 1440           # added (once) when a replacement part is delayed: 24 hours

# Finding statuses that count as work still to do, or waiting for the customer.
OPEN_WORK = {"AUTO_APPROVED", "APPROVED", "COMPLETION_INCOMPLETE", "COMPLETION_REVIEW", "EXTRA_DECLINED"}
WAITING = {"PENDING_APPROVAL", "CLARIFICATION_REQUESTED", "ADDITIONAL_APPROVAL_PENDING"}

SIM_EVENTS = ("part_delayed", "part_arrived", "customer_slow", "customer_replied", "clear")


@dataclass(frozen=True)
class EtaFinding:
    component_code: str
    status: str
    is_replacement: bool


@dataclass(frozen=True)
class SimFlags:
    part_delayed: bool = False
    customer_slow: bool = False


@dataclass
class EtaResult:
    state: str                    # no_work | on_track | waiting_customer | delayed | done
    minutes: int
    ready_at: str | None
    headline: str
    reasons: list = field(default_factory=list)


def flags_from_events(events: list[str]) -> SimFlags:
    """Replays simulation events in order; the last event for each flag wins."""
    part = slow = False
    for e in events:
        if e == "part_delayed":
            part = True
        elif e == "part_arrived":
            part = False
        elif e == "customer_slow":
            slow = True
        elif e == "customer_replied":
            slow = False
        elif e == "clear":
            part = slow = False
    return SimFlags(part, slow)


def fmt_minutes(m: int) -> str:
    if m < 60:
        return f"{m} min"
    h, rest = divmod(m, 60)
    if h >= 24:
        d, h = divmod(h, 24)
        return f"{d} d {h} h" if h else f"{d} d"
    return f"{h} h {rest} min" if rest else f"{h} h"


def estimate_eta(findings: list[EtaFinding], flags: SimFlags, now: datetime) -> EtaResult:
    open_items = [f for f in findings if f.status in OPEN_WORK]
    waiting = [f for f in findings if f.status in WAITING]
    documented = [f for f in findings if f.status == "DOCUMENTED"]
    active = open_items + waiting

    if not active:
        if documented:
            return EtaResult("done", 0, None, "All approved work is documented.", ["No work is left to do."])
        return EtaResult("no_work", 0, None, "No approved work yet.", ["Nothing has been approved, so there is nothing to estimate."])

    reasons: list[str] = []
    minutes = 0
    for f in active:
        m = BASE_MINUTES.get(f.component_code, DEFAULT_MINUTES)
        minutes += m
        reasons.append(f"{f.component_code}: {fmt_minutes(m)} of workshop time" + (" (if approved)" if f in waiting else "") + ".")
    if waiting:
        wait = APPROVAL_WAIT_MIN * len(waiting)
        minutes += wait
        reasons.append(f"Waiting for {len(waiting)} customer approval(s): {fmt_minutes(wait)} allowed.")

    delayed = False
    if flags.part_delayed:
        if any(f.is_replacement for f in active):
            minutes += PART_DELAY_MIN
            delayed = True
            reasons.append(f"Part delayed (simulated): +{fmt_minutes(PART_DELAY_MIN)} for replacement parts.")
        else:
            reasons.append("Part-delay simulation is on, but no replacement is pending, so the time is unchanged.")
    if flags.customer_slow:
        if waiting:
            minutes += CUSTOMER_SLOW_EXTRA_MIN
            delayed = True
            reasons.append(f"Customer slow to respond (simulated): +{fmt_minutes(CUSTOMER_SLOW_EXTRA_MIN)}.")
        else:
            reasons.append("Slow-customer simulation is on, but nothing is waiting for the customer, so the time is unchanged.")

    state = "delayed" if delayed else ("waiting_customer" if waiting else "on_track")
    ready = (now + timedelta(minutes=minutes)).isoformat()
    headline = {"delayed": "Delayed", "waiting_customer": "Waiting for your approval", "on_track": "On track"}[state]
    return EtaResult(state, minutes, ready, f"{headline}: about {fmt_minutes(minutes)} to finish.", reasons)
