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
