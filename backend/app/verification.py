"""Proof-of-Repair verification. PURE, deterministic rules: no LLM involved.

It checks DOCUMENTATION against what the customer approved. It does NOT certify the repair
or the vehicle's safety.

Status precedence (highest first):
  1. Incomplete Submission        mandatory evidence / fields missing, or technician has not confirmed
  2. Additional Approval Required scope differs from approval, or actual cost > approved amount
  3. Review Required              duplicate image, or part number not valid for the component
  4. Documentation Complete       every check passed
"""
from dataclasses import dataclass, field
from enum import Enum

from .policy import Category


class VStatus(str, Enum):
    COMPLETE = "Documentation Complete"
    REVIEW = "Review Required"
    ADDITIONAL = "Additional Approval Required"
    INCOMPLETE = "Incomplete Submission"


# Evidence kinds a technician can attach at completion.
AFTER_PHOTO = "after_photo"          # newly installed / completed work (mandatory)
REMOVED_PART_PHOTO = "removed_part_photo"  # optional
VIDEO = "video"                      # optional

MANDATORY_EVIDENCE = {Category.SAFETY: {AFTER_PHOTO}, Category.ROUTINE: {AFTER_PHOTO}}

# Small demo parts catalog (SIMULATED). component_code -> valid part numbers
PARTS_CATALOG = {
    "BRAKE_PAD_FRONT": {"ABC123", "BP-1001", "BP-1002"},
    "CABIN_AIR_FILTER": {"CAF-200", "CAF-210"},
}

PHASH_DUPLICATE_MAX_DISTANCE = 5  # bits out of 64


@dataclass(frozen=True)
class ApprovedRepair:
    component_code: str
    category: Category
    is_replacement: bool
    approved_amount_inr: int


@dataclass(frozen=True)
class CompletionSubmission:
    component_code: str
    actual_cost_inr: int
    technician_confirmed: bool
    evidence_kinds: frozenset  # kinds present, e.g. {"after_photo"}
    part_number: str | None = None
    part_manufacturer: str | None = None
    new_image_hashes: tuple = ()          # perceptual hashes (16 hex chars) of this submission's images
    prior_image_hashes: tuple = ()        # perceptual hashes of images from earlier repairs/findings


@dataclass
class VerificationOutcome:
    status: VStatus
    reasons: list = field(default_factory=list)
    extra_authorization_inr: int = 0
    checks: dict = field(default_factory=dict)


def hamming_hex(a: str, b: str) -> int:
    return bin(int(a, 16) ^ int(b, 16)).count("1")


def find_duplicates(new_hashes, prior_hashes, max_distance=PHASH_DUPLICATE_MAX_DISTANCE):
    """Returns list of (new_index, 'prior'|'new', other_index, distance) for near-duplicates."""
    dups = []
    for i, h in enumerate(new_hashes):
        for j, p in enumerate(prior_hashes):
            d = hamming_hex(h, p)
            if d <= max_distance:
                dups.append((i, "prior", j, d))
        for j in range(i + 1, len(new_hashes)):
            d = hamming_hex(h, new_hashes[j])
            if d <= max_distance:
                dups.append((i, "new", j, d))
    return dups


def verify_completion(approved: ApprovedRepair, sub: CompletionSubmission) -> VerificationOutcome:
    reasons: list[str] = []
    checks = {"repair_matches": True, "evidence_complete": True, "cost_matches": True,
              "part_documented": True, "no_duplicate_images": True}

    # --- 1. completeness
    missing = MANDATORY_EVIDENCE[approved.category] - set(sub.evidence_kinds)
    if missing:
        checks["evidence_complete"] = False
        reasons.append("Missing mandatory evidence: " + ", ".join(sorted(missing)))
    if approved.is_replacement and not (sub.part_number and sub.part_manufacturer):
        checks["part_documented"] = False
        reasons.append("Part manufacturer and part number are required for a replacement.")
    if not sub.technician_confirmed:
        checks["evidence_complete"] = False
        reasons.append("Technician has not confirmed completion.")
    incomplete = (not checks["evidence_complete"]) or (not checks["part_documented"])

    # --- 2. scope and cost
    extra = 0
    additional = False
    if sub.component_code != approved.component_code:
        checks["repair_matches"] = False
        additional = True
        reasons.append(f"Completed component {sub.component_code} differs from approved {approved.component_code}.")
    if sub.actual_cost_inr > approved.approved_amount_inr:
        checks["cost_matches"] = False
        additional = True
        extra = sub.actual_cost_inr - approved.approved_amount_inr
        reasons.append(f"Final cost {sub.actual_cost_inr} exceeds approved {approved.approved_amount_inr} by {extra}; fresh customer authorization required.")
    elif sub.actual_cost_inr < approved.approved_amount_inr:
        reasons.append(f"Final cost {sub.actual_cost_inr} is below the approved {approved.approved_amount_inr} (informational).")

    # --- 3. review flags
    review = False
    if find_duplicates(sub.new_image_hashes, sub.prior_image_hashes):
        checks["no_duplicate_images"] = False
        review = True
        reasons.append("A submitted image closely matches an earlier image (possible reuse).")
    valid_parts = PARTS_CATALOG.get(approved.component_code)
    if sub.part_number and valid_parts is not None and sub.part_number not in valid_parts:
        checks["part_documented"] = False
        review = True
        reasons.append(f"Part number {sub.part_number} is not listed for {approved.component_code}.")

    if incomplete:
        status = VStatus.INCOMPLETE
    elif additional:
        status = VStatus.ADDITIONAL
    elif review:
        status = VStatus.REVIEW
    else:
        status = VStatus.COMPLETE
    return VerificationOutcome(status, reasons, extra, checks)
