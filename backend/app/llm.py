"""LLM client for the repair explanation. Provider-agnostic, uses plain HTTP (httpx).

Configure with environment variables (or backend/.env):
  LLM_PROVIDER = anthropic | gemini
  LLM_API_KEY  = your key (never commit it)
  LLM_MODEL    = a model name from your provider's current docs
If any of these is missing, get_llm() returns None and the app uses the template fallback.

The model's output is NEVER trusted: explainer.explain() validates it and falls back on any problem.
"""
import json
import os
import re

import httpx

SYSTEM_PROMPT = """You rewrite a vehicle technician's note into plain language for the car owner.
Rules:
- Use ONLY facts in the technician's note and the repair title. Do not add components, causes or symptoms.
- Do NOT diagnose. Do NOT say whether the vehicle is safe or unsafe to drive.
- Do NOT guarantee outcomes, and do not pressure the customer.
- Be calm and factual. One or two short sentences per field.
Return ONLY a JSON object with exactly these keys:
{"summary": "...", "why_recommended": "...", "if_delayed": "..."}
For "if_delayed", say only that the customer can ask the service advisor what delaying could mean."""

TIMEOUT_SECONDS = 8.0


def build_user_prompt(note: str, title: str, category: str) -> str:
    return (f"Repair title: {title}\nCategory marked by technician: {category}\n"
            f"Technician's note: {note}")


def extract_json(text: str) -> dict:
    """Parses a JSON object from model text, tolerating ```json fences and surrounding words."""
    text = text.strip()
    fenced = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.S)
    if fenced:
        text = fenced.group(1)
    else:
        start, end = text.find("{"), text.rfind("}")
        if start == -1 or end == -1:
            raise ValueError("no JSON object in model output")
        text = text[start:end + 1]
    data = json.loads(text)
    if not isinstance(data, dict):
        raise ValueError("model output is not a JSON object")
    return data


class HttpLLM:
    def __init__(self, provider: str, api_key: str, model: str, client: httpx.Client | None = None):
        if provider not in ("anthropic", "gemini"):
            raise ValueError("provider must be 'anthropic' or 'gemini'")
        self.provider, self.api_key, self.model = provider, api_key, model
        self.client = client or httpx.Client(timeout=TIMEOUT_SECONDS)
        self._cache: dict = {}

    def __call__(self, note: str, title: str, category: str) -> dict:
        key = (note, title, category)
        if key in self._cache:
            return self._cache[key]
        user = build_user_prompt(note, title, category)
        text = self._anthropic(user) if self.provider == "anthropic" else self._gemini(user)
        data = extract_json(text)
        self._cache[key] = data
        return data

    def _anthropic(self, user: str) -> str:
        r = self.client.post(
            "https://api.anthropic.com/v1/messages",
            headers={"x-api-key": self.api_key, "anthropic-version": "2023-06-01",
                     "content-type": "application/json"},
            json={"model": self.model, "max_tokens": 400, "temperature": 0,
                  "system": SYSTEM_PROMPT, "messages": [{"role": "user", "content": user}]})
        r.raise_for_status()
        return r.json()["content"][0]["text"]

    def _gemini(self, user: str) -> str:
        r = self.client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{self.model}:generateContent",
            headers={"x-goog-api-key": self.api_key, "content-type": "application/json"},
            json={"systemInstruction": {"parts": [{"text": SYSTEM_PROMPT}]},
                  "contents": [{"role": "user", "parts": [{"text": user}]}],
                  "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}})
        r.raise_for_status()
        return r.json()["candidates"][0]["content"]["parts"][0]["text"]


_llm = None
_llm_checked = False


def get_llm():
    """Returns the configured LLM callable, or None (template fallback only)."""
    global _llm, _llm_checked
    if not _llm_checked:
        provider = (os.getenv("LLM_PROVIDER") or "").strip().lower()
        key = (os.getenv("LLM_API_KEY") or "").strip()
        model = (os.getenv("LLM_MODEL") or "").strip()
        _llm = HttpLLM(provider, key, model) if provider in ("anthropic", "gemini") and key and model else None
        _llm_checked = True
    return _llm


def reset_llm_cache():
    global _llm, _llm_checked
    _llm, _llm_checked = None, False
