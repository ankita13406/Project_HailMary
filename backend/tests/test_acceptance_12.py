"""THE 12 ACCEPTANCE TESTS from the plan, one test per number, all at API level with real uploaded images.
Run just these with:  pytest -q tests/test_acceptance_12.py -v"""
import os

import pytest

from app import evidence as ev

from .imaging import photo, resized
from .test_api_completion import AIR, BRAKES, GOOD, V, approved, complete, notes, upload


def routine(client, cost, code, seed):
    """A routine replacement finding with a real photo, submitted through the consent policy."""
    d = client.post(f"{V}/findings", json={**AIR, "estimated_cost_inr": cost, "component_code": code,
                                           "title": f"Item {code}", "submit": False}).json()
    upload(client, d["id"], photo(seed), "finding", "finding_photo")
    return client.post(f"/findings/{d['id']}/submit").json()


def total(client):
    return client.get(V).json()["running_total_inr"]


def test_a01_routine_400_is_auto_approved(client):
    f = routine(client, 400, "CABIN_AIR_FILTER", 1)
    assert f["status"] == "AUTO_APPROVED" and f["approved_amount_inr"] == 400 and total(client) == 400


def test_a02_further_500_routine_is_auto_approved_total_900(client):
    routine(client, 400, "CABIN_AIR_FILTER", 1)
    f = routine(client, 500, "WIPER_BLADES", 2)
    assert f["status"] == "AUTO_APPROVED" and total(client) == 900


def test_a03_further_200_routine_goes_to_customer_because_total_would_be_1100(client):
    routine(client, 400, "CABIN_AIR_FILTER", 1)
    routine(client, 500, "WIPER_BLADES", 2)
    f = routine(client, 200, "BULB", 3)
    assert f["status"] == "PENDING_APPROVAL" and f["approved_amount_inr"] is None
    assert total(client) == 900                      # pending money is not counted


def test_a04_50_rupee_safety_item_still_asks_the_customer(client):
    d = client.post(f"{V}/findings", json={**BRAKES, "estimated_cost_inr": 50, "submit": False}).json()
    upload(client, d["id"], photo(4), "finding", "finding_photo")
    assert client.post(f"/findings/{d['id']}/submit").json()["status"] == "PENDING_APPROVAL"


def test_a05_replacement_without_a_photo_is_blocked_then_allowed_once_a_photo_is_uploaded(client):
    d = client.post(f"{V}/findings", json={**BRAKES, "submit": False}).json()
    blocked = client.post(f"/findings/{d['id']}/submit").json()
    assert blocked["status"] == "BLOCKED_NEEDS_PHOTOS"
    upload(client, d["id"], photo(5), "finding", "finding_photo")
    assert client.post(f"/findings/{d['id']}/submit").json()["status"] == "PENDING_APPROVAL"


def test_a06_declining_a_safety_item_alerts_the_advisor(client):
    d = client.post(f"{V}/findings", json={**BRAKES, "submit": False}).json()
    upload(client, d["id"], photo(6), "finding", "finding_photo")
    client.post(f"/findings/{d['id']}/submit")
    r = client.post(f"/findings/{d['id']}/decision", json={"decision": "DECLINE"}).json()
    assert r["escalated_to_advisor"] is True
    assert any("declined" in m for m in notes(client, "advisor"))
    assert any(e["event_type"] == "ADVISOR_ESCALATION" for e in client.get(f"{V}/audit").json())


def test_a07_completion_with_no_after_photo_is_incomplete_submission(client):
    f = approved(client)
    v = complete(client, f["id"]).json()["verification"]
    assert v["status"] == "Incomplete Submission" and any("after_photo" in x for x in v["reasons"])


def test_a08_final_cost_2100_against_1800_needs_additional_approval_for_300(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    r = complete(client, f["id"], actual_cost_inr=2100).json()
    assert r["verification"]["status"] == "Additional Approval Required"
    assert r["verification"]["extra_authorization_inr"] == 300
    assert total(client) == 1800                     # the extra 300 is not counted until the customer approves
    assert any("300" in m for m in notes(client, "customer"))


@pytest.mark.parametrize("make", [lambda: photo(1), lambda: resized(1, 0.5)], ids=["same photo", "50% resized copy"])
def test_a09_duplicate_or_resized_copy_of_an_earlier_photo_is_review_required(client, make):
    f = approved(client, seed=1)
    upload(client, f["id"], make(), "completion", "after_photo")
    v = complete(client, f["id"]).json()["verification"]
    assert v["status"] == "Review Required" and v["checks"]["no_duplicate_images"] is False


def test_a10_editing_one_audit_row_makes_verification_fail_at_that_entry(client):
    approved(client)
    assert client.get(f"{V}/audit/verify").json()["ok"] is True
    client.post("/demo/tamper/V-1001?seq=4")
    bad = client.get(f"{V}/audit/verify").json()
    assert bad["ok"] is False and bad["first_bad_seq"] == 4


def test_a11_reset_restores_the_seed_data_exactly(client):
    def seed_state():
        v = client.get(V).json()
        return {"visit": (v["id"], v["customer_name"], v["vehicle"]), "profile": v["profile"], "findings": v["findings"],
                "total": v["running_total_inr"], "notes": client.get(f"{V}/notifications").json(),
                "audit": [(e["seq"], e["event_type"], e["payload"]) for e in client.get(f"{V}/audit").json()],
                "verify_ok": client.get(f"{V}/audit/verify").json()["ok"]}
    fresh = seed_state()
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"], actual_cost_inr=2100)
    client.put(f"{V}/profile", json={"spend_limit_inr": 300})
    client.post(f"{V}/simulate", json={"event": "part_delayed"})
    assert seed_state() != fresh
    client.post("/demo/reset")
    assert seed_state() == fresh
    assert [e[1] for e in fresh["audit"]] == ["VISIT_CREATED", "PROFILE_SET"]
    leftovers = [n for n in os.listdir(ev.upload_dir()) if n.startswith("finding_")] if os.path.isdir(ev.upload_dir()) else []
    assert leftovers == []                           # uploaded files are removed too


def test_a12_with_the_llm_unreachable_the_fallback_explanation_still_appears(client, monkeypatch):
    class Unreachable:                               # any use of the model raises, like a dead network
        def __getattr__(self, name):
            raise ConnectionError("model unreachable")
        def __call__(self, *a, **k):
            raise ConnectionError("model unreachable")
    monkeypatch.setattr("app.main.get_llm", lambda: Unreachable())
    d = client.post(f"{V}/findings", json={**AIR, "submit": False}).json()
    x = d["explanation"]
    assert x and x["source"] == "fallback" and x["summary"]
