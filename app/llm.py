"""
LLM client – OpenAI-compatible chat completions with function calling.

If no API key is configured (or the request fails) the client reports
that it is unavailable and the agent falls back to its offline planner,
so the system always works during the lab demonstration.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any

from config import Config


class LLMUnavailable(Exception):
    """Raised when no usable LLM endpoint is configured or reachable."""


class LLMClient:
    def __init__(self) -> None:
        self.base_url = Config.LLM_BASE_URL.rstrip("/")
        self.api_key = Config.LLM_API_KEY
        self.model = Config.LLM_MODEL

    @property
    def available(self) -> bool:
        return bool(self.api_key)

    def chat(self, messages: list[dict[str, Any]], tools: list[dict] | None = None) -> dict[str, Any]:
        """Call the chat-completions endpoint.

        Returns the assistant message dict: {"content": ..., "tool_calls": [...]}
        """
        if not self.available:
            raise LLMUnavailable("LLM_API_KEY not configured")

        payload: dict[str, Any] = {"model": self.model, "messages": messages, "temperature": 0}
        if tools:
            payload["tools"] = tools

        req = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=Config.LLM_TIMEOUT) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            raise LLMUnavailable(f"LLM request failed: {exc}") from exc

        try:
            return data["choices"][0]["message"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMUnavailable(f"Unexpected LLM response: {data}") from exc
