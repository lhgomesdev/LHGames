from datetime import timedelta
from time import perf_counter
from typing import Any, Literal

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.agent import llm, prompts
from app.agent.claims import promises_cards
from app.agent.schemas import ChatMessageOut, ChatTrace, ProposalOut, StepTrace, ToolTrace
from app.agent.tools import SPECS, Toolbox
from app.agent.tracing import TEXT_LIMIT, elapsed_ms
from app.config import get_settings
from app.library import service as library
from app.memory import service as memory
from app.models import ChatMessage, Proposal, ProposalKind, ProposalStatus, now
from app.spending import service as spending

MAX_TOOL_STEPS = 6
HISTORY_LIMIT = 20
CARD_FALLBACK = "Deixei a sugestão no cartão abaixo. Confere e confirma se estiver certo."
NO_CARDS_FALLBACK = (
    "Não criei nenhum cartão nesta resposta, então nada mudou. Pode pedir de novo? "
    "Com muitos jogos, ajuda mandar em partes."
)


def list_messages(db: Session) -> list[ChatMessageOut]:
    messages = list(db.scalars(select(ChatMessage).order_by(ChatMessage.created_at)))
    return _with_proposals(db, messages)


def clear(db: Session) -> None:
    db.execute(delete(ChatMessage))
    db.commit()


def send(db: Session, content: str) -> ChatMessageOut:
    """Responde ao usuário. Só grava a conversa depois que a IA responde por completo."""
    llm.ensure_configured()
    question = ChatMessage(role="user", content=content, created_at=now())
    history = _recent_messages(db)
    toolbox = Toolbox(db)
    has_pending = any(
        proposal.status == ProposalStatus.PENDING for proposal in _proposals_of(db, history)
    )
    started = perf_counter()
    text, steps = _run_agent(
        [
            {"role": "system", "content": prompts.chat_system(_context(db, history))},
            *({"role": message.role, "content": message.content} for message in history),
            {"role": "user", "content": content},
        ],
        toolbox,
        has_pending,
    )
    trace = ChatTrace(model=get_settings().ai_model, duration_ms=elapsed_ms(started), steps=steps)
    return _save_exchange(db, question, text, toolbox.proposals, trace)


def _run_agent(
    messages: list[llm.Message], toolbox: Toolbox, has_pending: bool
) -> tuple[str, list[StepTrace]]:
    steps: list[StepTrace] = []
    for _ in range(MAX_TOOL_STEPS):
        completion, step = _ask(messages)
        steps.append(step)
        if completion.tool_calls:
            messages.append(completion.message)
            for call in completion.tool_calls:
                messages.append(_run_tool(call, toolbox, step))
            continue

        text = _final_text(completion, toolbox)
        if toolbox.proposals or not promises_cards(text, has_pending=has_pending):
            return text, steps
        if any(step.corrected for step in steps):
            break
        step.corrected = True
        messages.append(completion.message)
        messages.append({"role": "user", "content": prompts.MISSING_CARDS})

    # Limite atingido ou promessa repetida: pede a resposta com o que já foi levantado.
    completion, step = _ask(messages, tool_choice="none")
    steps.append(step)
    text = _final_text(completion, toolbox)
    if not toolbox.proposals and promises_cards(text, has_pending=has_pending):
        text = NO_CARDS_FALLBACK
    return text, steps


def _ask(
    messages: list[llm.Message], tool_choice: Literal["auto", "none"] = "auto"
) -> tuple[llm.Completion, StepTrace]:
    started = perf_counter()
    completion = llm.complete(messages, tools=SPECS, tool_choice=tool_choice)
    return completion, StepTrace(
        duration_ms=elapsed_ms(started),
        input_tokens=completion.input_tokens,
        output_tokens=completion.output_tokens,
    )


def _run_tool(call: llm.ToolCall, toolbox: Toolbox, step: StepTrace) -> llm.Message:
    started = perf_counter()
    result = toolbox.run(call.name, call.arguments)
    content = prompts.to_json(result)
    step.tools.append(
        ToolTrace(
            name=call.name,
            arguments=call.arguments[:TEXT_LIMIT],
            result=content[:TEXT_LIMIT],
            ok="error" not in result,
            duration_ms=elapsed_ms(started),
        )
    )
    return {"role": "tool", "tool_call_id": call.id, "content": content}


def _final_text(completion: llm.Completion, toolbox: Toolbox) -> str:
    if completion.content:
        return completion.content
    if toolbox.proposals:
        return CARD_FALLBACK
    raise llm.AiUnavailable


def _save_exchange(
    db: Session,
    question: ChatMessage,
    text: str,
    proposals: list[Proposal],
    trace: ChatTrace,
) -> ChatMessageOut:
    # A ordem da conversa depende de created_at, então a resposta nunca pode empatar com a pergunta.
    tick = timedelta(microseconds=1)
    answer = ChatMessage(
        role="assistant",
        content=text,
        trace=trace.model_dump(),
        created_at=max(now(), question.created_at + tick),
    )
    db.add_all([question, answer])
    db.flush()
    for position, proposal in enumerate(proposals):
        proposal.message_id = answer.id
        proposal.created_at = answer.created_at + position * tick
    db.add_all(proposals)
    db.commit()
    return _to_out(answer, proposals)


def _recent_messages(db: Session) -> list[ChatMessage]:
    query = select(ChatMessage).order_by(ChatMessage.created_at.desc()).limit(HISTORY_LIMIT)
    return list(db.scalars(query))[::-1]


def _context(db: Session, history: list[ChatMessage]) -> dict[str, Any]:
    stats = library.get_stats(db)
    return {
        "hoje": spending.today().isoformat(),
        "biblioteca": {"total": stats.total, **stats.by_status},
        "memorias": [
            {"id": item.id, "conteudo": item.content} for item in memory.list_memories(db)
        ],
        # Fora das mensagens para o modelo não imitar o formato nas respostas.
        "propostas": [_describe_proposal(proposal) for proposal in _proposals_of(db, history)],
    }


def _describe_proposal(proposal: Proposal) -> dict[str, Any]:
    payload = proposal.payload
    match proposal.kind:
        case ProposalKind.ADD_GAME:
            fields = ("title", "platform", "status", "hours_played", "rating")
            details = {field: payload[field] for field in fields}
            details["purchases"] = payload.get("purchases", [])
        case ProposalKind.UPDATE_GAME:
            details = {"title": payload["title"], "changes": payload["changes"]}
        case _:
            details = payload
    return {"tipo": proposal.kind, "situacao": proposal.status, "dados": details}


def _proposals_of(db: Session, messages: list[ChatMessage]) -> list[Proposal]:
    ids = [message.id for message in messages]
    query = select(Proposal).where(Proposal.message_id.in_(ids)).order_by(Proposal.created_at)
    return list(db.scalars(query))


def _with_proposals(db: Session, messages: list[ChatMessage]) -> list[ChatMessageOut]:
    proposals = _proposals_of(db, messages)
    return [
        _to_out(message, [item for item in proposals if item.message_id == message.id])
        for message in messages
    ]


def _to_out(message: ChatMessage, proposals: list[Proposal]) -> ChatMessageOut:
    return ChatMessageOut(
        id=message.id,
        role=message.role,
        content=message.content,
        proposals=[ProposalOut.model_validate(proposal) for proposal in proposals],
        trace=ChatTrace.model_validate(message.trace) if message.trace else None,
        created_at=message.created_at,
    )
