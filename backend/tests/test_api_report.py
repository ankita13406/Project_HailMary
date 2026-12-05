"""Day 5: the repair record report, the ETA endpoint and the simulation buttons, with real uploaded images."""
from .imaging import photo
from .test_api_completion import AIR, BRAKES, GOOD, V, approved, complete, notes, upload


def report(client):
    r = client.get(f"{V}/report")
    assert r.status_code == 200, r.text
    return r.json()


def documented_brakes(client, cost=1800):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    r = complete(client, f["id"], actual_cost_inr=cost)
    assert r.json()["verification"]["status"] == "Documentation Complete", r.text
    return f



def test_empty_visit_report(client):
    r = report(client)
    assert r["repairs"] == [] and r["totals"]["approved_total_inr"] == 0
    assert r["integrity"]["ok"] is True and r["eta"]["state"] == "no_work"
    assert "not independently certified" in r["disclaimer"]


def test_report_unknown_visit_is_404(client):
    assert client.get("/visits/NOPE/report").status_code == 404
    assert client.get("/visits/NOPE/eta").status_code == 404


def test_report_numbers_match_the_database(client):
    f = documented_brakes(client)
    approved(client, AIR, seed=7)                       # a second, auto-approved, not yet documented
    r = report(client)
    brakes = next(x for x in r["repairs"] if x["finding_id"] == f["id"])
    visit = client.get(V).json()
    assert brakes["approved_amount_inr"] == 1800 and brakes["actual_cost_inr"] == 1800 and brakes["cost_difference_inr"] == 0
    assert brakes["status_label"] == "Documentation Complete" and brakes["verification"]["status"] == "Documentation Complete"
    assert brakes["part"] == {"manufacturer": "Brand X", "part_number": "ABC123"}
    assert r["totals"]["approved_total_inr"] == visit["running_total_inr"] == 2200
    assert r["totals"]["actual_documented_total_inr"] == 1800
    assert (r["totals"]["documented_count"], r["totals"]["open_count"]) == (1, 1)
    assert len(r["repairs"]) == len(visit["findings"])


def test_report_has_before_and_after_photos_that_can_be_downloaded(client):
    f = documented_brakes(client)
    brakes = report(client)["repairs"][0]
    assert len(brakes["before_photos"]) == 1 and len(brakes["after_photos"]) == 1
    assert brakes["before_photos"][0]["sha256"] != brakes["after_photos"][0]["sha256"]
    got = client.get(brakes["after_photos"][0]["url"])
    assert got.status_code == 200 and got.headers["content-type"] == "image/png"


def test_report_shows_the_cost_overrun_and_what_the_customer_decided(client):
    f = approved(client)
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"], actual_cost_inr=2100)
    r = report(client)["repairs"][0]
    assert r["status_label"] == "Additional Approval Required"
    assert r["verification"]["extra_authorization_inr"] == 300 and r["cost_difference_inr"] == 300
    client.post(f"/findings/{f['id']}/extra-decision", json={"decision": "APPROVE"})
    r = report(client)
    assert r["repairs"][0]["status_label"] == "Documentation Complete"
    assert r["totals"]["approved_total_inr"] == 2100
    assert any(d["decision"] == "EXTRA_APPROVE" for d in r["repairs"][0]["decisions"])


def test_report_does_not_list_drafts(client):
    client.post(f"{V}/findings", json={**BRAKES, "submit": False})
    assert report(client)["repairs"] == []


def test_report_reads_but_never_changes_anything(client):
    documented_brakes(client)
    before = client.get(f"{V}/audit").json()
    report(client); report(client)
    assert client.get(f"{V}/audit").json() == before


def test_tampering_shows_in_the_report(client):
    documented_brakes(client)
    assert report(client)["integrity"]["ok"] is True
    client.post("/demo/tamper/V-1001?seq=3")
    i = report(client)["integrity"]
    assert i["ok"] is False and i["first_bad_seq"] == 3 and "altered at entry 3" in i["statement"]


# ---- ETA and simulation ----
def test_eta_follows_the_workflow(client):
    assert client.get(f"{V}/eta").json()["state"] == "no_work"
    f = approved(client)
    e = client.get(f"{V}/eta").json()
    assert e["state"] == "on_track" and e["minutes"] == 180 and e["ready_at"]
    upload(client, f["id"], photo(2), "completion", "after_photo")
    complete(client, f["id"])
    assert client.get(f"{V}/eta").json()["state"] == "done"


def test_part_delayed_button_moves_the_eta_by_24_hours_and_tells_both_people(client):
    approved(client)
    r = client.post(f"{V}/simulate", json={"event": "part_delayed"})
    assert r.status_code == 200
    e = r.json()
    assert e["state"] == "delayed" and e["minutes"] == 180 + 1440 and e["simulation"]["part_delayed"] is True
    assert any("Delayed" in m for m in notes(client, "customer"))
    assert any("ETA changed" in m for m in notes(client, "technician"))
    back = client.post(f"{V}/simulate", json={"event": "part_arrived"}).json()
    assert back["state"] == "on_track" and back["minutes"] == 180


def test_customer_slow_button_only_bites_when_the_customer_is_being_waited_on(client):
    d = client.post(f"{V}/findings", json={**BRAKES, "submit": False}).json()
    upload(client, d["id"], photo(1), "finding", "finding_photo")
    client.post(f"/findings/{d['id']}/submit")                              # now PENDING_APPROVAL
    e = client.post(f"{V}/simulate", json={"event": "customer_slow"}).json()
    assert e["state"] == "delayed" and e["minutes"] == 180 + 30 + 120
    client.post(f"/findings/{d['id']}/decision", json={"decision": "APPROVE"})
    after = client.get(f"{V}/eta").json()
    assert after["state"] == "on_track" and after["minutes"] == 180            # nobody is waiting any more


def test_simulation_is_recorded_in_the_audit_chain_and_the_chain_stays_valid(client):
    approved(client)
    client.post(f"{V}/simulate", json={"event": "part_delayed"})
    assert any(e["event_type"] == "ETA_SIMULATION" for e in client.get(f"{V}/audit").json())
    assert client.get(f"{V}/audit/verify").json()["ok"] is True


def test_reset_clears_the_simulation(client):
    approved(client)
    client.post(f"{V}/simulate", json={"event": "part_delayed"})
    client.post("/demo/reset")
    assert client.get(f"{V}/eta").json()["simulation"] == {"part_delayed": False, "customer_slow": False}


def test_unknown_simulation_event_is_rejected(client):
    assert client.post(f"{V}/simulate", json={"event": "meteor"}).status_code == 422


def test_simulation_is_blocked_when_demo_mode_is_off(client, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "0")
    assert client.post(f"{V}/simulate", json={"event": "part_delayed"}).status_code == 403
