"""Acceptance test 10 at the pure level: tamper-evident chain."""
import copy

from app import audit


def make_chain(n=4):
    entries, prev = [], audit.GENESIS_HASH
    for i in range(1, n + 1):
        e = audit.build_entry(prev, i, "EVENT", {"i": i, "amount": 100 * i}, f"2026-12-01T10:00:0{i}+00:00")
        entries.append(e)
        prev = e["entry_hash"]
    return entries


def test_valid_chain_verifies():
    assert audit.verify_chain(make_chain())["ok"] is True


def test_editing_a_payload_breaks_at_that_entry():
    chain = make_chain()
    chain[1]["payload"]["amount"] = 1
    r = audit.verify_chain(chain)
    assert r["ok"] is False and r["first_bad_seq"] == 2


def test_removing_an_entry_is_detected():
    chain = make_chain()
    del chain[1]
    r = audit.verify_chain(chain)
    assert r["ok"] is False and r["first_bad_seq"] == 3


def test_reordering_is_detected():
    chain = make_chain()
    chain[1], chain[2] = chain[2], chain[1]
    assert audit.verify_chain(chain)["ok"] is False


def test_canonical_json_is_key_order_independent():
    assert audit.canonical_json({"a": 1, "b": 2}) == audit.canonical_json({"b": 2, "a": 1})


def test_known_limit_whole_chain_can_be_recomputed():
    """Documented limitation: someone with DB write access can rebuild a consistent chain."""
    chain = make_chain()
    forged, prev = [], audit.GENESIS_HASH
    for e in copy.deepcopy(chain):
        e["payload"]["amount"] = 0
        e = audit.build_entry(prev, e["seq"], e["event_type"], e["payload"], e["ts"])
        forged.append(e)
        prev = e["entry_hash"]
    assert audit.verify_chain(forged)["ok"] is True  # tamper-EVIDENT, not tamper-proof
