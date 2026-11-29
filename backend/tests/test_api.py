"""Acceptance tests 1-6, 10, 11 through the real API + database (SQLite in tests, Postgres in Docker)."""
V = "/visits/V-1001"

AIR = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
           technician_note="Cabin air filter is dirty.", category="routine",
           is_replacement=True, estimated_cost_inr=400, photo_count=1)
BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800, photo_count=2)


def post(client, body, **over):
    r = client.post(f"{V}/findings", json={**body, **over})
    assert r.status_code == 201, r.text
    return r.json()


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_01_02_03_running_total_across_findings(client):
    a = post(client, AIR)
    assert a["status"] == "AUTO_APPROVED" and a["repair_id"] == "RX-0001"
    b = post(client, AIR, estimated_cost_inr=500, component_code="WIPER_BLADES", title="Wiper blades")
    assert b["status"] == "AUTO_APPROVED"
    assert client.get(V).json()["running_total_inr"] == 900
    c = post(client, AIR, estimated_cost_inr=200, component_code="BULB", title="Bulb")
    assert c["status"] == "PENDING_APPROVAL" and "1100" in c["policy_reason"]
    assert client.get(V).json()["running_total_inr"] == 900  # pending does not count


def test_04_safety_always_asks(client):
    assert post(client, BRAKES, estimated_cost_inr=50)["status"] == "PENDING_APPROVAL"


def test_05_replacement_without_photo_blocked_then_allowed(client):
    assert post(client, AIR, photo_count=0)["status"] == "BLOCKED_NEEDS_PHOTOS"
    assert post(client, AIR, photo_count=1)["status"] == "AUTO_APPROVED"


def test_approval_counts_toward_total(client):
    b = post(client, BRAKES)
    r = client.post(f"/findings/{b['id']}/decision", json={"decision": "APPROVE"}).json()
    assert r["finding"]["status"] == "APPROVED" and r["finding"]["approved_amount_inr"] == 1800
    assert client.get(V).json()["running_total_inr"] == 1800


def test_06_declining_safety_alerts_advisor(client):
    b = post(client, BRAKES)
    r = client.post(f"/findings/{b['id']}/decision", json={"decision": "DECLINE"}).json()
    assert r["escalated_to_advisor"] is True and "safe to drive" in r["customer_message"]
    notes = client.get(f"{V}/notifications", params={"audience": "advisor"}).json()
    assert any("declined" in n["message"].lower() for n in notes)


def test_decision_on_finalised_finding_conflicts(client):
    a = post(client, AIR)  # already auto-approved
    assert client.post(f"/findings/{a['id']}/decision", json={"decision": "APPROVE"}).status_code == 409


def test_profile_update_changes_policy_and_is_audited(client):
    client.put(f"{V}/profile", json={"spend_limit_inr": 300})
    assert post(client, AIR)["status"] == "PENDING_APPROVAL"  # 400 > 300
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert "PROFILE_UPDATED" in events


def test_explanation_is_attached_and_never_claims_diagnosis(client):
    e = post(client, BRAKES)["explanation"]
    assert e["source"] in ("fallback", "llm") and "not a diagnosis" in e["limits"]


def test_10_tamper_test_detects_edit_at_exact_entry(client):
    post(client, AIR)
    post(client, BRAKES)
    assert client.get(f"{V}/audit/verify").json()["ok"] is True
    assert client.post("/demo/tamper/V-1001", params={"seq": 3}).json()["tampered_seq"] == 3
    r = client.get(f"{V}/audit/verify").json()
    assert r["ok"] is False and r["first_bad_seq"] == 3


def test_11_reset_restores_exact_seed_state(client):
    post(client, AIR)
    post(client, BRAKES)
    client.post("/demo/tamper/V-1001", params={"seq": 3})
    client.post("/demo/reset")
    v = client.get(V).json()
    assert v["findings"] == [] and v["running_total_inr"] == 0 and v["profile"]["spend_limit_inr"] == 1000
    assert len(client.get(f"{V}/audit").json()) == 2
    assert client.get(f"{V}/audit/verify").json()["ok"] is True
