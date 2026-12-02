"""Try the REAL LLM with your key and see what the guardrails do.  Run from the repo root:
    cd backend && python ../scripts/try_llm.py
Needs LLM_PROVIDER (anthropic|gemini), LLM_API_KEY and LLM_MODEL in the environment or backend/.env.
Prints, for each sample note: where the explanation came from (llm or fallback) and why a rejection happened."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))

from app.explainer import Explanation, explain, validate_explanation  # noqa: E402
from app.llm import get_llm  # noqa: E402

SAMPLES = [
    ("BRAKE_PAD_FRONT", "Replace front brake pads", "safety", "Front brake pads worn below the service limit."),
    ("CABIN_AIR_FILTER", "Replace cabin air filter", "routine", "Cabin air filter is dirty."),
    ("TYRE_REAR", "Replace rear tyre", "safety", "Rear tyre tread depth is below the legal minimum."),
]

llm = get_llm()
if llm is None:
    print("LLM is NOT configured. Set LLM_PROVIDER, LLM_API_KEY and LLM_MODEL (see backend/.env.example).")
    sys.exit(1)
print(f"Provider: {llm.provider}   Model: {llm.model}\n")

ok = 0
for code, title, cat, note in SAMPLES:
    print(f"NOTE: {note}")
    try:
        raw = llm(note, title, cat)
        problems = validate_explanation(Explanation(**raw), f"{note} {title} {code}")
        print("  raw model output:", raw)
        print("  guardrail check :", "PASS" if not problems else f"REJECTED -> {problems}")
    except Exception as e:  # network, auth, bad JSON...
        print("  provider call failed:", type(e).__name__, str(e)[:200])
    result = explain(note, title, cat, code, llm=llm)
    print("  final source    :", result["source"])
    print("  summary         :", result["summary"], "\n")
    ok += result["source"] == "llm"

print(f"{ok}/{len(SAMPLES)} explanations came from the live model (the rest used the safe template).")
sys.exit(0 if ok else 1)
