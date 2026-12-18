"""Único ponto de contato com o LiteLLM."""

import logging
import os
from dataclasses import dataclass, field
from functools import cache
from threading import Thread
from types import ModuleType
from typing import Any, Literal

from app.config import get_settings

logger = logging.getLogger(__name__)

ATTEMPTS = 2

Message = dict[str, Any]


class AiUnavailable(Exception):
    pass


class AiNotConfigured(AiUnavailable):
    pass


@dataclass(frozen=True)
class ToolCall:
    id: str
    name: str
    arguments: str


@dataclass(frozen=True)
class Completion:
    content: str
    tool_calls: list[ToolCall]
    # Volta intacta ao histórico: alguns provedores exigem campos próprios (ex.: raciocínio).
    message: Message = field(default_factory=dict)
    input_tokens: int = 0
    output_tokens: int = 0


def warm_up() -> None:
    """Carrega o LiteLLM em segundo plano, para a primeira mensagem não pagar por isso."""
    if get_settings().ai_enabled:
        Thread(target=_litellm, daemon=True).start()


def ensure_configured() -> None:
    if not get_settings().ai_enabled:
        raise AiNotConfigured


def complete(
    messages: list[Message],
    *,
    tools: list[dict[str, Any]] | None = None,
    tool_choice: Literal["auto", "none"] = "auto",
    json_mode: bool = False,
    timeout: float = 30,
) -> Completion:
    ensure_configured()
    options: dict[str, Any] = {}
    if tools:
        options |= {"tools": tools, "tool_choice": tool_choice}
    if json_mode:
        options["response_format"] = {"type": "json_object"}
    return _parse(_request(messages, timeout, options))


def _request(messages: list[Message], timeout: float, options: dict[str, Any]) -> Any:
    litellm = _litellm()
    settings = get_settings()
    # Timeout fica fora: repetir dobraria uma espera que já foi longa.
    transient = (
        litellm.RateLimitError,
        litellm.InternalServerError,
        litellm.ServiceUnavailableError,
        litellm.APIConnectionError,
    )
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return litellm.completion(
                model=settings.ai_model,
                api_key=settings.ai_api_key,
                messages=messages,
                timeout=timeout,
                max_retries=0,
                drop_params=True,
                **options,
            )
        except Exception as error:
            # Só o tipo: a mensagem do provedor pode conter trechos da conversa ou da chave.
            logger.warning("Falha na IA (tentativa %d): %s", attempt, type(error).__name__)
            if attempt == ATTEMPTS or not isinstance(error, transient):
                raise AiUnavailable from error
    raise AiUnavailable


def _parse(response: Any) -> Completion:
    try:
        message = response.choices[0].message
        usage = getattr(response, "usage", None)
        return Completion(
            content=(message.content or "").strip(),
            tool_calls=[
                ToolCall(call.id, call.function.name or "", call.function.arguments or "")
                for call in message.tool_calls or []
            ],
            message=message.model_dump(exclude_none=True),
            input_tokens=getattr(usage, "prompt_tokens", 0) or 0,
            output_tokens=getattr(usage, "completion_tokens", 0) or 0,
        )
    except (AttributeError, IndexError, TypeError) as error:
        raise AiUnavailable from error


@cache
def _litellm() -> ModuleType:
    """Importa sob demanda: o LiteLLM leva segundos para carregar e pesaria no cold start."""
    # Sem isto, o import baixa a tabela de preços da internet.
    os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")
    import litellm

    litellm.suppress_debug_info = True
    logging.getLogger("LiteLLM").setLevel(logging.ERROR)
    return litellm
