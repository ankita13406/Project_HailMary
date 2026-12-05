"""Day 4 acceptance tests 7, 8, 9 at API level, with real uploaded images: completion proof, verification,
extra approval, reused / resized photos, and the audit trail."""
from .imaging import brighter, jpeg, photo, resized

V = "/visits/V-1001"
BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800)
AIR = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
           technician_note="Cabin air filter is dirty.", category="routine", is_replacement=True, estimated_cost_inr=400)
GOOD = dict(actual_cost_inr=1800, part_manufacturer="Brand X", part_number="ABC123", technician_confirmed=True)


def upload(client, fid, data, stage, kind, name="p.png"):
    r = client.post(f"/findings/{fid}/evidence", data={"stage": stage, "kind": kind}, files={"file": (name, data, "application/octet-stream")})
    assert r.status_code == 201, r.text
    return r.json()


def approved(client, body=BRAKES, seed=1):
    """A finding with a real 'before' photo, approved by the customer (or auto-approved)."""
    d = client.post(f"{V}/findings", json={**body, "submit": False}).json()
    upload(client, d["id"], photo(seed), "finding", "finding_photo")
    f = client.post(f"/findings/{d['id']}/submit").json()
    if f["status"] == "PENDING_APPROVAL":
        f = client.post(f"/findings/{d['id']}/decision", json={"decision": "APPROVE"}).json()["finding"]
    assert f["status"] in ("APPROVED", "AUTO_APPROVED"), f
    return f


def complete(client, fid, **body):
    return client.post(f"/findings/{fid}/completion", json={**GOOD, **body})


def status_of(client, fid):
    return next(f for f in client.get(V).json()["findings"] if f["id"] == fid)["status"]


def notes(client, aud):
    return [n["message"] for n in client.get(f"{V}/notifications", params={"audience": aud}).json()]


# ---- test 7: missing mandatory evidence ----
def test_07_missing_after_photo_is_incomplete_submission(client):
    f = approved(client)
    r = complete(client, f["id"])
    assert r.status_code == 200
    v = r.json()["verification"]
    assert v["status"] == "Incomplete Submission" and not v["checks"]["evidence_complete"]
    assert any("after_photo" in x for x in v["reasons"])
    assert status_of(client, f["id"]) == "COMPLETION_INCOMPLETE"
    assert any("incomplete" in m for m in notes(client, "technician"))


def test_07b_adding_the_after_photo_and_resubmitting_completes_the_documentation(client):
    f = approved(client)
    complete(client, f["id"])
    upload(client, f["id"], photo(2), "completion", "after_photo")
    v = complete(client, f["id"]).json()["verification"]
    assert v["status"] == "Documentation Complete" and all(v["checks"].values())
    assert status_of(client, f["id"]) == "DOCUMENTED"
    assert any("not an inspection" in m for m in notes(client, "customer"))


