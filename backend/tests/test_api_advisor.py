"""Day 3: customer decisions, the Ask-a-question loop, advisor follow-up after a declined safety repair."""
V = "/visits/V-1001"
BRAKES = dict(component_code="BRAKE_PAD_FRONT", title="Replace front brake pads",
              technician_note="Front brake pads worn below service limit.", category="safety",
              is_replacement=True, estimated_cost_inr=1800, photo_count=2)
AIR = dict(component_code="CABIN_AIR_FILTER", title="Replace cabin air filter",
           technician_note="Cabin air filter is dirty.", category="routine",
           is_replacement=True, estimated_cost_inr=400, photo_count=1)


def make(client, body=BRAKES, **over):
    r = client.post(f"{V}/findings", json={**body, **over})
    assert r.status_code == 201, r.text
    return r.json()


def decide(client, fid, decision, note=None):
    return client.post(f"/findings/{fid}/decision", json={"decision": decision, "note": note})


def reply(client, fid, message="Hello", reopen=False):
    return client.post(f"/findings/{fid}/advisor-reply", json={"message": message, "reopen": reopen})


def notes(client, audience):
    return [n["message"] for n in client.get(f"{V}/notifications", params={"audience": audience}).json()]


def test_approve_records_decision_history_and_total(client):
    f = make(client)
    assert decide(client, f["id"], "APPROVE").json()["finding"]["status"] == "APPROVED"
    hist = client.get(f"/findings/{f['id']}/decisions").json()
    assert [(h["actor"], h["decision"], h["amount_inr"]) for h in hist] == [("customer", "APPROVE", 1800)]
    assert client.get(V).json()["running_total_inr"] == 1800


def test_auto_approved_item_shows_system_decision(client):
    f = make(client, AIR)
    hist = client.get(f"/findings/{f['id']}/decisions").json()
    assert [(h["actor"], h["decision"]) for h in hist] == [("system", "AUTO_APPROVED")]


def test_ask_question_goes_to_advisor_and_advisor_reply_reopens_for_customer(client):
    f = make(client)
    r = decide(client, f["id"], "ASK", "Is it urgent?").json()
    assert r["finding"]["status"] == "CLARIFICATION_REQUESTED" and not r["escalated_to_advisor"]
    assert any("Is it urgent?" in m for m in notes(client, "advisor"))
    rep = reply(client, f["id"], "Please do it this week.").json()
    assert rep["status"] == "PENDING_APPROVAL"
    assert any("Please do it this week." in m for m in notes(client, "customer"))
    assert decide(client, f["id"], "APPROVE").json()["finding"]["status"] == "APPROVED"
    actors = [(h["actor"], h["decision"]) for h in client.get(f"/findings/{f['id']}/decisions").json()]
    assert actors == [("customer", "ASK"), ("advisor", "REPLY"), ("customer", "APPROVE")]


def test_customer_can_decide_without_waiting_for_the_advisor(client):
    f = make(client)
    decide(client, f["id"], "ASK", "Question")
    assert decide(client, f["id"], "DECLINE").json()["finding"]["status"] == "DECLINED"


def test_declined_safety_repair_escalates_then_advisor_follow_up(client):
    f = make(client)
    r = decide(client, f["id"], "DECLINE").json()
    assert r["escalated_to_advisor"] and "safe to drive" in r["customer_message"]
    follow = reply(client, f["id"], "Called the customer.").json()
    assert follow["status"] == "DECLINED"                      # follow-up alone does not reopen
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert "ADVISOR_ESCALATION" in events and "ADVISOR_FOLLOW_UP" in events


def test_advisor_can_reopen_a_declined_safety_repair_for_the_customer(client):
    f = make(client)
    decide(client, f["id"], "DECLINE")
    assert reply(client, f["id"], "Let's talk it through.", reopen=True).json()["status"] == "PENDING_APPROVAL"
    assert decide(client, f["id"], "APPROVE").json()["finding"]["status"] == "APPROVED"
    assert client.get(V).json()["running_total_inr"] == 1800


def test_advisor_reply_not_allowed_when_nothing_to_answer(client):
    pending = make(client)                       # waiting for the customer
    assert reply(client, pending["id"]).status_code == 409
    routine = make(client, AIR, estimated_cost_inr=5000)   # over the limit: pending, routine
    decide(client, routine["id"], "DECLINE")                # declined ROUTINE work needs no advisor
    assert reply(client, routine["id"]).status_code == 409
    assert reply(client, 99999).status_code == 404
    assert client.get("/findings/99999/decisions").status_code == 404


def test_reply_validation(client):
    f = make(client)
    decide(client, f["id"], "ASK", "q")
    assert client.post(f"/findings/{f['id']}/advisor-reply", json={"message": ""}).status_code == 422
    assert client.post(f"/findings/{f['id']}/advisor-reply", json={"message": "x" * 501}).status_code == 422


def test_whole_conversation_is_audited_and_chain_verifies_then_detects_tampering(client):
    f = make(client)
    decide(client, f["id"], "ASK", "Why now?")
    reply(client, f["id"], "Pads are below the limit.")
    decide(client, f["id"], "APPROVE")
    events = [e["event_type"] for e in client.get(f"{V}/audit").json()]
    assert events[-3:] == ["CUSTOMER_DECISION", "ADVISOR_REPLY", "CUSTOMER_DECISION"]
    assert client.get(f"{V}/audit/verify").json()["ok"] is True
    client.post("/demo/tamper/V-1001", params={"seq": 5})
    r = client.get(f"{V}/audit/verify").json()
    assert r["ok"] is False and r["first_bad_seq"] == 5


def test_every_customer_decision_is_confirmed_in_the_customer_notifications(client):
    a = make(client)
    decide(client, a["id"], "ASK", "Is it urgent?")
    assert any("Your question about Replace front brake pads was sent to the service advisor" in m and "Is it urgent?" in m
               for m in notes(client, "customer"))
    decide(client, a["id"], "APPROVE")
    assert any(m.startswith("You approved Replace front brake pads (₹1800)") for m in notes(client, "customer"))
    b = make(client, component_code="BRAKE_ROTOR_FRONT", title="Replace front rotors")
    decide(client, b["id"], "DECLINE")
    assert any("You declined Replace front rotors. A service advisor will contact you." in m for m in notes(client, "customer"))
    r = make(client, AIR, estimated_cost_inr=5000)            # routine, over the limit: asks the customer
    decide(client, r["id"], "DECLINE")
    assert any(m == "You declined Replace cabin air filter." for m in notes(client, "customer"))
