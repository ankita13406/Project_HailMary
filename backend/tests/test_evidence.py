"""Pure evidence helpers: file-type detection, validation, safe names, hashing."""
from app import evidence as ev

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 20
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 20
WEBP = b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 8
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"\x00" * 20
HEIC = b"\x00\x00\x00\x18ftypheic" + b"\x00" * 20


def test_detects_supported_types():
    assert ev.detect_file_type(PNG) == ("image/png", "image")
    assert ev.detect_file_type(JPEG) == ("image/jpeg", "image")
    assert ev.detect_file_type(WEBP) == ("image/webp", "image")
    assert ev.detect_file_type(MP4) == ("video/mp4", "video")


def test_rejects_text_scripts_empty_and_heic():
    assert ev.detect_file_type(b"hello world, not an image") is None
    assert ev.detect_file_type(b"<script>alert(1)</script>") is None
    assert ev.detect_file_type(b"") is None
    assert ev.detect_file_type(HEIC) is None


def test_extension_cannot_fool_detection():
    # detection looks only at bytes, never at the filename
    assert ev.detect_file_type(b"MZ\x90\x00 this is an exe renamed photo.jpg") is None


def test_sha256_is_stable_and_content_based():
    assert ev.sha256_hex(PNG) == ev.sha256_hex(bytes(PNG))
    assert ev.sha256_hex(PNG) != ev.sha256_hex(PNG + b"\x01")
    assert len(ev.sha256_hex(PNG)) == 64


def test_stage_and_kind_validation():
    assert ev.validate_stage_kind("finding", "finding_photo") is None
    assert ev.validate_stage_kind("completion", "after_photo") is None
    assert ev.validate_stage_kind("completion", "video") is None
    assert ev.validate_stage_kind("finding", "after_photo") is not None
    assert ev.validate_stage_kind("nonsense", "finding_photo") is not None


def test_kind_must_match_file_family():
    assert ev.kind_matches_family("finding_photo", "image")
    assert not ev.kind_matches_family("finding_photo", "video")
    assert ev.kind_matches_family("finding_video", "video")
    assert not ev.kind_matches_family("after_photo", "video")


def test_safe_filename_blocks_path_tricks():
    assert ev.safe_filename("../../etc/passwd") == "passwd"
    assert ev.safe_filename("C:\\Users\\me\\brake pad (1).jpg") == "brake_pad__1_.jpg"
    assert ev.safe_filename("") == "upload"
    assert ev.safe_filename(None) == "upload"
    assert "/" not in ev.safe_filename("a/b/c.png") and ".." not in ev.safe_filename("....")
    assert len(ev.safe_filename("x" * 500 + ".png")) <= 80


def test_storage_path_is_inside_upload_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    p = ev.storage_path(7, 12, "../../evil.png")
    assert p.startswith(str(tmp_path)) and p.endswith("12_evil.png")
