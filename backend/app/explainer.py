"""AI repair explanation: LLM rewrites the TECHNICIAN'S note into plain language.
Guardrails: strict schema, forbidden-phrase check, no components the technician did not mention,
and a deterministic template fallback so the demo never depends on the API being up.

Day 2 (Person C): implement an `llm(note, title, category) -> dict` client and pass it to explain().
"""
import re
from typing import Callable, Optional

from pydantic import BaseModel

LIMITS_TEXT = "This explains the technician's note in plain language. It is not a diagnosis."

FORBIDDEN_PATTERNS = [r"safe to drive", r"guarantee", r"will (fail|break)", r"no risk",
                      r"definitely", r"you must", r"\bdiagnos"]
COMPONENT_WORDS = ["brake", "pad", "rotor", "disc", "tyre", "tire", "engine", "battery", "filter", "oil",
                   "clutch", "suspension", "coolant", "radiator", "wiper", "bulb", "belt", "spark",
                   "transmission", "exhaust", "steering", "axle"]


class Explanation(BaseModel):
    summary: str
    why_recommended: str
    if_delayed: str
    limits: str = LIMITS_TEXT


def validate_explanation(exp: Explanation, source_text: str) -> list[str]:
    """Returns a list of violations (empty = OK). source_text = technician note + title + component."""
    problems = []
    free_text = " ".join([exp.summary, exp.why_recommended, exp.if_delayed]).lower()
    for pat in FORBIDDEN_PATTERNS:
        if re.search(pat, free_text):
            problems.append(f"forbidden phrase: {pat}")
    src = source_text.lower()
    for w in COMPONENT_WORDS:
        pattern = r"\b" + w + r"s?\b"
        if re.search(pattern, free_text) and not re.search(pattern, src):
            problems.append(f"mentions component not in technician note: {w}")
    return problems


def fallback_explanation(title: str, note: str, category: str) -> dict:
    why = ("The technician marked this as safety-related, so your approval is required."
           if category == "safety" else "The technician marked this as routine maintenance.")
    return {
        "summary": f"The technician recommends: {title}.",
        "why_recommended": f"{why} Technician's note: {note}",
        "if_delayed": "Ask your service advisor what delaying this repair could mean.",
        "limits": LIMITS_TEXT,
        "source": "fallback",
    }


def explain(note: str, title: str, category: str, component_code: str = "",
            llm: Optional[Callable[[str, str, str], dict]] = None) -> dict:
    if llm is not None:
        try:
            exp = Explanation(**llm(note, title, category))
            if not validate_explanation(exp, f"{note} {title} {component_code}"):
                return {**exp.model_dump(), "source": "llm"}
        except Exception:  # any LLM/API/schema failure -> deterministic fallback
            pass
    return fallback_explanation(title, note, category)
