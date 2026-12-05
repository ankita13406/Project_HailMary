# REPAIRX Day 5: repair record report, rules-based ETA with simulation buttons, the 12 acceptance tests as one table

**Today is Saturday 5 December (deadline Monday 7 December).** The feature freeze has passed, so Day 5 is built to be **additive and removable**:
all backend code is in two NEW files (`eta.py`, `report.py`) plus a **2-line change** in `main.py`. Nothing from Days 1 to 4 is rewritten.
**Gate:** `pytest -q` shows **74 passed** if you only had the files in the Day 4 guide, or more on your machine (it also counts your Day 1 to 3 tests), `python scripts\acceptance_12.py` shows **12 of 12, twice in a row**, `python scripts\verify_all.py` shows `ALL CHECKS PASSED`, and the browser checks below work.

## What changes
- **Repair record** (`GET /visits/{id}/report` and a "Repair record" button): before and after photos side by side, approved vs actual cost, the five checks, who decided what, the line "Documented, not independently certified", and a live integrity line that turns red ("altered at entry N") after the tamper test. **Print / save as PDF** uses the browser print dialog, and menus and buttons are hidden in print.
- **Rules-based ETA** (`GET /visits/{id}/eta`, an "Estimated ready time" panel): plain rules, no AI. Brake pads 180 min, cabin filter 30 min, other work 90 min, plus 30 min for each approval waiting.
- **Simulation buttons** (demo mode only): *Part delayed* (+24 h, only if a replacement is pending), *Customer slow to respond* (+2 h, only if someone is waiting), and the matching undo buttons. Each press is written to the audit chain, tells the customer and technician, and is cleared by Reset.
- **The 12 acceptance tests as one table:** `scripts/acceptance_12.py` (over real HTTP, on a temporary database) and `tests/test_acceptance_12.py` (the same 12 in pytest).
- **Not built, on purpose:** the dispute flow. It is outside your five demo scenes.

## Step by step
### Step 1: save your work
```powershell
cd "D:\Tek Qubit\repairx"
git status
```
Day 4 must be committed first. Then make a branch: `git checkout -b day5-report`.

### Step 2: apply this guide
Save it next to `extract_guide.py` as `REPAIRX_Day5_Guide.md`, then:
```powershell
python extract_guide.py REPAIRX_Day5_Guide.md --force
git status
```
**Verify:** 17 files changed or added (10 new, 7 changed). Ignore the closing "Expected 32 files" line.
If you have changed `main.py` since Day 4 and do not want it overwritten, skip it and add by hand only these two lines:
1. Under the other imports: `from .report import router as report_router`
2. Right after the `app.add_middleware(...)` line: `app.include_router(report_router)`

### Step 3: run everything (stop your API first)
```powershell
python scripts\acceptance_12.py
python scripts\acceptance_12.py
python scripts\verify_all.py
```
**Verify:** the table shows 12 PASS both times. `verify_all.py` ends with `ALL CHECKS PASSED` (the commit warning is fine until Step 5). If any line says FAIL, do not commit: send me that line and the indented `->` line under it.

### Step 4: check it in the browser (about 15 minutes)
Start the API and the frontend, open three windows (`?role=customer`, `?role=technician`, `?role=advisor`), press **Reset demo**.

| Do this | Expect |
|---|---|
| Reset. Look at any window | "ESTIMATED READY TIME" panel says "No approved work yet" |
| Technician: brake pads with a photo, send. Customer: Approve | Panel: "On track: about 3 h to finish" |
| Technician: press **Part delayed** | "Delayed: about 1 d 3 h to finish"; the customer's notification list says there is an update; technician sees "ETA changed" |
| Press **Part arrived** | Back to "On track: about 3 h" |
| Technician: after photo (a DIFFERENT photo), cost 1800, part Brand X / ABC123, confirm, submit | Documentation Complete. Panel: "All approved work is documented" |
| Customer: **Repair record** | "SAMPLE REPAIR RECORD", before and after photos, APPROVED ₹1800, ACTUAL ₹1800, five checks ticked, the not-certified banner, green "record's hash chain is intact" |
| Any window: tamper with entry 3, then Repair record | Red "The record was altered at entry 3" |
| Click **Print / save as PDF** | The preview shows only the record: no header, status bar or buttons |
| Reset. Repeat with final cost 2100 and a new after photo | Record shows DIFFERENCE +₹300 and Additional Approval Required. After the customer approves the extra: Documentation Complete, APPROVED TOTAL ₹2100 |
| Make the browser window narrow (phone width) | The photos stack, nothing runs off the screen |

If anything differs, send me the row and a screenshot, and do not commit.

### Step 5: commit only when Steps 3 and 4 pass
```powershell
git add .
git commit -m "Day 5: repair record, rules-based ETA, simulation buttons, 12-test table"
git push -u origin day5-report
```
Open a pull request and merge when the tests pass. Then re-run `python scripts\verify_all.py` on `main`, and only then tag: `git tag day5-verified ; git push --tags`.

## Say these out loud in Q&A
- **"Is this a certification?"** No. The record documents what was approved, submitted and checked. The banner says so.
- **"Is the ETA AI?"** No. It is a few fixed rules, and the numbers are simulated demo values. It is an estimate, not a promise.
- **"What do the buttons do?"** They simulate a late part and a slow customer so you can see the estimate move. They only exist in demo mode.
- **"Can the record be edited?"** Anyone with database write access can edit it. The integrity line shows when it was edited. It is tamper-evident, not tamper-proof.

## If you are short on time
Keep the acceptance table and the report. To cut the ETA panel, remove the `<EtaPanel .../>` line from `App.jsx`. To cut the report, remove the `<ReportView .../>` line and the "Repair record" button. The backend can stay as it is. Update slide 6 to list only what you showed.

## 5. All the code

## New files

### `backend/app/eta.py`

```python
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
```

### `backend/app/report.py`

```python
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
```

### `backend/tests/test_eta.py`

