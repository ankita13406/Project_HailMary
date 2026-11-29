"""Acceptance tests 7-9: Proof-of-Repair verification rules."""
from app.policy import Category
from app.verification import (AFTER_PHOTO, ApprovedRepair, CompletionSubmission, VStatus,
                              find_duplicates, hamming_hex, verify_completion)

BRAKES = ApprovedRepair("BRAKE_PAD_FRONT", Category.SAFETY, True, 1800)


def sub(**kw):
    base = dict(component_code="BRAKE_PAD_FRONT", actual_cost_inr=1800, technician_confirmed=True,
                evidence_kinds=frozenset({AFTER_PHOTO}), part_number="ABC123", part_manufacturer="Brand X")
    base.update(kw)
    return CompletionSubmission(**base)


def test_all_checks_pass_is_documentation_complete():
    r = verify_completion(BRAKES, sub())
    assert r.status == VStatus.COMPLETE and all(r.checks.values())


def test_07_missing_after_photo_is_incomplete_submission():
    r = verify_completion(BRAKES, sub(evidence_kinds=frozenset()))
    assert r.status == VStatus.INCOMPLETE and not r.checks["evidence_complete"]


def test_missing_part_details_is_incomplete():
    assert verify_completion(BRAKES, sub(part_number=None)).status == VStatus.INCOMPLETE


def test_unconfirmed_completion_is_incomplete():
    assert verify_completion(BRAKES, sub(technician_confirmed=False)).status == VStatus.INCOMPLETE


def test_08_cost_2100_vs_1800_needs_additional_approval_of_300():
    r = verify_completion(BRAKES, sub(actual_cost_inr=2100))
    assert r.status == VStatus.ADDITIONAL and r.extra_authorization_inr == 300
    assert not r.checks["cost_matches"]


def test_lower_cost_is_fine_but_noted():
    r = verify_completion(BRAKES, sub(actual_cost_inr=1500))
    assert r.status == VStatus.COMPLETE and any("below" in x for x in r.reasons)


def test_different_component_needs_additional_approval():
    r = verify_completion(BRAKES, sub(component_code="BRAKE_ROTOR_FRONT"))
    assert r.status == VStatus.ADDITIONAL and not r.checks["repair_matches"]


def test_09_reused_image_is_review_required():
    h = "ffff0000ffff0000"
    r = verify_completion(BRAKES, sub(new_image_hashes=(h,), prior_image_hashes=("ffff0000ffff0001",)))
    assert r.status == VStatus.REVIEW and not r.checks["no_duplicate_images"]


def test_09b_same_photo_submitted_twice_in_one_submission():
    h = "abcdabcdabcdabcd"
    assert verify_completion(BRAKES, sub(new_image_hashes=(h, h))).status == VStatus.REVIEW


def test_different_images_pass():
    r = verify_completion(BRAKES, sub(new_image_hashes=("0000000000000000",),
                                      prior_image_hashes=("ffffffffffffffff",)))
    assert r.status == VStatus.COMPLETE


def test_unknown_part_number_is_review_required():
    assert verify_completion(BRAKES, sub(part_number="ZZZ999")).status == VStatus.REVIEW


def test_precedence_incomplete_beats_additional_and_review():
    r = verify_completion(BRAKES, sub(evidence_kinds=frozenset(), actual_cost_inr=2100, part_number="ZZZ999"))
    assert r.status == VStatus.INCOMPLETE and r.extra_authorization_inr == 300  # all reasons still reported


def test_precedence_additional_beats_review():
    r = verify_completion(BRAKES, sub(actual_cost_inr=2100, part_number="ZZZ999"))
    assert r.status == VStatus.ADDITIONAL


def test_hamming_and_duplicates_helpers():
    assert hamming_hex("0000000000000000", "000000000000000f") == 4
    assert find_duplicates(("0" * 16,), ("f" * 16,)) == []
