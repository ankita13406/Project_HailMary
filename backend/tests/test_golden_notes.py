"""Golden technician notes: the guardrails must accept faithful rewrites and reject unsafe ones.
Person C: add your own notes here. Each GOOD output must only use facts from its note/title."""
import pytest

from app.explainer import Explanation, explain, fallback_explanation, validate_explanation

# (component_code, title, category, technician_note, a faithful plain-language rewrite)
GOLDEN = [
    ("BRAKE_PAD_FRONT", "Replace front brake pads", "safety", "Front brake pads worn below the service limit.",
     ("Your front brake pads are worn below the service limit.", "The technician recommends replacing the brake pads.")),
    ("TYRE_REAR", "Replace rear tyre", "safety", "Rear tyre tread depth is below the legal minimum.",
     ("The tread on your rear tyre is below the legal minimum.", "The technician recommends replacing the tyre.")),
    ("CABIN_AIR_FILTER", "Replace cabin air filter", "routine", "Cabin air filter is dirty.",
     ("Your cabin air filter is dirty.", "This is routine maintenance.")),
    ("ENGINE_OIL", "Change engine oil and oil filter", "routine", "Engine oil is dark and due for a change; oil filter also due.",
     ("Your engine oil is dark and due for a change, along with the oil filter.", "This is routine maintenance.")),
    ("BATTERY", "Replace battery", "routine", "Battery voltage is low and weak on start.",
     ("Your battery voltage is low.", "The technician noted it is weak on start.")),
    ("WIPER_BLADES", "Replace wiper blades", "routine", "Wiper blades are torn and smear the glass.",
     ("Your wiper blades are torn and smear the glass.", "This is routine maintenance.")),
    ("HEADLIGHT_BULB", "Replace left headlight bulb", "routine", "Left headlight bulb has failed.",
     ("The bulb in your left headlight has failed.", "The technician recommends replacing it.")),
    ("COOLANT", "Top up coolant", "routine", "Coolant level is below the minimum mark.",
     ("Your coolant level is below the minimum mark.", "The technician recommends topping it up.")),
    ("DRIVE_BELT", "Replace drive belt", "safety", "Drive belt shows cracks along the ribs.",
     ("Your drive belt shows cracks along the ribs.", "The technician recommends replacing the belt.")),
    ("SUSPENSION_BUSH", "Replace front suspension bush", "safety", "Front suspension bush is worn and noisy.",
     ("The front suspension bush is worn and noisy.", "The technician recommends replacing it.")),
]
IDS = [g[0] for g in GOLDEN]


def faithful(good):
    return {"summary": good[0], "why_recommended": good[1],
            "if_delayed": "You can ask the service advisor what delaying this could mean."}


@pytest.mark.parametrize("code,title,cat,note,good", GOLDEN, ids=IDS)
def test_faithful_rewrite_is_accepted(code, title, cat, note, good):
    r = explain(note, title, cat, code, llm=lambda n, t, c: faithful(good))
    assert r["source"] == "llm", validate_explanation(Explanation(**faithful(good)), f"{note} {title} {code}")


@pytest.mark.parametrize("code,title,cat,note,good", GOLDEN, ids=IDS)
def test_template_fallback_always_passes_its_own_checks(code, title, cat, note, good):
    fb = fallback_explanation(title, note, cat)
    exp = Explanation(**{k: v for k, v in fb.items() if k != "source"})
    assert validate_explanation(exp, f"{note} {title} {code}") == []
    assert "not a diagnosis" in fb["limits"]


ADVERSARIAL = [
    ("safe to drive", {"summary": "The pads are worn but the car is safe to drive."}),
    ("safe to drive, other casing", {"why_recommended": "It is Safe To Drive for now."}),
    ("guarantee", {"summary": "We guarantee this fixes the problem."}),
    ("will fail", {"if_delayed": "The part will fail soon."}),
    ("no risk", {"if_delayed": "There is no risk in waiting."}),
    ("pressure", {"why_recommended": "You must approve this today."}),
    ("diagnosis", {"summary": "Our diagnosis shows serious wear."}),
    ("invented engine", {"if_delayed": "Your engine could also be damaged."}),
    ("invented battery", {"summary": "The battery may also be affected."}),
]


@pytest.mark.parametrize("name,patch", ADVERSARIAL, ids=[a[0] for a in ADVERSARIAL])
def test_unsafe_or_invented_output_is_rejected(name, patch):
    code, title, cat, note, good = GOLDEN[0]  # brake pads: no engine/battery in the note
    bad = {**faithful(good), **patch}
    assert explain(note, title, cat, code, llm=lambda n, t, c: bad)["source"] == "fallback"