```python
"""Day 5: the rules-based ETA is a pure function, so every rule is tested directly."""
from datetime import datetime, timezone

from app.eta import (APPROVAL_WAIT_MIN, CUSTOMER_SLOW_EXTRA_MIN, PART_DELAY_MIN, EtaFinding, SimFlags,
                     estimate_eta, flags_from_events, fmt_minutes)

NOW = datetime(2026, 12, 7, 9, 0, tzinfo=timezone.utc)
BRAKES = lambda status="APPROVED": EtaFinding("BRAKE_PAD_FRONT", status, True)
FILTER = lambda status="AUTO_APPROVED": EtaFinding("CABIN_AIR_FILTER", status, True)


def test_nothing_approved_means_no_estimate():
    r = estimate_eta([], SimFlags(), NOW)
    assert r.state == "no_work" and r.minutes == 0 and r.ready_at is None


def test_everything_documented_is_done():
    r = estimate_eta([BRAKES("DOCUMENTED")], SimFlags(), NOW)
    assert r.state == "done" and r.ready_at is None


def test_declined_blocked_and_draft_work_is_not_counted():
    r = estimate_eta([BRAKES("DECLINED"), FILTER("BLOCKED_NEEDS_PHOTOS"), FILTER("DRAFT")], SimFlags(), NOW)
    assert r.state == "no_work"


def test_open_work_adds_base_minutes_in_order():
    r = estimate_eta([FILTER(), BRAKES()], SimFlags(), NOW)
    assert r.state == "on_track" and r.minutes == 30 + 180
    assert r.ready_at.startswith("2026-12-07T12:30")


def test_unknown_component_uses_the_default():
    r = estimate_eta([EtaFinding("WIPER_BLADES", "APPROVED", False)], SimFlags(), NOW)
    assert r.minutes == 90


def test_waiting_for_customer_adds_an_approval_allowance():
    r = estimate_eta([BRAKES("PENDING_APPROVAL")], SimFlags(), NOW)
    assert r.state == "waiting_customer" and r.minutes == 180 + APPROVAL_WAIT_MIN


def test_part_delay_adds_24_hours_once_even_with_two_replacements():
    r = estimate_eta([BRAKES(), FILTER()], SimFlags(part_delayed=True), NOW)
    assert r.state == "delayed" and r.minutes == 210 + PART_DELAY_MIN


def test_part_delay_without_a_replacement_changes_nothing_and_says_so():
    r = estimate_eta([EtaFinding("WIPER_BLADES", "APPROVED", False)], SimFlags(part_delayed=True), NOW)
    assert r.state == "on_track" and r.minutes == 90
    assert any("unchanged" in x for x in r.reasons)


def test_customer_slow_only_matters_when_someone_is_waiting():
    waiting = estimate_eta([BRAKES("PENDING_APPROVAL")], SimFlags(customer_slow=True), NOW)
    assert waiting.state == "delayed" and waiting.minutes == 180 + APPROVAL_WAIT_MIN + CUSTOMER_SLOW_EXTRA_MIN
    idle = estimate_eta([BRAKES()], SimFlags(customer_slow=True), NOW)
    assert idle.state == "on_track" and idle.minutes == 180 and any("unchanged" in x for x in idle.reasons)


def test_events_replay_in_order_and_clear_resets_both():
    assert flags_from_events(["part_delayed"]) == SimFlags(True, False)
    assert flags_from_events(["part_delayed", "part_arrived"]) == SimFlags(False, False)
    assert flags_from_events(["customer_slow", "part_delayed", "clear"]) == SimFlags(False, False)
    assert flags_from_events(["customer_slow", "customer_replied", "part_delayed"]) == SimFlags(True, False)


def test_minutes_are_formatted_for_people():
    assert fmt_minutes(30) == "30 min" and fmt_minutes(180) == "3 h" and fmt_minutes(210) == "3 h 30 min"
    assert fmt_minutes(1440) == "1 d" and fmt_minutes(1650) == "1 d 3 h"
```

### `backend/tests/test_api_report.py`

```python
"""Day 5: the repair record report, the ETA endpoint and the simulation buttons, with real uploaded images."""
from .imaging import photo
from .test_api_completion import AIR, BRAKES, GOOD, V, approved, complete, notes, upload


def report(client):
    r = client.get(f"{V}/report")
    assert r.status_code == 200, r.text
    return r.json()


def documented_brakes(client, cost=1800):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    r = complete(client, f["id"], actual_cost_inr=cost)
    assert r.json()["verification"]["status"] == "Documentation Complete", r.text
    return f



def test_empty_visit_report(client):
    r = report(client)
    assert r["repairs"] == [] and r["totals"]["approved_total_inr"] == 0
    assert r["integrity"]["ok"] is True and r["eta"]["state"] == "no_work"
    assert "not independently certified" in r["disclaimer"]


def test_report_unknown_visit_is_404(client):
    assert client.get("/visits/NOPE/report").status_code == 404
    assert client.get("/visits/NOPE/eta").status_code == 404


def test_report_numbers_match_the_database(client):
    f = documented_brakes(client)
    approved(client, AIR, seed=7)                       # a second, auto-approved, not yet documented
    r = report(client)
    brakes = next(x for x in r["repairs"] if x["finding_id"] == f["id"])
    visit = client.get(V).json()
    assert brakes["approved_amount_inr"] == 1800 and brakes["actual_cost_inr"] == 1800 and brakes["cost_difference_inr"] == 0
    assert brakes["status_label"] == "Documentation Complete" and brakes["verification"]["status"] == "Documentation Complete"
    assert brakes["part"] == {"manufacturer": "Brand X", "part_number": "ABC123"}
    assert r["totals"]["approved_total_inr"] == visit["running_total_inr"] == 2200
    assert r["totals"]["actual_documented_total_inr"] == 1800
    assert (r["totals"]["documented_count"], r["totals"]["open_count"]) == (1, 1)
    assert len(r["repairs"]) == len(visit["findings"])


def test_report_has_before_and_after_photos_that_can_be_downloaded(client):
    f = documented_brakes(client)
    brakes = report(client)["repairs"][0]
    assert len(brakes["before_photos"]) == 1 and len(brakes["after_photos"]) == 1
    assert brakes["before_photos"][0]["sha256"] != brakes["after_photos"][0]["sha256"]
    got = client.get(brakes["after_photos"][0]["url"])
    assert got.status_code == 200 and got.headers["content-type"] == "image/png"


def test_report_shows_the_cost_overrun_and_what_the_customer_decided(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"], actual_cost_inr=2100)
    r = report(client)["repairs"][0]
    assert r["status_label"] == "Additional Approval Required"
    assert r["verification"]["extra_authorization_inr"] == 300 and r["cost_difference_inr"] == 300
    client.post(f"/findings/{f['id']}/extra-decision", json={"decision": "APPROVE"})
    r = report(client)
    assert r["repairs"][0]["status_label"] == "Documentation Complete"
    assert r["totals"]["approved_total_inr"] == 2100
    assert any(d["decision"] == "EXTRA_APPROVE" for d in r["repairs"][0]["decisions"])


def test_report_does_not_list_drafts(client):
    client.post(f"{V}/findings", json={**BRAKES, "submit": False})
    assert report(client)["repairs"] == []


def test_report_reads_but_never_changes_anything(client):
    documented_brakes(client)
    before = client.get(f"{V}/audit").json()
    report(client); report(client)
    assert client.get(f"{V}/audit").json() == before


def test_tampering_shows_in_the_report(client):
    documented_brakes(client)
    assert report(client)["integrity"]["ok"] is True
    client.post("/demo/tamper/V-1001?seq=3")
    i = report(client)["integrity"]
    assert i["ok"] is False and i["first_bad_seq"] == 3 and "altered at entry 3" in i["statement"]


# ---- ETA and simulation ----
def test_eta_follows_the_workflow(client):
    assert client.get(f"{V}/eta").json()["state"] == "no_work"
    f = approved(client)
    e = client.get(f"{V}/eta").json()
    assert e["state"] == "on_track" and e["minutes"] == 180 and e["ready_at"]
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"])
    assert client.get(f"{V}/eta").json()["state"] == "done"


def test_part_delayed_button_moves_the_eta_by_24_hours_and_tells_both_people(client):
    approved(client)
    r = client.post(f"{V}/simulate", json={"event": "part_delayed"})
    assert r.status_code == 200
    e = r.json()
    assert e["state"] == "delayed" and e["minutes"] == 180 + 1440 and e["simulation"]["part_delayed"] is True
    assert any("Delayed" in m for m in notes(client, "customer"))
    assert any("ETA changed" in m for m in notes(client, "technician"))
    back = client.post(f"{V}/simulate", json={"event": "part_arrived"}).json()
    assert back["state"] == "on_track" and back["minutes"] == 180


def test_customer_slow_button_only_bites_when_the_customer_is_being_waited_on(client):
    d = client.post(f"{V}/findings", json={**BRAKES, "submit": False}).json()
    upload(client, d["id"], photo(1), "finding", "finding_photo")
    client.post(f"/findings/{d['id']}/submit")                              # now PENDING_APPROVAL
    e = client.post(f"{V}/simulate", json={"event": "customer_slow"}).json()
    assert e["state"] == "delayed" and e["minutes"] == 180 + 30 + 120
    client.post(f"/findings/{d['id']}/decision", json={"decision": "APPROVE"})
    after = client.get(f"{V}/eta").json()
    assert after["state"] == "on_track" and after["minutes"] == 180            # nobody is waiting any more


def test_simulation_is_recorded_in_the_audit_chain_and_the_chain_stays_valid(client):
    approved(client)
    client.post(f"{V}/simulate", json={"event": "part_delayed"})
    assert any(e["event_type"] == "ETA_SIMULATION" for e in client.get(f"{V}/audit").json())
    assert client.get(f"{V}/audit/verify").json()["ok"] is True


def test_reset_clears_the_simulation(client):
    approved(client)
    client.post(f"{V}/simulate", json={"event": "part_delayed"})
    client.post("/demo/reset")
    assert client.get(f"{V}/eta").json()["simulation"] == {"part_delayed": False, "customer_slow": False}


def test_unknown_simulation_event_is_rejected(client):
    assert client.post(f"{V}/simulate", json={"event": "meteor"}).status_code == 422


def test_simulation_is_blocked_when_demo_mode_is_off(client, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "0")
    assert client.post(f"{V}/simulate", json={"event": "part_delayed"}).status_code == 403
```

