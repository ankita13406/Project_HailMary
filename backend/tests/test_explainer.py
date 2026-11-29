"""Acceptance test 12: the AI explanation never blocks or endangers the demo."""
from app.explainer import explain, fallback_explanation

NOTE = "Front brake pads worn below the service limit."


def good_llm(note, title, cat):
    return {"summary": "Your front brake pads are worn.", "why_recommended": "The technician found them below the service limit.",
            "if_delayed": "Ask your advisor what delaying this could mean."}


def test_12_llm_down_uses_fallback():
    def broken(*a):
        raise TimeoutError("API unreachable")
    r = explain(NOTE, "Replace front brake pads", "safety", "BRAKE_PAD_FRONT", llm=broken)
    assert r["source"] == "fallback" and NOTE in r["why_recommended"]


def test_no_llm_uses_fallback():
    assert explain(NOTE, "Replace front brake pads", "safety")["source"] == "fallback"


def test_good_llm_output_accepted():
    assert explain(NOTE, "Replace front brake pads", "safety", "BRAKE_PAD_FRONT", llm=good_llm)["source"] == "llm"


def test_safe_to_drive_claim_rejected():
    bad = lambda n, t, c: {**good_llm(n, t, c), "summary": "Your brake pads are worn but it is safe to drive."}
    assert explain(NOTE, "Replace front brake pads", "safety", llm=bad)["source"] == "fallback"


def test_diagnosis_wording_rejected():
    bad = lambda n, t, c: {**good_llm(n, t, c), "why_recommended": "Our diagnosis shows pad wear."}
    assert explain(NOTE, "Replace front brake pads", "safety", llm=bad)["source"] == "fallback"


def test_invented_component_rejected():
    bad = lambda n, t, c: {**good_llm(n, t, c), "if_delayed": "Your engine could also be damaged."}
    assert explain(NOTE, "Replace front brake pads", "safety", llm=bad)["source"] == "fallback"


def test_schema_violation_falls_back():
    assert explain(NOTE, "Replace front brake pads", "safety", llm=lambda *a: {"summary": "only this"})["source"] == "fallback"


def test_fallback_passes_its_own_validator():
    from app.explainer import Explanation, validate_explanation
    fb = fallback_explanation("Replace front brake pads", NOTE, "safety")
    exp = Explanation(**{k: v for k, v in fb.items() if k != "source"})
    assert validate_explanation(exp, NOTE + " Replace front brake pads") == []
