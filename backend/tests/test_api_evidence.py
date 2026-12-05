"""Day 2 acceptance tests 1-5 with REAL uploads, same-file hashing, validation and reset behaviour."""
import os

from app import evidence as ev

V = "/visits/V-1001"
PNG = b"\x89PNG\r\n\x1a\n" + b"brake-photo-1" * 4
PNG2 = b"\x89PNG\r\n\x1a\n" + b"a-different-photo" * 4
MP4 = b"\x00\x00\x00\x18ftypmp42" + b"video-bytes" * 4

AIR = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
           technician_note="Cabin air filter is dirty.", category="routine",
           is_replacement=True, estimated_cost_inr=400)
BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800)


def draft(client, body, **over):
    r = client.post(f"{V}/findings", json={**body, "submit": False, **over})
    assert r.status_code == 201, r.text
    return r.json()


def upload(client, fid, data=PNG, name="photo.png", kind="finding_photo", stage="finding"):
    return client.post(f"/findings/{fid}/evidence", data={"stage": stage, "kind": kind},
                       files={"file": (name, data, "application/octet-stream")})


def submit(client, fid):
    return client.post(f"/findings/{fid}/submit")


def test_health_reports_llm_not_configured_in_tests(client):
    h = client.get("/health").json()
    assert h["llm_configured"] is False
    assert h["image_hashing"] is True      # Pillow is installed, so the reused-photo check is on


def test_draft_is_not_evaluated_and_has_template_explanation(client):
    f = draft(client, AIR)
    assert f["status"] == "DRAFT" and f["policy_outcome"] == "NOT_EVALUATED"
    assert f["explanation"]["source"] == "fallback"
    assert client.get(V).json()["running_total_inr"] == 0


def test_05_replacement_blocked_without_file_then_allowed_after_real_upload(client):
    f = draft(client, AIR)
    blocked = submit(client, f["id"]).json()
    assert blocked["status"] == "BLOCKED_NEEDS_PHOTOS"
    assert upload(client, f["id"]).status_code == 201          # allowed while blocked
    ok = submit(client, f["id"]).json()
    assert ok["status"] == "AUTO_APPROVED" and ok["photo_count"] == 1
    assert client.get(V).json()["running_total_inr"] == 400


def test_video_alone_does_not_satisfy_the_photo_rule(client):
    f = draft(client, AIR)
    assert upload(client, f["id"], MP4, "clip.mp4", kind="finding_video").status_code == 201
    assert submit(client, f["id"]).json()["status"] == "BLOCKED_NEEDS_PHOTOS"


def test_01_to_04_with_real_uploads(client):
    a = draft(client, AIR); upload(client, a["id"], PNG); assert submit(client, a["id"]).json()["status"] == "AUTO_APPROVED"
    b = draft(client, AIR, estimated_cost_inr=500, component_code="WIPER_BLADES", title="Wiper blades")
    upload(client, b["id"], PNG2); assert submit(client, b["id"]).json()["status"] == "AUTO_APPROVED"
    assert client.get(V).json()["running_total_inr"] == 900
    c = draft(client, AIR, estimated_cost_inr=200, component_code="BULB", title="Bulb")
    upload(client, c["id"], PNG + b"c"); r = submit(client, c["id"]).json()
    assert r["status"] == "PENDING_APPROVAL" and "1100" in r["policy_reason"]
    d = draft(client, BRAKES, estimated_cost_inr=50)
    upload(client, d["id"], PNG + b"d"); assert submit(client, d["id"]).json()["status"] == "PENDING_APPROVAL"


def test_same_file_twice_gives_same_sha256_and_flags_exact_duplicate(client):
    f = draft(client, AIR)
    first = upload(client, f["id"]).json()
    second = upload(client, f["id"], name="again.png").json()
    assert first["sha256"] == second["sha256"] == ev.sha256_hex(PNG)
    assert any(d["same_finding"] for d in second["exact_duplicate_of"])
    other = draft(client, BRAKES)
    third = upload(client, other["id"]).json()
    assert any(d["repair_id"] == f["repair_id"] and not d["same_finding"] for d in third["exact_duplicate_of"])


def test_stored_file_is_returned_byte_for_byte(client):
    f = draft(client, AIR)
    e = upload(client, f["id"], PNG2, name="../../x.png").json()
    assert e["filename"] == "x.png"
    r = client.get(e["url"])
    assert r.status_code == 200 and r.content == PNG2 and r.headers["content-type"] == "image/png"
    assert ev.sha256_hex(r.content) == e["sha256"]
    assert [x["id"] for x in client.get(f"/findings/{f['id']}/evidence").json()] == [e["id"]]


def test_rejects_non_image_oversize_wrong_kind_and_unknown_finding(client, monkeypatch):
    f = draft(client, AIR)
    assert upload(client, f["id"], b"just some text", "notes.png").status_code == 415
    assert upload(client, f["id"], b"", "empty.png").status_code == 422
    assert upload(client, f["id"], MP4, "clip.mp4", kind="finding_photo").status_code == 422
    assert upload(client, f["id"], PNG, kind="after_photo").status_code == 422        # wrong stage/kind
    assert upload(client, f["id"], PNG, stage="completion", kind="after_photo").status_code == 409  # not approved yet
    assert upload(client, 99999).status_code == 404
    monkeypatch.setattr(ev, "MAX_BYTES", 10)
    assert upload(client, f["id"], PNG + b"x" * 50).status_code == 413


def test_evidence_is_frozen_after_submission(client):
    f = draft(client, BRAKES)
    upload(client, f["id"]); submit(client, f["id"])
    assert upload(client, f["id"], PNG2).status_code == 409
    assert submit(client, f["id"]).status_code == 409


def test_evidence_is_audited_with_its_hash_and_chain_still_verifies(client):
    f = draft(client, AIR)
    e = upload(client, f["id"]).json()
    events = client.get(f"{V}/audit").json()
    added = [x for x in events if x["event_type"] == "EVIDENCE_ADDED"]
    assert len(added) == 1 and added[0]["payload"]["sha256"] == e["sha256"]
    assert client.get(f"{V}/audit/verify").json()["ok"] is True


def test_reset_removes_evidence_rows_and_files(client):
    f = draft(client, AIR)
    upload(client, f["id"])
    assert any(n.startswith("finding_") for n in os.listdir(ev.upload_dir()))
    client.post("/demo/reset")
    assert client.get(f"/findings/{f['id']}/evidence").status_code == 404
    assert not any(n.startswith("finding_") for n in os.listdir(ev.upload_dir()))


def test_legacy_photo_count_path_still_works(client):
    r = client.post(f"{V}/findings", json={**AIR, "photo_count": 1})
    assert r.status_code == 201 and r.json()["status"] == "AUTO_APPROVED"