### `backend/tests/test_acceptance_12.py`

```python
"""THE 12 ACCEPTANCE TESTS from the plan, one test per number, all at API level with real uploaded images.
Run just these with:  pytest -q tests/test_acceptance_12.py -v"""
import os

import pytest

from app import evidence as ev

from .imaging import photo, resized
from .test_api_completion import AIR, BRAKES, GOOD, V, approved, complete, notes, upload


def routine(client, cost, code, seed):
    """A routine replacement finding with a real photo, submitted through the consent policy."""
    d = client.post(f"{V}/findings", json={**AIR, "estimated_cost_inr": cost, "component_code": code,
                                           "title": f"Item {code}", "submit": False}).json()
    upload(client, d["id"], photo(seed), "finding", "finding_photo")
    return client.post(f"/findings/{d['id']}/submit").json()


def total(client):
    return client.get(V).json()["running_total_inr"]


def test_a01_routine_400_is_auto_approved(client):
    f = routine(client, 400, "CABIN_AIR_FILTER", 1)
    assert f["status"] == "AUTO_APPROVED" and f["approved_amount_inr"] == 400 and total(client) == 400


def test_a02_further_500_routine_is_auto_approved_total_900(client):
    routine(client, 400, "CABIN_AIR_FILTER", 1)
    f = routine(client, 500, "WIPER_BLADES", 2)
    assert f["status"] == "AUTO_APPROVED" and total(client) == 900


def test_a03_further_200_routine_goes_to_customer_because_total_would_be_1100(client):
    routine(client, 400, "CABIN_AIR_FILTER", 1)
    routine(client, 500, "WIPER_BLADES", 2)
    f = routine(client, 200, "BULB", 3)
    assert f["status"] == "PENDING_APPROVAL" and f["approved_amount_inr"] is None
    assert total(client) == 900                      # pending money is not counted


def test_a04_50_rupee_safety_item_still_asks_the_customer(client):
    d = client.post(f"{V}/findings", json={**BRAKES, "estimated_cost_inr": 50, "submit": False}).json()
    upload(client, d["id"], photo(4), "finding", "finding_photo")
    assert client.post(f"/findings/{d['id']}/submit").json()["status"] == "PENDING_APPROVAL"


def test_a05_replacement_without_a_photo_is_blocked_then_allowed_once_a_photo_is_uploaded(client):
    d = client.post(f"{V}/findings", json={**BRAKES, "submit": False}).json()
    blocked = client.post(f"/findings/{d['id']}/submit").json()
    assert blocked["status"] == "BLOCKED_NEEDS_PHOTOS"
    upload(client, d["id"], photo(5), "finding", "finding_photo")
    assert client.post(f"/findings/{d['id']}/submit").json()["status"] == "PENDING_APPROVAL"


def test_a06_declining_a_safety_item_alerts_the_advisor(client):
    d = client.post(f"{V}/findings", json={**BRAKES, "submit": False}).json()
    upload(client, d["id"], photo(6), "finding", "finding_photo")
    client.post(f"/findings/{d['id']}/submit")
    r = client.post(f"/findings/{d['id']}/decision", json={"decision": "DECLINE"}).json()
    assert r["escalated_to_advisor"] is True
    assert any("declined" in m for m in notes(client, "advisor"))
    assert any(e["event_type"] == "ADVISOR_ESCALATION" for e in client.get(f"{V}/audit").json())


def test_a07_completion_with_no_after_photo_is_incomplete_submission(client):
    f = approved(client)
    v = complete(client, f["id"]).json()["verification"]
    assert v["status"] == "Incomplete Submission" and any("after_photo" in x for x in v["reasons"])


def test_a08_final_cost_2100_against_1800_needs_additional_approval_for_300(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    r = complete(client, f["id"], actual_cost_inr=2100).json()
    assert r["verification"]["status"] == "Additional Approval Required"
    assert r["verification"]["extra_authorization_inr"] == 300
    assert total(client) == 1800                     # the extra 300 is not counted until the customer approves
    assert any("300" in m for m in notes(client, "customer"))


@pytest.mark.parametrize("make", [lambda: photo(1), lambda: resized(1, 0.5)], ids=["same photo", "50% resized copy"])
def test_a09_duplicate_or_resized_copy_of_an_earlier_photo_is_review_required(client, make):
    f = approved(client, seed=1)
    upload(client, f["id"], make(), "completion", "after_photo")
    v = complete(client, f["id"]).json()["verification"]
    assert v["status"] == "Review Required" and v["checks"]["no_duplicate_images"] is False


def test_a10_editing_one_audit_row_makes_verification_fail_at_that_entry(client):
    approved(client)
    assert client.get(f"{V}/audit/verify").json()["ok"] is True
    client.post("/demo/tamper/V-1001?seq=4")
    bad = client.get(f"{V}/audit/verify").json()
    assert bad["ok"] is False and bad["first_bad_seq"] == 4


def test_a11_reset_restores_the_seed_data_exactly(client):
    def seed_state():
        v = client.get(V).json()
        return {"visit": (v["id"], v["customer_name"], v["vehicle"]), "profile": v["profile"], "findings": v["findings"],
                "total": v["running_total_inr"], "notes": client.get(f"{V}/notifications").json(),
                "audit": [(e["seq"], e["event_type"], e["payload"]) for e in client.get(f"{V}/audit").json()],
                "verify_ok": client.get(f"{V}/audit/verify").json()["ok"]}
    fresh = seed_state()
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"], actual_cost_inr=2100)
    client.put(f"{V}/profile", json={"spend_limit_inr": 300})
    client.post(f"{V}/simulate", json={"event": "part_delayed"})
    assert seed_state() != fresh
    client.post("/demo/reset")
    assert seed_state() == fresh
    assert [e[1] for e in fresh["audit"]] == ["VISIT_CREATED", "PROFILE_SET"]
    leftovers = [n for n in os.listdir(ev.upload_dir()) if n.startswith("finding_")] if os.path.isdir(ev.upload_dir()) else []
    assert leftovers == []                           # uploaded files are removed too


def test_a12_with_the_llm_unreachable_the_fallback_explanation_still_appears(client, monkeypatch):
    class Unreachable:                               # any use of the model raises, like a dead network
        def __getattr__(self, name):
            raise ConnectionError("model unreachable")
        def __call__(self, *a, **k):
            raise ConnectionError("model unreachable")
    monkeypatch.setattr("app.main.get_llm", lambda: Unreachable())
    d = client.post(f"{V}/findings", json={**AIR, "submit": False}).json()
    x = d["explanation"]
    assert x and x["source"] == "fallback" and x["summary"]
```

