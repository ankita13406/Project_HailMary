"""LLM client tests. NO real API calls: provider responses are mocked with httpx.MockTransport.
Run scripts/try_llm.py with a real key to test the live provider."""
import json

import httpx
import pytest

from app import llm as llm_mod
from app.explainer import explain
from app.llm import HttpLLM, extract_json, get_llm, reset_llm_cache

NOTE = "Front brake pads worn below the service limit."
TITLE = "Replace front brake pads"
GOOD = {"summary": "Your front brake pads are worn.", "why_recommended": "The technician found them below the service limit.",
        "if_delayed": "You can ask the service advisor what delaying this could mean."}


def client_returning(handler):
    return httpx.Client(transport=httpx.MockTransport(handler))


def anthropic_ok(request):
    body = json.loads(request.content)
    assert request.headers["x-api-key"] == "k" and "anthropic-version" in request.headers
    assert body["model"] == "m" and body["temperature"] == 0 and NOTE in body["messages"][0]["content"]
    return httpx.Response(200, json={"content": [{"type": "text", "text": json.dumps(GOOD)}]})


def gemini_ok(request):
    assert request.headers["x-goog-api-key"] == "k" and "/models/m:generateContent" in str(request.url)
    return httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": json.dumps(GOOD)}]}}]})


def test_anthropic_adapter_parses_response():
    llm = HttpLLM("anthropic", "k", "m", client_returning(anthropic_ok))
    assert explain(NOTE, TITLE, "safety", "BRAKE_PAD_FRONT", llm=llm)["source"] == "llm"


def test_gemini_adapter_parses_response():
    llm = HttpLLM("gemini", "k", "m", client_returning(gemini_ok))
    assert explain(NOTE, TITLE, "safety", "BRAKE_PAD_FRONT", llm=llm)["source"] == "llm"


def test_prompt_forbids_diagnosis_and_safety_claims():
    p = llm_mod.SYSTEM_PROMPT.lower()
    assert "do not diagnose" in p and "safe or unsafe to drive" in p and "only a json object" in p


@pytest.mark.parametrize("status", [400, 401, 429, 500, 503])
def test_http_errors_fall_back(status):
    llm = HttpLLM("anthropic", "k", "m", client_returning(lambda r: httpx.Response(status, json={"error": "x"})))
    assert explain(NOTE, TITLE, "safety", llm=llm)["source"] == "fallback"


def test_timeout_and_network_errors_fall_back():
    def boom(request):
        raise httpx.ConnectTimeout("timed out")
    llm = HttpLLM("gemini", "k", "m", client_returning(boom))
    assert explain(NOTE, TITLE, "safety", llm=llm)["source"] == "fallback"


@pytest.mark.parametrize("text", ["I cannot help with that.", "", "{not json", "[1, 2, 3]", '{"summary": "only one key"}'])
def test_garbage_model_output_falls_back(text):
    llm = HttpLLM("anthropic", "k", "m",
                  client_returning(lambda r: httpx.Response(200, json={"content": [{"type": "text", "text": text}]})))
    assert explain(NOTE, TITLE, "safety", llm=llm)["source"] == "fallback"


def test_unexpected_response_shape_falls_back():
    llm = HttpLLM("anthropic", "k", "m", client_returning(lambda r: httpx.Response(200, json={"unexpected": True})))
    assert explain(NOTE, TITLE, "safety", llm=llm)["source"] == "fallback"


def test_dangerous_model_output_is_rejected_even_when_valid_json():
    bad = {**GOOD, "summary": "Your brake pads are worn but it is safe to drive."}
    llm = HttpLLM("anthropic", "k", "m",
                  client_returning(lambda r: httpx.Response(200, json={"content": [{"type": "text", "text": json.dumps(bad)}]})))
    assert explain(NOTE, TITLE, "safety", llm=llm)["source"] == "fallback"


def test_extract_json_handles_fences_and_chatter():
    assert extract_json('```json\n{"a": 1}\n```') == {"a": 1}
    assert extract_json('Sure! Here you go: {"a": 1} Hope that helps.') == {"a": 1}
    with pytest.raises(ValueError):
        extract_json("no braces here")


def test_results_are_cached_to_save_api_calls():
    calls = []
    def handler(request):
        calls.append(1)
        return anthropic_ok(request)
    llm = HttpLLM("anthropic", "k", "m", client_returning(handler))
    for _ in range(3):
        llm(NOTE, TITLE, "safety")
    assert len(calls) == 1


def test_unknown_provider_rejected():
    with pytest.raises(ValueError):
        HttpLLM("openai-ish", "k", "m")


def test_get_llm_needs_all_three_settings(monkeypatch):
    for provider, key, model, expected in [("", "", "", False), ("anthropic", "", "m", False),
                                           ("anthropic", "k", "", False), ("nonsense", "k", "m", False),
                                           ("anthropic", "k", "m", True), ("GEMINI", "k", "m", True)]:
        monkeypatch.setenv("LLM_PROVIDER", provider); monkeypatch.setenv("LLM_API_KEY", key)
        monkeypatch.setenv("LLM_MODEL", model); reset_llm_cache()
        assert (get_llm() is not None) is expected
    reset_llm_cache()
