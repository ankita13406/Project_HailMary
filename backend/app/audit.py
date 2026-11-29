"""Append-only, hash-chained audit log. PURE FUNCTIONS: tamper-EVIDENT, not tamper-proof.

entry_hash = SHA256(prev_hash | event_type | canonical_json(payload) | ts_iso)
Altering any earlier entry breaks verification from that entry onward.
Anyone with database write access could recompute the whole chain, so this shows
that records were not changed afterwards; it does not prove the submissions were truthful.
"""
import hashlib
import json

GENESIS_HASH = "0" * 64


def canonical_json(payload: dict) -> str:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def compute_hash(prev_hash: str, event_type: str, payload: dict, ts_iso: str) -> str:
    raw = "|".join([prev_hash, event_type, canonical_json(payload), ts_iso])
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def build_entry(prev_hash: str, seq: int, event_type: str, payload: dict, ts_iso: str) -> dict:
    return {
        "seq": seq,
        "event_type": event_type,
        "payload": payload,
        "ts": ts_iso,
        "prev_hash": prev_hash,
        "entry_hash": compute_hash(prev_hash, event_type, payload, ts_iso),
    }


def verify_chain(entries: list[dict]) -> dict:
    """entries must be ordered by seq. Returns {ok, checked, first_bad_seq, reason}."""
    prev = GENESIS_HASH
    for i, e in enumerate(entries):
        if e["prev_hash"] != prev:
            return {"ok": False, "checked": i, "first_bad_seq": e["seq"],
                    "reason": "prev_hash does not match the previous entry"}
        expected = compute_hash(e["prev_hash"], e["event_type"], e["payload"], e["ts"])
        if e["entry_hash"] != expected:
            return {"ok": False, "checked": i, "first_bad_seq": e["seq"],
                    "reason": "entry content does not match its hash (entry was altered)"}
        prev = e["entry_hash"]
    return {"ok": True, "checked": len(entries), "first_bad_seq": None, "reason": None}