### `scripts/acceptance_12.py`

```python
"""The 12 acceptance tests as one table, over real HTTP, on a temporary database (never yours).
Run from the repo root with the backend venv active:   python scripts/acceptance_12.py
Run it TWICE IN A ROW on the machine you present from: the gate is 12 of 12, twice.
Needs Pillow (pip install -r backend/requirements.txt). Exit code 0 only if all 12 pass."""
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
PORT = int(os.getenv("ACCEPTANCE_PORT", "8770"))
BASE = f"http://127.0.0.1:{PORT}"
V = "/visits/V-1001"
rows = []


def call(method, path, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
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
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode())


def png(seed, scale=1.0):
    from PIL import Image, ImageDraw
    r = random.Random(seed)
    im = Image.new("RGB", (320, 240), (r.randint(40, 200),) * 3)
    d = ImageDraw.Draw(im)
    for _ in range(25):
        x0, y0 = r.randint(0, 280), r.randint(0, 200)
        d.rectangle([x0, y0, x0 + r.randint(20, 140), y0 + r.randint(20, 110)], fill=tuple(r.randint(0, 255) for _ in range(3)))
    if scale != 1.0:
        im = im.resize((int(im.width * scale), int(im.height * scale)))
    out = BytesIO()
    im.save(out, "PNG")
    return out.getvalue()


AIR = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter", technician_note="Cabin air filter is dirty.",
           category="routine", is_replacement=True, estimated_cost_inr=400)
BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads", technician_note="Front brake pads worn below service limit.",
              category="safety", is_replacement=True, estimated_cost_inr=1800)
GOOD = dict(actual_cost_inr=1800, part_manufacturer="Brand X", part_number="ABC123", technician_confirmed=True)


def finding(body, seed=None, **over):
    f = call("POST", f"{V}/findings", {**body, **over, "submit": False})[1]
    if seed is not None:
        upload(f["id"], png(seed), "finding", "finding_photo")
    return f


def submit(f):
    return call("POST", f"/findings/{f['id']}/submit")[1]


def approved_brakes(seed=1):
    f = finding(BRAKES, seed)
    submit(f)
    call("POST", f"/findings/{f['id']}/decision", {"decision": "APPROVE"})
    return f["id"]


def total():
    return call("GET", V)[1]["running_total_inr"]


def reset():
    call("POST", "/demo/reset")


def t01():
    r = submit(finding(AIR, 1))
    return r["status"] == "AUTO_APPROVED" and total() == 400, f"status={r['status']} total={total()}"


def t02():
    submit(finding(AIR, 1))
    r = submit(finding(AIR, 2, estimated_cost_inr=500, component_code="WIPER_BLADES", title="Wiper blades"))
    return r["status"] == "AUTO_APPROVED" and total() == 900, f"status={r['status']} total={total()}"


def t03():
    submit(finding(AIR, 1))
    submit(finding(AIR, 2, estimated_cost_inr=500, component_code="WIPER_BLADES", title="Wiper blades"))
    r = submit(finding(AIR, 3, estimated_cost_inr=200, component_code="BULB", title="Bulb"))
    return r["status"] == "PENDING_APPROVAL" and total() == 900, f"status={r['status']} total={total()}"


def t04():
    r = submit(finding(BRAKES, 4, estimated_cost_inr=50))
    return r["status"] == "PENDING_APPROVAL", f"status={r['status']}"


def t05():
    f = finding(BRAKES)
    r = submit(f)
    return r["status"] == "BLOCKED_NEEDS_PHOTOS", f"status={r['status']}"


def t06():
    f = finding(BRAKES, 6)
    submit(f)
    s, r = call("POST", f"/findings/{f['id']}/decision", {"decision": "DECLINE"})
    notes = call("GET", f"{V}/notifications?audience=advisor")[1]
    return bool(r and r["escalated_to_advisor"]) and any("declined" in n["message"] for n in notes), f"escalated={r and r['escalated_to_advisor']}"


def t07():
    fid = approved_brakes()
    v = call("POST", f"/findings/{fid}/completion", GOOD)[1]["verification"]
    return v["status"] == "Incomplete Submission", v["status"]


def t08():
    fid = approved_brakes()
    upload(fid, png(2), "completion", "after_photo")
    v = call("POST", f"/findings/{fid}/completion", {**GOOD, "actual_cost_inr": 2100})[1]["verification"]
    return v["status"] == "Additional Approval Required" and v["extra_authorization_inr"] == 300, f"{v['status']} extra={v['extra_authorization_inr']}"


def t09():
    out = []
    for label, scale in (("same photo", 1.0), ("50% resized", 0.5)):
        reset()
        fid = approved_brakes(1)
        upload(fid, png(1, scale), "completion", "after_photo")
        out.append((label, call("POST", f"/findings/{fid}/completion", GOOD)[1]["verification"]["status"]))
    return all(s == "Review Required" for _, s in out), str(out)


def t10():
    approved_brakes()
    ok_before = call("GET", f"{V}/audit/verify")[1]["ok"]
    call("POST", "/demo/tamper/V-1001?seq=4")
    bad = call("GET", f"{V}/audit/verify")[1]
    return ok_before and bad["ok"] is False and bad["first_bad_seq"] == 4, f"before_ok={ok_before} after={bad}"


def snapshot():
    v = call("GET", V)[1]
    return (v["profile"], v["findings"], v["running_total_inr"], call("GET", f"{V}/notifications")[1],
            [(e["seq"], e["event_type"], e["payload"]) for e in call("GET", f"{V}/audit")[1]])


def t11():
    fresh = snapshot()
    fid = approved_brakes()
    upload(fid, png(2), "completion", "after_photo")
    call("POST", f"/findings/{fid}/completion", {**GOOD, "actual_cost_inr": 2100})
    call("PUT", f"{V}/profile", {"spend_limit_inr": 300})
    changed = snapshot() != fresh
    reset()
    return changed and snapshot() == fresh, f"changed_first={changed}"


def t12():
    f = finding(AIR)
    x = f.get("explanation") or {}
    return x.get("source") == "fallback" and bool(x.get("summary")), f"source={x.get('source')}"


TESTS = [
    (1, "Routine 400 is auto-approved", t01), (2, "Further 500 routine auto-approved (total 900)", t02),
    (3, "Further 200 routine goes to customer (total would be 1100)", t03), (4, "50 safety item still asks the customer", t04),
    (5, "Replacement without a photo is blocked", t05), (6, "Declining a safety item alerts the advisor", t06),
    (7, "No after photo -> Incomplete Submission", t07), (8, "2100 vs 1800 -> Additional Approval Required (+300)", t08),
    (9, "Same or resized photo -> Review Required", t09), (10, "Editing one audit row fails verification at that entry", t10),
    (11, "Reset restores the seed data exactly", t11), (12, "No live model -> fallback explanation still appears", t12),
]


def main():
    try:
        import PIL  # noqa: F401
    except ImportError:
        print("FAIL  Pillow is not installed. Run: pip install -r backend/requirements.txt")
        return
    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/acc.db", "UPLOAD_DIR": f"{tmp}/up", "DEMO_MODE": "1",
           "LLM_PROVIDER": "", "LLM_API_KEY": "", "LLM_MODEL": "", "PYTHONUTF8": "1"}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)], cwd=BACKEND, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        up = False
        for _ in range(60):
            try:
                if call("GET", "/health")[0] == 200:
                    up = True
                    break
            except Exception:
                time.sleep(0.25)
        if not up:
            print("FAIL  API did not start (is port %d in use?)" % PORT)
            return
        print(f"{'#':>2}  {'RESULT':<6} TEST")
        for n, name, fn in TESTS:
            reset()
            try:
                ok, detail = fn()
            except Exception as e:  # a crash is a FAIL, never a silent pass
                ok, detail = False, f"{type(e).__name__}: {e}"
            rows.append(ok)
            print(f"{n:>2}  {'PASS' if ok else 'FAIL':<6} {name}" + ("" if ok else f"\n        -> {detail}"))
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
    passed = sum(rows)
    print(f"\n{passed} of 12 acceptance tests passed." + ("  GATE: green. Now run it once more." if passed == 12 == len(rows) else "  GATE: NOT green."))
    sys.exit(0 if passed == 12 == len(rows) else 1)
```

