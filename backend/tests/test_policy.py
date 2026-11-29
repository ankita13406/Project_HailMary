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
