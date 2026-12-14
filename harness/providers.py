"""Model providers.

The core ships a deterministic scripted mock (:class:`MockModel`) so every
example runs offline and reproducibly (ADR-002). Hosted adapters exist but
are opt-in behind an explicit network gate and are never used by tests.
"""

from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass, field


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class TokenUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0

    @property
    def total(self) -> int:
        return self.prompt_tokens + self.completion_tokens


@dataclass
class ModelResponse:
    text: str = ""
    tool_calls: list[ToolCall] = field(default_factory=list)
    finish_reason: str = "stop"  # stop | tool_calls | length | error
    usage: TokenUsage = field(default_factory=TokenUsage)


class ScriptExhausted(RuntimeError):
    """The agent loop requested more model calls than the script contains."""


def _coerce(response) -> ModelResponse:
    if isinstance(response, ModelResponse):
        return response
    if isinstance(response, str):
        return ModelResponse(text=response)
    if isinstance(response, dict):
        calls = [
            ToolCall(id=call.get("id", f"call-{index}"), name=call["name"], arguments=call.get("arguments", {}))
            for index, call in enumerate(response.get("tool_calls", []), start=1)
        ]
        return ModelResponse(
            text=response.get("text", ""),
            tool_calls=calls,
            finish_reason=response.get("finish_reason", "tool_calls" if calls else "stop"),
        )
    raise TypeError(f"cannot coerce {type(response).__name__} to ModelResponse")


class ModelProvider:
    """Interface every provider implements. Pure function of messages."""

    name = "provider"

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> ModelResponse:
        raise NotImplementedError


class MockModel(ModelProvider):
    """Deterministic scripted provider.

    Pass a list of responses (strings, dicts or ModelResponse). Each
    :meth:`complete` returns the next one; running out raises
    :class:`ScriptExhausted` — a budget failure a harness must handle.
    Token usage is derived deterministically from message lengths.
    """

    name = "mock-model-v1"

    def __init__(self, script: list) -> None:
        self.script = [_coerce(response) for response in script]
        self.cursor = 0
        self.calls: list[list[dict]] = []  # record of what was sent, for tests

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> ModelResponse:
        self.calls.append([dict(message) for message in messages])
        if self.cursor >= len(self.script):
            raise ScriptExhausted(f"script has {len(self.script)} responses; call {self.cursor + 1} requested")
        response = self.script[self.cursor]
        self.cursor += 1
        prompt_chars = sum(len(str(message.get("content", ""))) for message in messages)
        completion_chars = len(response.text) + 24 * len(response.tool_calls)
        response.usage = TokenUsage(prompt_tokens=prompt_chars // 4 + 1, completion_tokens=completion_chars // 4 + 1)
        return response


class HostedProvider(ModelProvider):
    """Optional adapter for an OpenAI-compatible chat completions API.

    Deliberately gated: instantiation requires ``HARNESS_ALLOW_NETWORK=1``
    plus ``HARNESS_MODEL_BASE_URL``/``HARNESS_MODEL_NAME``. The offline
    core never instantiates this class — the gate itself demonstrates the
    harness principle that network access is a policy decision, not a
    default. No credentials are ever read from files or committed.

    When ``HARNESS_API_KEY`` is set it is sent as a bearer token (a local
    server may not need one). The key is read from the environment when a
    request is made and is never stored on the object, logged or written to
    an event. ``timeout`` bounds how long each request waits for a
    response; like any network timeout it says nothing about whether the
    server finished the request (Module 07).
    """

    def __init__(self, base_url: str | None = None, model_name: str | None = None,
                 timeout: float = 60.0) -> None:
        if os.environ.get("HARNESS_ALLOW_NETWORK") != "1":
            raise PermissionError(
                "HostedProvider requires HARNESS_ALLOW_NETWORK=1 — "
                "offline mode must stay offline; see docs/DECISIONS.md ADR-002"
            )
        self.base_url = base_url or os.environ.get("HARNESS_MODEL_BASE_URL")
        self.model_name = model_name or os.environ.get("HARNESS_MODEL_NAME")
        self.timeout = timeout
        if not self.base_url or not self.model_name:
            raise ValueError("HARNESS_MODEL_BASE_URL and HARNESS_MODEL_NAME must be set")

    def complete(self, messages: list[dict], tools: list[dict] | None = None) -> ModelResponse:
        payload = {"model": self.model_name, "messages": messages}
        if tools:
            payload["tools"] = tools
        headers = {"Content-Type": "application/json"}
        api_key = os.environ.get("HARNESS_API_KEY")
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        request = urllib.request.Request(
            f"{self.base_url.rstrip('/')}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers=headers,
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:  # noqa: S310
            body = json.loads(response.read().decode("utf-8"))
        choice = body["choices"][0]["message"]
        calls = [
            ToolCall(id=call.get("id", f"call-{index}"), name=call["function"]["name"],
                     arguments=json.loads(call["function"].get("arguments") or "{}"))
            for index, call in enumerate(choice.get("tool_calls", []), start=1)
        ]
        usage = body.get("usage", {})
        return ModelResponse(
            text=choice.get("content") or "",
            tool_calls=calls,
            finish_reason=body["choices"][0].get("finish_reason", "stop"),
            usage=TokenUsage(
                prompt_tokens=usage.get("prompt_tokens", 0),
                completion_tokens=usage.get("completion_tokens", 0),
            ),
        )