### `scripts/verify_day5.py`

```python
"""Day 5 verification. Run from the repo root:  python scripts/verify_day5.py
Runs the backend tests, then on a temporary database checks the report, the ETA and the simulation buttons over real HTTP,
then runs the 12-test acceptance table, then builds the frontend. Needs Pillow."""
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
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acceptance_12 as acc  # reuse its helpers (call, upload, png, ...)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BACKEND = os.path.join(ROOT, "backend")
PORT = 8769
results = []


def check(name, ok, detail=""):
    results.append(ok)
    print(("PASS  " if ok else "FAIL  ") + name + (f"  ({detail})" if detail and not ok else ""))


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

    acc.BASE = f"http://127.0.0.1:{PORT}"
    tmp = tempfile.mkdtemp()
    env = {**os.environ, "DATABASE_URL": f"sqlite:///{tmp}/v5.db", "UPLOAD_DIR": f"{tmp}/up", "DEMO_MODE": "1",
           "LLM_PROVIDER": "", "LLM_API_KEY": "", "LLM_MODEL": "", "PYTHONUTF8": "1"}
    server = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--port", str(PORT)], cwd=BACKEND, env=env,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        up = False
        for _ in range(60):
            try:
                if acc.call("GET", "/health")[0] == 200:
                    up = True
                    break
            except Exception:
                time.sleep(0.25)
        check("API starts", up)
        if not up:
            return
        call, V = acc.call, acc.V

        call("POST", "/demo/reset")
        s, r = call("GET", f"{V}/report")
        check("Empty visit report works and says it is not a certification",
              s == 200 and r["repairs"] == [] and "not independently certified" in r["disclaimer"] and r["integrity"]["ok"])

        fid = acc.approved_brakes(1)
        acc.upload(fid, acc.png(2), "completion", "after_photo")
        call("POST", f"/findings/{fid}/completion", acc.GOOD)
        s, r = call("GET", f"{V}/report")
        rep = r["repairs"][0] if s == 200 and r["repairs"] else {}
        check("Report: approved 1800, actual 1800, Documentation Complete, before + after photo",
              rep.get("approved_amount_inr") == 1800 and rep.get("actual_cost_inr") == 1800
              and rep.get("status_label") == "Documentation Complete" and len(rep["before_photos"]) == 1 and len(rep["after_photos"]) == 1)
        check("Report totals match the visit header", r["totals"]["approved_total_inr"] == call("GET", V)[1]["running_total_inr"] == 1800)
        with urllib.request.urlopen(acc.BASE + rep["after_photos"][0]["url"], timeout=15) as img:
            check("The after photo can be downloaded", img.status == 200 and img.read(4) == b"\x89PNG")

        call("POST", "/demo/reset")
        acc.approved_brakes(1)
        s, e = call("GET", f"{V}/eta")
        check("ETA before any delay: on track, 180 minutes", s == 200 and e["state"] == "on_track" and e["minutes"] == 180, str(e))
        s, e = call("POST", f"{V}/simulate", {"event": "part_delayed"})
        check("'Part delayed' adds 24 hours", s == 200 and e["state"] == "delayed" and e["minutes"] == 1620, str(e))
        notes = call("GET", f"{V}/notifications?audience=customer")[1]
        check("The customer is told about the delay", any("Delayed" in n["message"] for n in notes))
        s, e = call("POST", f"{V}/simulate", {"event": "part_arrived"})
        check("'Part arrived' puts the ETA back", e["state"] == "on_track" and e["minutes"] == 180)
        check("The audit chain is still valid after simulation events", call("GET", f"{V}/audit/verify")[1]["ok"] is True)
        n = len(call("GET", f"{V}/audit")[1])
        call("POST", f"/demo/tamper/V-1001?seq={n}")
        s, r = call("GET", f"{V}/report")
        check("After tampering, the report itself says the record was altered",
              r["integrity"]["ok"] is False and r["integrity"]["first_bad_seq"] == n)
        call("POST", "/demo/reset")
        check("Reset clears the simulation", call("GET", f"{V}/eta")[1]["simulation"] == {"part_delayed": False, "customer_slow": False})
    finally:
        server.terminate()
        try:
            server.wait(timeout=5)
        except Exception:
            server.kill()
        shutil.rmtree(tmp, ignore_errors=True)

    a = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "acceptance_12.py")], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", env={**os.environ, "PYTHONUTF8": "1"})
    last = (a.stdout.strip().splitlines() or [""])[-1]
    check("All 12 acceptance tests pass", a.returncode == 0, last)
    print("      " + last.replace(" Now run it once more.", ""))

    fe, npm = os.path.join(ROOT, "frontend"), shutil.which("npm")
    if npm and os.path.isdir(os.path.join(fe, "node_modules")):
        b = subprocess.run([npm, "run", "build"], cwd=fe, capture_output=True, text=True, encoding="utf-8", errors="replace", shell=(os.name == "nt"))
        check("Frontend builds", b.returncode == 0, b.stderr[-200:])
    else:
        print("SKIP  Frontend build (run `npm install` in frontend/ first)")


if __name__ == "__main__":
    main()
    failed = [r for r in results if not r]
    print("\n" + ("ALL CHECKS PASSED. Day 5 backend gate: green." if not failed else f"{len(failed)} CHECK(S) FAILED."))
    sys.exit(1 if failed else 0)
```

