"""Evidence helpers: file-type detection, validation, hashing, safe storage paths.
Pure functions (no database), so they are easy to test.

Files are checked by their first bytes ("magic numbers"), not by the extension the browser claims.
Perceptual hashing (reused/resized photo detection) is added on Day 4; today we store the exact
SHA-256 and flag exact duplicates.
"""
import hashlib
import math
import os
import re
from io import BytesIO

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


# ---------- perceptual hash (finds reused / resized / re-saved copies of the same photo) ----------
# 64-bit pHash using only Pillow: grayscale -> 32x32 -> 2D DCT -> keep the 8x8 low frequencies -> bit = above median.
# Similar-looking images give hashes that differ in only a few bits. It does NOT recognise a new photo of the same part.
_PH_SIZE = 32
_PH_COS = [[math.cos((2 * x + 1) * u * math.pi / (2 * _PH_SIZE)) for x in range(_PH_SIZE)] for u in range(8)]
_MAX_PIXELS = 50_000_000


def compute_phash(data: bytes):
    """Returns a 16-hex-character perceptual hash, or None if the bytes are not a decodable image."""
    try:
        from PIL import Image
        im = Image.open(BytesIO(data))
        if im.size[0] * im.size[1] > _MAX_PIXELS:   # refuse decompression bombs
            return None
        im.load()
        resample = getattr(getattr(Image, "Resampling", Image), "LANCZOS")
        px = list(im.convert("L").resize((_PH_SIZE, _PH_SIZE), resample).tobytes())   # one byte per pixel (works in every Pillow version)
        rows = [px[i * _PH_SIZE:(i + 1) * _PH_SIZE] for i in range(_PH_SIZE)]
        tmp = [[sum(r[x] * _PH_COS[u][x] for x in range(_PH_SIZE)) for u in range(8)] for r in rows]       # 32 x 8
        dct = [[sum(tmp[y][u] * _PH_COS[v][y] for y in range(_PH_SIZE)) for u in range(8)] for v in range(8)]  # 8 x 8
        vals = [dct[v][u] for v in range(8) for u in range(8)]
        median = sorted(vals[1:])[len(vals[1:]) // 2]  # ignore the DC (average brightness) term
        return f"{int(''.join('1' if x > median else '0' for x in vals), 2):016x}"
    except Exception:
        return None


def phash_available() -> bool:
    """False when Pillow is not installed: the reused-photo check would then be silently off, so /health reports it."""
    try:
        import PIL  # noqa: F401
        return True
    except ImportError:
        return False
