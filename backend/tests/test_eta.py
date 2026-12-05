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