### `frontend/src/components/EtaPanel.jsx`

```jsx
import React, { useCallback, useState } from "react";
import { api } from "../api.js";
import { usePolling } from "../hooks.js";

const TONE = { delayed: "accent", waiting_customer: "grey", on_track: "dark", done: "dark", no_work: "grey" };
const BUTTONS = [
  ["part_delayed", "Part delayed"], ["part_arrived", "Part arrived"],
  ["customer_slow", "Customer slow to respond"], ["customer_replied", "Customer replied"],
];

function readyText(iso) {
  if (!iso) return null;
  const d = new Date(iso);
  const sameDay = d.toDateString() === new Date().toDateString();
  const t = d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  return sameDay ? `about ${t} today` : `about ${d.toLocaleDateString([], { day: "numeric", month: "short" })}, ${t}`;
}

// Rules-based estimated ready time. The buttons only exist in demo mode and are recorded in the audit log.
export default function EtaPanel({ visitId, demoMode }) {
  const { data: eta, refresh } = usePolling(useCallback(() => api.eta(visitId), [visitId]));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState(null);
  if (!eta) return null;

  const press = async (event) => {
    setBusy(true); setError(null);
    try { await api.simulate(visitId, event); refresh(); } catch (e) { setError(e.message); } finally { setBusy(false); }
  };

  return (
    <section className="card eta" aria-label="Estimated ready time">
      <div className="eyebrow">ESTIMATED READY TIME</div>
      <div className="row wrap">
        <span className={`chip ${TONE[eta.state] || "grey"}`}>{eta.headline}</span>
        {eta.ready_at && <span className="muted">Ready {readyText(eta.ready_at)}</span>}
      </div>
      <ul className="history">{eta.reasons.map((r, i) => <li key={i}>{r}</li>)}</ul>
      <p className="muted small">{eta.note}</p>
      {demoMode && (
        <div className="row wrap no-print">
          <span className="label">DEMO SIMULATION</span>
          {BUTTONS.map(([ev, label]) => <button key={ev} className="ghost" disabled={busy} onClick={() => press(ev)}>{label}</button>)}
          {error && <span className="bad">{error}</span>}
        </div>
      )}
    </section>
  );
}
```

### `frontend/src/components/ReportView.jsx`

```jsx
import React, { useCallback } from "react";
import { api, evidenceUrl } from "../api.js";
import { usePolling } from "../hooks.js";
import StatusChip from "./StatusChip.jsx";
import VerificationPanel from "./VerificationPanel.jsx";

const inr = (n) => (n == null ? "-" : `₹${n}`);
const short = (h) => (h ? `${h.slice(0, 10)}…` : "");

function Photos({ title, items }) {
  return (
    <div className="photocol">
      <div className="label">{title}</div>
      {items.length === 0 && <p className="muted small">No photo on record.</p>}
      {items.map((p) => (
        <figure key={p.id} className="shot">
          <img src={evidenceUrl(p.url)} alt={`${title}: ${p.filename}`} />
          <figcaption className="mono small">SHA-256 {short(p.sha256)}</figcaption>
        </figure>
      ))}
    </div>
  );
}

function Repair({ r }) {
  const diff = r.cost_difference_inr;
  return (
    <section className="card repair">
      <div className="row between">
        <div>
          <div className="eyebrow">{r.repair_id} · {r.category.toUpperCase()}</div>
          <h3 style={{ margin: "2px 0" }}>{r.title}</h3>
        </div>
        <StatusChip status={r.status} />
      </div>
      <p className="muted">{r.status_label}</p>
      {r.explanation?.summary && <p>{r.explanation.summary}</p>}

      <div className="amounts">
        <div><div className="label">APPROVED</div><div className="price">{inr(r.approved_amount_inr)}</div></div>
        <div><div className="label">ACTUAL</div><div className={`price ${diff > 0 ? "accent" : ""}`}>{inr(r.actual_cost_inr)}</div></div>
        {diff != null && diff !== 0 && <div><div className="label">DIFFERENCE</div><div className="price accent">{diff > 0 ? "+" : ""}{inr(diff)}</div></div>}
      </div>
      {r.part && (r.part.part_number || r.part.manufacturer) && (
        <p className="small">Part: {r.part.manufacturer || "?"} · {r.part.part_number || "?"}</p>
      )}

      <div className="photos">
        <Photos title="BEFORE" items={r.before_photos} />
        <Photos title="AFTER" items={r.after_photos} />
      </div>

      <VerificationPanel v={r.verification} />

      {r.decisions.length > 0 && (
        <>
          <div className="label">WHO DECIDED WHAT</div>
          <ul className="history">
            {r.decisions.map((d, i) => (
              <li key={i}>{d.actor}: {d.decision.replaceAll("_", " ").toLowerCase()}{d.amount_inr ? ` (₹${d.amount_inr})` : ""}{d.note ? ` - "${d.note}"` : ""}</li>
            ))}
          </ul>
        </>
      )}
    </section>
  );
}

// The customer's repair record. Read-only. It documents; it never certifies the work.
export default function ReportView({ visitId }) {
  const { data: rep, error } = usePolling(useCallback(() => api.report(visitId), [visitId]));
  if (error) return <p className="bad">Could not load the record ({error})</p>;
  if (!rep) return <p>Loading the repair record...</p>;
  const t = rep.totals;
  return (
    <div className="report">
      <section className="card">
        <div className="row between">
          <div>
            <div className="eyebrow">SAMPLE REPAIR RECORD</div>
            <h2 style={{ margin: "2px 0" }}>{rep.visit.vehicle}</h2>
            <p className="muted small">Visit {rep.visit.id} · {rep.visit.customer_name} · generated {new Date(rep.generated_at).toLocaleString()}</p>
          </div>
          <button className="primary no-print" onClick={() => window.print()}>Print / save as PDF</button>
        </div>
        <p className="warn">{rep.disclaimer}</p>
        <p className={rep.integrity.ok ? "ok" : "bad"} role="status">
          {rep.integrity.ok ? "✓ " : "✗ "}{rep.integrity.statement}{rep.integrity.ok ? ` (${rep.integrity.entries} entries)` : ""}
        </p>
        <div className="amounts">
          <div><div className="label">APPROVED TOTAL</div><div className="price">{inr(t.approved_total_inr)}</div></div>
          <div><div className="label">DOCUMENTED ACTUAL</div><div className="price">{inr(t.actual_documented_total_inr)}</div></div>
          <div><div className="label">REPAIRS DOCUMENTED</div><div className="price">{t.documented_count} of {t.documented_count + t.open_count}</div></div>
        </div>
      </section>
      {rep.repairs.length === 0 && <section className="card"><p className="muted">No repairs on this visit yet.</p></section>}
      {rep.repairs.map((r) => <Repair key={r.repair_id} r={r} />)}
    </div>
  );
}
```

