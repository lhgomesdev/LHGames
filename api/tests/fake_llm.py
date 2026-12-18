import json
from collections.abc import Callable
from typing import Any

import pytest

from app.agent import llm
from app.agent.llm import Completion, ToolCall

Reply = Completion | Exception | Callable[[list[llm.Message]], Completion]


class FakeLlm:
    """Substitui `llm.complete` por respostas na ordem combinada e guarda o que foi enviado."""

    def __init__(self) -> None:
        self.replies: list[Reply] = []
        self.calls: list[dict[str, Any]] = []

    def complete(self, messages: list[llm.Message], **options: Any) -> Completion:
        self.calls.append({"messages": list(messages), **options})
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply if isinstance(reply, Completion) else reply(messages)

    def tool_results(self) -> list[dict[str, Any]]:
        """Resultados de ferramentas vistos pelo modelo na última chamada."""
        messages = self.calls[-1]["messages"]
        return [json.loads(item["content"]) for item in messages if item["role"] == "tool"]


def install(monkeypatch: pytest.MonkeyPatch) -> FakeLlm:
    fake = FakeLlm()
    monkeypatch.setattr(llm, "ensure_configured", lambda: None)
    monkeypatch.setattr(llm, "complete", fake.complete)
    return fake


def says(text: str) -> Completion:
    return Completion(text, [], {"role": "assistant", "content": text})


def calls(name: str, arguments: dict[str, Any] | str) -> Completion:
    raw = arguments if isinstance(arguments, str) else json.dumps(arguments)
    return Completion("", [ToolCall("call-1", name, raw)], {"role": "assistant", "tool_calls": []})