def test_part_details_and_confirmation_are_mandatory(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    assert complete(client, f["id"], part_number="").json()["verification"]["status"] == "Incomplete Submission"
    assert complete(client, f["id"], technician_confirmed=False).json()["verification"]["status"] == "Incomplete Submission"


# ---- test 8: cost overrun needs fresh authorization ----
def test_08_cost_2100_vs_1800_requires_extra_approval_of_300(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    v = complete(client, f["id"], actual_cost_inr=2100).json()["verification"]
    assert v["status"] == "Additional Approval Required" and v["extra_authorization_inr"] == 300
    assert status_of(client, f["id"]) == "ADDITIONAL_APPROVAL_PENDING"
    assert any("₹300" in m and "not approved unless you approve" in m for m in notes(client, "customer"))
    assert client.get(V).json()["running_total_inr"] == 1800            # the extra is NOT counted until approved


def test_08b_customer_approves_the_extra_and_documentation_completes(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"], actual_cost_inr=2100)
    r = client.post(f"/findings/{f['id']}/extra-decision", json={"decision": "APPROVE"}).json()
    assert r["verification"]["status"] == "Documentation Complete"
    assert r["finding"]["approved_amount_inr"] == 2100 and r["finding"]["status"] == "DOCUMENTED"
    assert client.get(V).json()["running_total_inr"] == 2100
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert "EXTRA_APPROVAL_REQUESTED" in events and "EXTRA_DECISION" in events
    assert client.get(f"{V}/audit/verify").json()["ok"] is True


def test_08c_declined_extra_alerts_advisor_and_technician_can_correct_the_bill(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"], actual_cost_inr=2100)
    client.post(f"/findings/{f['id']}/extra-decision", json={"decision": "DECLINE", "note": "Too much"})
    assert status_of(client, f["id"]) == "EXTRA_DECLINED"
    assert any("declined the extra" in m for m in notes(client, "advisor"))
    assert client.get(V).json()["running_total_inr"] == 1800
    v = complete(client, f["id"], actual_cost_inr=1800).json()["verification"]       # corrected bill
    assert v["status"] == "Documentation Complete" and status_of(client, f["id"]) == "DOCUMENTED"


def test_lower_final_cost_is_fine(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    assert complete(client, f["id"], actual_cost_inr=1500).json()["verification"]["status"] == "Documentation Complete"


def test_changed_scope_needs_approval_and_approval_updates_the_record(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    v = complete(client, f["id"], component_code="BRAKE_ROTOR_FRONT", part_number="BP-1001").json()["verification"]
    assert v["status"] == "Additional Approval Required" and not v["checks"]["repair_matches"] and v["extra_authorization_inr"] == 0
    assert "a change to the approved work" in " ".join(notes(client, "customer"))
    client.post(f"/findings/{f['id']}/extra-decision", json={"decision": "APPROVE"})
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert "SCOPE_CHANGE_APPROVED" in events


# ---- test 9: reused, resized or re-saved photos ----
def test_09_reusing_the_before_photo_as_the_after_photo_needs_review(client):
    f = approved(client, seed=1)
    upload(client, f["id"], photo(1), "completion", "after_photo")                  # same image as the BEFORE photo
    v = complete(client, f["id"]).json()["verification"]
    assert v["status"] == "Review Required" and not v["checks"]["no_duplicate_images"]
    assert status_of(client, f["id"]) == "COMPLETION_REVIEW"
    assert any("needs review" in m for m in notes(client, "advisor"))


def test_09b_resized_and_resaved_copies_are_caught_too(client):
    for make_copy in (lambda: resized(1, 0.5), lambda: jpeg(1, 60), lambda: brighter(1)):
        client.post("/demo/reset")
        f = approved(client, seed=1)
        e = upload(client, f["id"], make_copy(), "completion", "after_photo")
        assert e["similar_images"] and e["similar_images"][0]["same_finding"]      # flagged already at upload
        assert complete(client, f["id"]).json()["verification"]["status"] == "Review Required"


def test_09c_a_photo_reused_from_another_repair_is_caught(client):
    brakes = approved(client, seed=1)
    air = approved(client, AIR, seed=5)
    upload(client, air["id"], photo(1), "completion", "after_photo")                # brake photo used for the filter job
    v = complete(client, air["id"], actual_cost_inr=400, part_number="CAF-200").json()["verification"]
    assert v["status"] == "Review Required"


def test_09d_a_genuinely_different_photo_passes(client):
    f = approved(client, seed=1)
    e = upload(client, f["id"], photo(2), "completion", "after_photo")
    assert e["similar_images"] == [] and e["phash"]
    assert complete(client, f["id"]).json()["verification"]["status"] == "Documentation Complete"


def test_unknown_part_number_needs_review(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    assert complete(client, f["id"], part_number="ZZZ999").json()["verification"]["status"] == "Review Required"


# ---- rules, guards and records ----
def test_incomplete_outranks_other_problems_but_every_reason_is_listed(client):
    f = approved(client)
    v = complete(client, f["id"], actual_cost_inr=2100, part_number="ZZZ999").json()["verification"]
    assert v["status"] == "Incomplete Submission" and v["extra_authorization_inr"] == 300
    assert len(v["reasons"]) >= 3


def test_completion_guards(client):
    d = client.post(f"{V}/findings", json={**BRAKES, "submit": False}).json()
    assert complete(client, d["id"]).status_code == 409                              # draft: nothing approved yet
    assert complete(client, 99999).status_code == 404
    f = approved(client)
    assert client.post(f"/findings/{f['id']}/completion", json={**GOOD, "actual_cost_inr": 0}).status_code == 422
    assert client.post(f"/findings/{f['id']}/extra-decision", json={"decision": "APPROVE"}).status_code == 409
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"])
    assert complete(client, f["id"]).status_code == 409                              # DOCUMENTED is final


def test_completion_photos_can_be_added_while_waiting_for_corrections(client):
    f = approved(client)
    complete(client, f["id"])                                                         # incomplete
    r = client.post(f"/findings/{f['id']}/evidence", data={"stage": "completion", "kind": "after_photo"},
                    files={"file": ("a.png", photo(3), "application/octet-stream")})
    assert r.status_code == 201


def test_visit_payload_and_completion_endpoint_show_the_verification(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"], actual_cost_inr=2100)
    row = next(x for x in client.get(V).json()["findings"] if x["id"] == f["id"])
    assert row["verification"]["status"] == "Additional Approval Required"
    c = client.get(f"/findings/{f['id']}/completion").json()
    assert c["completion"]["actual_cost_inr"] == 2100 and c["approved_amount_inr"] == 1800
    assert [e["kind"] for e in c["evidence"]] == ["after_photo"]
    assert client.get("/findings/99999/completion").status_code == 404


def test_approved_amount_stays_counted_after_documentation_and_audit_chain_is_intact(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"])
    assert client.get(V).json()["running_total_inr"] == 1800
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert events.count("COMPLETION_SUBMITTED") == 1 and "VERIFICATION_RESULT" in events
    assert client.get(f"{V}/audit/verify").json()["ok"] is True
    client.post("/demo/tamper/V-1001", params={"seq": len(events)})
    assert client.get(f"{V}/audit/verify").json()["ok"] is False