### `frontend/tests/report.live.test.jsx`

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
const GOOD = { actual_cost_inr: 1800, part_manufacturer: "Brand X", part_number: "ABC123", technician_confirmed: true };
const json = (path, method, body) => fetch(`${BASE}${path}`, { method, headers: { "Content-Type": "application/json" }, body: body && JSON.stringify(body) }).then((r) => r.json());

// jsdom's FormData cannot be sent by Node's fetch, so fixtures build the multipart body by hand.
async function rawUpload(findingId, stage, kind, salt) {
  const b = "----vitest" + Math.random().toString(16).slice(2);
  const payload = Buffer.concat([Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]), Buffer.from(`photo-${salt}-`.repeat(8))]);
  const head = Buffer.from(`--${b}\r\nContent-Disposition: form-data; name="stage"\r\n\r\n${stage}\r\n--${b}\r\nContent-Disposition: form-data; name="kind"\r\n\r\n${kind}\r\n--${b}\r\nContent-Disposition: form-data; name="file"; filename="p.png"\r\nContent-Type: application/octet-stream\r\n\r\n`);
  const r = await fetch(`${BASE}/findings/${findingId}/evidence`, { method: "POST", headers: { "Content-Type": `multipart/form-data; boundary=${b}` },
    body: Buffer.concat([head, payload, Buffer.from(`\r\n--${b}--\r\n`)]) });
  if (r.status !== 201) throw new Error(`upload failed ${r.status}`);
}
async function approvedBrakes() {
  const d = await json("/visits/V-1001/findings", "POST", { ...BRAKES, submit: false });
  await rawUpload(d.id, "finding", "finding_photo", "before");
  await json(`/findings/${d.id}/submit`, "POST");
  await json(`/findings/${d.id}/decision`, "POST", { decision: "APPROVE" });
  return d;
}
const open = (role) => { window.history.replaceState({}, "", `/?role=${role}`); return render(<App />); };
const T = { timeout: 15000 };

beforeEach(async () => { cleanup(); await api.reset(); });

describe("repair record report", () => {
  it("an empty visit shows the sample label, the not-certified line and no repairs", async () => {
    open("customer");
    fireEvent.click(await screen.findByRole("button", { name: "Repair record" }, T));
    await screen.findByText("SAMPLE REPAIR RECORD", {}, T);
    expect(screen.getAllByText(/Documented, not independently certified/).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/No repairs on this visit yet/).length).toBeGreaterThan(0);
    fireEvent.click(screen.getByRole("button", { name: "Back to screens" }));
    await screen.findByText("ESTIMATED READY TIME", {}, T);
  });

  it("a documented repair shows approved vs actual, before and after photos and the checks", async () => {
    const d = await approvedBrakes();
    await rawUpload(d.id, "completion", "after_photo", "after");
    await json(`/findings/${d.id}/completion`, "POST", GOOD);
    open("customer");
    fireEvent.click(await screen.findByRole("button", { name: "Repair record" }, T));
    await screen.findByText("Replace front brake pads", {}, T);
    await waitFor(() => expect(screen.getAllByText("Documentation Complete").length).toBeGreaterThan(0), T);
    expect(screen.getAllByText("₹1800").length).toBeGreaterThanOrEqual(2);          // approved and actual
    expect(screen.getAllByAltText(/^BEFORE:/).length).toBe(1);
    expect(screen.getAllByAltText(/^AFTER:/).length).toBe(1);
    expect(screen.getAllByText(/Part: Brand X · ABC123/).length).toBe(1);
    expect(screen.getAllByText(/Documentation check only/).length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: "Print / save as PDF" })).toBeTruthy();
    expect((await api.report("V-1001")).totals.approved_total_inr).toBe(1800);
  });

  it("shows the extra 300 when the final bill was 2100", async () => {
    const d = await approvedBrakes();
    await rawUpload(d.id, "completion", "after_photo", "after");
    await json(`/findings/${d.id}/completion`, "POST", { ...GOOD, actual_cost_inr: 2100 });
    open("customer");
    fireEvent.click(await screen.findByRole("button", { name: "Repair record" }, T));
    await screen.findByText("DIFFERENCE", {}, T);
    expect(screen.getAllByText("+₹300").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Additional Approval Required").length).toBeGreaterThan(0);
  });

  it("the record says so when an audit entry was altered", async () => {
    await approvedBrakes();
    await json("/demo/tamper/V-1001?seq=3", "POST");
    open("advisor");
    fireEvent.click(await screen.findByRole("button", { name: "Repair record" }, T));
    await screen.findByText(/altered at entry 3/, {}, T);
  });
});

describe("estimated ready time", () => {
  it("the part-delayed button moves the estimate and the customer is told", async () => {
    await approvedBrakes();
    open("technician");
    await screen.findByText(/On track: about 3 h to finish/, {}, T);
    fireEvent.click(screen.getByRole("button", { name: "Part delayed" }));
    await screen.findByText(/Delayed: about 1 d 3 h to finish/, {}, T);
    expect((await api.eta("V-1001")).minutes).toBe(1620);
    fireEvent.click(screen.getByRole("button", { name: "Part arrived" }));
    await screen.findByText(/On track: about 3 h to finish/, {}, T);
  });
});
```

## Changed files (full replacement)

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

    for day in (1, 2, 3, 4, 5):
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
  // Day 5: repair record report, rules-based ETA, demo simulation buttons
  report: (id) => req(`/visits/${id}/report`),
  eta: (id) => req(`/visits/${id}/eta`),
  simulate: (id, event) => req(`/visits/${id}/simulate`, { method: "POST", body: JSON.stringify({ event }) }),
  notifications: (id, audience) => req(`/visits/${id}/notifications${audience ? `?audience=${audience}` : ""}`),
  audit: (id) => req(`/visits/${id}/audit`),
  verifyAudit: (id) => req(`/visits/${id}/audit/verify`),
  tamper: (id, seq) => req(`/demo/tamper/${id}?seq=${seq}`, { method: "POST" }),
};
```

