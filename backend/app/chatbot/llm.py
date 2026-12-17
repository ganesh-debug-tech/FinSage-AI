"""Optional OpenAI-compatible LLM client.

The LLM is used only to rephrase an already verified answer; it never computes
or fetches financial figures. When no API key is configured, or the provider
fails, the deterministic answer is returned unchanged.
"""

import json
import urllib.error
import urllib.request
from typing import Any

from app.core.config import settings

_SYSTEM_PROMPT = (
    "You are FinSage AI, a personal-finance assistant. You receive a verified "
    "answer computed deterministically from the user's own FinSage records and a "
    "JSON facts object. Rewrite the verified answer into 1-3 clear, friendly "
    "sentences.\n\n"
    "Rules:\n"
    "- Every number, currency amount, category, date and status must come from the "
    "verified answer or facts. Never add, remove or change figures.\n"
    "- Never invent transactions or records.\n"
    "- Stay strictly on personal finance and the user's FinSage data.\n"
    "- Do not give investment, tax, legal or medical advice.\n"
    "- If the verified answer declines an off-topic request, keep the decline.\n"
    "- Reply in plain text (no markdown)."
)


def is_enabled() -> bool:
    """True when an API key, model and base URL are all configured."""
    return bool(
        settings.LLM_API_KEY.strip()
        and settings.LLM_MODEL.strip()
        and settings.LLM_BASE_URL.strip()
    )


def rephrase(
    *,
    question: str,
    answer: str,
    facts: dict[str, Any],
    intent: str,
) -> str | None:
    """Return an LLM rephrasing, or None to keep the deterministic answer."""
    if not is_enabled():
        return None

    payload = {
        "model": settings.LLM_MODEL,
        "temperature": 0.2,
        "max_tokens": settings.LLM_MAX_TOKENS,
        "messages": [
            {"role": "system", "content": _SYSTEM_PROMPT},
            {
                "role": "user",
                "content": (
                    f"Question: {question}\n"
                    f"Intent: {intent}\n"
                    f"Verified answer: {answer}\n"
                    f"Facts JSON: {json.dumps(facts, ensure_ascii=False)}"
                ),
            },
        ],
    }

    request = urllib.request.Request(
        settings.LLM_BASE_URL.rstrip("/") + "/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {settings.LLM_API_KEY}",
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(
            request, timeout=settings.LLM_TIMEOUT_SECONDS
        ) as response:
            data = json.loads(response.read().decode("utf-8"))
        content = data["choices"][0]["message"]["content"]
    except (urllib.error.URLError, OSError, KeyError, IndexError, TypeError, ValueError):
        return None

    if not isinstance(content, str):
        return None
    content = content.strip()
    return content or None
