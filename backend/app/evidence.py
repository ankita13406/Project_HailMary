"""Evidence helpers: file-type detection, validation, hashing, safe storage paths.
Pure functions (no database), so they are easy to test.

Files are checked by their first bytes ("magic numbers"), not by the extension the browser claims.
Perceptual hashing (reused/resized photo detection) is added on Day 4; today we store the exact
SHA-256 and flag exact duplicates.
"""
import hashlib
import os
import re

MAX_BYTES = 10 * 1024 * 1024  # 10 MB per file

# stage -> allowed evidence kinds (kind names match verification.py)
STAGE_KINDS = {
    "finding": {"finding_photo", "finding_video"},
    "completion": {"after_photo", "removed_part_photo", "video"},
}
PHOTO_KINDS = {"finding_photo", "after_photo", "removed_part_photo"}
VIDEO_KINDS = {"finding_video", "video"}

# Image formats browsers cannot display from an ftyp container; we reject them with a clear message.
_UNSUPPORTED_FTYP_BRANDS = {b"heic", b"heix", b"mif1", b"msf1", b"avif"}


def upload_dir() -> str:
    return os.getenv("UPLOAD_DIR", "./uploads")


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def detect_file_type(data: bytes):
    """Returns (mime, family) with family 'image' or 'video', or None if unsupported."""
    if data.startswith(b"\xff\xd8\xff"):
        return ("image/jpeg", "image")
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return ("image/png", "image")
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ("image/webp", "image")
    if data[4:8] == b"ftyp":
        if data[8:12] in _UNSUPPORTED_FTYP_BRANDS:
            return None  # e.g. iPhone HEIC photo: ask the user to switch the camera to JPEG
        return ("video/mp4", "video")
    return None


def validate_stage_kind(stage: str, kind: str):
    """Returns an error message, or None when the combination is valid."""
    if stage not in STAGE_KINDS:
        return f"stage must be one of {sorted(STAGE_KINDS)}"
    if kind not in STAGE_KINDS[stage]:
        return f"kind '{kind}' is not valid for stage '{stage}' (allowed: {sorted(STAGE_KINDS[stage])})"
    return None


def kind_matches_family(kind: str, family: str) -> bool:
    return (kind in PHOTO_KINDS and family == "image") or (kind in VIDEO_KINDS and family == "video")


def expected_family(kind: str) -> str:
    return "image" if kind in PHOTO_KINDS else "video"


def safe_filename(name) -> str:
    base = os.path.basename((name or "").replace("\\", "/")) or "upload"
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base)[:80]
    return cleaned.strip(".") or "upload"


def storage_path(finding_id: int, evidence_id: int, filename: str) -> str:
    return os.path.join(upload_dir(), f"finding_{finding_id}", f"{evidence_id}_{safe_filename(filename)}")