### `frontend/src/App.jsx`

```jsx
import React, { useCallback, useState } from "react";
import { api } from "./api.js";
import { useRole, usePolling } from "./hooks.js";
import ProfileCard from "./components/ProfileCard.jsx";
import FindingForm from "./components/FindingForm.jsx";
import FindingsList from "./components/FindingsList.jsx";
import CustomerView from "./components/CustomerView.jsx";
import AdvisorView from "./components/AdvisorView.jsx";
import NotificationFeed from "./components/NotificationFeed.jsx";
import AuditPanel from "./components/AuditPanel.jsx";
import ReportView from "./components/ReportView.jsx";
import EtaPanel from "./components/EtaPanel.jsx";

const VISIT = "V-1001";
const ROLES = ["customer", "technician", "advisor"];

export default function App() {
  const [role, setRole] = useRole();
  const [showReport, setShowReport] = useState(false);
  const health = usePolling(api.health, 5000);
  const visit = usePolling(useCallback(() => api.visit(VISIT), []));
  const v = visit.data;

  return (
    <div className="page">
      <header className="no-print">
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

      <section className="card status no-print">
        <span><b>API:</b> {health.error ? <span className="bad">unreachable ({health.error})</span> : health.data ? <span className="ok">connected</span> : "checking..."}</span>
        {health.data && <span className="muted"> · AI explanation: {health.data.llm_configured ? "live model" : "template only"}</span>}
        {health.data && (health.data.image_hashing
          ? <span className="muted"> · Reused-photo check: on</span>
          : <span className="bad"> · Reused-photo check: OFF (run pip install -r requirements.txt)</span>)}
        {v && <span className="muted"> · Visit {v.id} · approved extras so far: ₹{v.running_total_inr}</span>}
        <button className="ghost right" onClick={() => setShowReport((s) => !s)}>{showReport ? "Back to screens" : "Repair record"}</button>
        <button className="ghost" onClick={async () => { await api.reset(); visit.refresh(); }}>Reset demo</button>
      </section>

      {!v && <p>Loading...</p>}
      {v && showReport && <ReportView visitId={VISIT} />}
      {v && !showReport && <EtaPanel visitId={VISIT} demoMode={!!health.data?.demo_mode} />}
      {v && !showReport && role === "customer" && <CustomerView visit={v} onChanged={visit.refresh} />}
      {v && !showReport && role === "advisor" && <AdvisorView visit={v} onChanged={visit.refresh} />}
      {v && !showReport && role === "technician" && (
        <>
          <ProfileCard visitId={VISIT} profile={v.profile} editable={false} />
          <FindingForm visitId={VISIT} onDone={visit.refresh} />
          <FindingsList findings={v.findings} role="technician" onChanged={visit.refresh} />
          <NotificationFeed visitId={VISIT} audience="technician" />
        </>
      )}
      {v && !showReport && <AuditPanel visitId={VISIT} demoMode={!!health.data?.demo_mode} />}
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
/* ---- Day 5: repair record report, ETA, print ---- */
.photos { display:grid; grid-template-columns:1fr 1fr; gap:16px; margin:10px 0; }
.photocol .shot { margin:6px 0; } .photocol img { width:100%; max-height:220px; object-fit:cover; border-radius:8px; border:1px solid var(--line); }
.photocol figcaption { margin-top:2px; }
.eta .history { margin:6px 0; }
@media (max-width: 640px) { .photos { grid-template-columns:1fr; } .page { padding:12px; } }
@media print {
  .no-print, .flash { display:none !important; }
  body { background:#fff; }
  .page { max-width:none; padding:0; }
  .card { box-shadow:none; break-inside:avoid; }
  .photocol img { max-height:180px; }
}
```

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

## Day 5: repair record, ETA, simulation
### GET /visits/{id}/report
One call for the repair record screen. Read-only. Drafts are not listed.
```json
{"visit":{"id":"V-1001","customer_name":"...","vehicle":"..."},"disclaimer":"Documented, not independently certified. ...",
 "repairs":[{"repair_id":"RX-0001","title":"...","status":"DOCUMENTED","status_label":"Documentation Complete",
   "approved_amount_inr":1800,"actual_cost_inr":1800,"cost_difference_inr":0,
   "part":{"manufacturer":"Brand X","part_number":"ABC123"},
   "before_photos":[{"id":1,"url":"/evidence/1/file","sha256":"..."}],"after_photos":[...],"other_evidence":[...],
   "decisions":[{"actor":"customer","decision":"APPROVE","amount_inr":1800}],
   "verification":{"status":"Documentation Complete","checks":{...},"reasons":[...],"extra_authorization_inr":0}}],
 "totals":{"approved_total_inr":1800,"actual_documented_total_inr":1800,"documented_count":1,"open_count":0},
 "integrity":{"ok":true,"entries":12,"first_bad_seq":null,"statement":"..."},
 "eta":{...}}
```
`integrity` is recomputed on every call, so a tampered record shows `ok:false` and `first_bad_seq`.

### GET /visits/{id}/eta
`{"state":"on_track|waiting_customer|delayed|done|no_work","minutes":180,"ready_at":"ISO or null","headline":"On track: about 3 h to finish.","reasons":[...],"simulation":{"part_delayed":false,"customer_slow":false},"note":"An estimate from simple rules, not a promise."}`
Rules (no AI): per-component workshop minutes (brake pads 180, cabin filter 30, other 90) + 30 min per approval waiting; simulated part delay adds 24 h once (only if a replacement is pending); simulated slow customer adds 120 min (only if someone is waiting).

### POST /visits/{id}/simulate  (DEMO_MODE only, else 403)
Request `{"event":"part_delayed|part_arrived|customer_slow|customer_replied|clear"}` -> the new ETA. Recorded in the audit chain as `ETA_SIMULATION` and cleared by Reset. Notifies the customer and technician when the estimate changes.

## 🔜 Planned
| Method | Path | Notes |
|---|---|---|
| POST | `/findings/{id}/dispute` | Not built. Left out on purpose: it is outside the five demo scenes. |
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
| # | Test | Status after Day 5 | Where |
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

## Day 5: run the 12 tests as one table
```
python scripts/acceptance_12.py        # over real HTTP, temporary database, prints PASS/FAIL per test
pytest -q tests/test_acceptance_12.py -v   # same 12 as pytest, one test per number
```
Gate: **12 of 12, twice in a row**, on the machine you present from. Test 12 in the script uses a server with no model configured (template explanation); the pytest version simulates an unreachable model.

## Scene 5 with the report
Customer window -> **Repair record**: before and after photos side by side, approved vs actual, the five checks, "Documented, not independently certified", and the integrity line. Then tamper with entry 3 and refresh the record: it now says "altered at entry 3". **Print / save as PDF** uses the browser print dialog (menus and buttons are hidden in print).
Optional 20 seconds: press **Part delayed** and show the estimate move by 24 hours and the customer being told.
````
