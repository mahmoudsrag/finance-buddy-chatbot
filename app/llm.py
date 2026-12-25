"""Thin wrapper around the OpenAI-compatible Gemini endpoint.

Google exposes an OpenAI-compatible surface at
https://generativelanguage.googleapis.com/v1beta/openai/ , so the standard
`openai` client works unchanged; only the base URL and the API key differ.
"""
from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from .config import settings

_client: OpenAI | None = None


def client() -> OpenAI:
    """Lazily build the client so the app can start without a key (for tests)."""
    global _client
    if _client is None:
        if not settings.api_key:
            raise RuntimeError(
                "GEMINI_API_KEY is not set. Copy .env.example to .env and fill it in."
            )
        _client = OpenAI(api_key=settings.api_key, base_url=settings.base_url)
    return _client


SYSTEM_PROMPT = (
    "You are Finance Buddy, a concise personal-finance assistant. "
    "You answer in the same language the user writes in (Arabic or English). "
    "You help the user track spending, stay inside a budget and notice patterns. "
    "Never invent numbers: if you need data, ask for it or use the context provided. "
    "Keep answers under 120 words."
)

EXTRACTION_PROMPT = (
    "Extract one expense from the user's message. "
    "Return ONLY compact JSON with keys: amount (number or null), "
    "category (one of: food, transport, bills, shopping, health, education, other), "
    "note (short string or null). "
    "If the message contains no expense, return {\"amount\": null, \"category\": null, \"note\": null}."
)


def chat(messages: list[dict[str, str]]) -> str:
    """Send a conversation to the model and return the reply text."""
    response = client().chat.completions.create(
        model=settings.model,
        messages=[{"role": "system", "content": SYSTEM_PROMPT}, *messages],
        temperature=0.4,
    )
    return (response.choices[0].message.content or "").strip()


def extract_expense(message: str) -> dict[str, Any]:
    """Ask the model to turn free text into a structured expense."""
    response = client().chat.completions.create(
        model=settings.model,
        messages=[
            {"role": "system", "content": EXTRACTION_PROMPT},
            {"role": "user", "content": message},
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )
    raw = response.choices[0].message.content or "{}"
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        return {"amount": None, "category": None, "note": None}
