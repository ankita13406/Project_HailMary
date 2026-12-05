"""Perceptual hash: reused, resized or re-saved copies are close; different photos are far apart."""
from app.evidence import compute_phash
from app.verification import PHASH_DUPLICATE_MAX_DISTANCE, hamming_hex

from .imaging import brighter, jpeg, photo, resized


def dist(a: bytes, b: bytes) -> int:
    return hamming_hex(compute_phash(a), compute_phash(b))


def test_hash_has_16_hex_characters():
    h = compute_phash(photo(1))
    assert len(h) == 16 and int(h, 16) >= 0


def test_identical_image_has_distance_zero():
    assert dist(photo(1), photo(1)) == 0


def test_resized_resaved_and_brightened_copies_are_within_the_duplicate_threshold():
    for copy in (resized(1, 0.5), resized(1, 0.25), jpeg(1, 70), jpeg(1, 40), brighter(1)):
        assert dist(photo(1), copy) <= PHASH_DUPLICATE_MAX_DISTANCE


def test_different_photos_are_far_apart():
    distances = [dist(photo(1), photo(s)) for s in range(2, 14)]
    assert min(distances) > PHASH_DUPLICATE_MAX_DISTANCE + 8        # clear gap, not a borderline call


def test_not_an_image_or_broken_image_gives_none():
    assert compute_phash(b"hello world") is None
    assert compute_phash(b"\x89PNG\r\n\x1a\n" + b"junk" * 20) is None
    assert compute_phash(b"") is None
