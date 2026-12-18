import uuid
from typing import Literal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Memory


class MemoryNotFound(Exception):
    pass


def list_memories(db: Session) -> list[Memory]:
    return list(db.scalars(select(Memory).order_by(Memory.created_at.desc())))


def add_memory(
    db: Session,
    content: str,
    *,
    source: Literal["manual", "chat"] = "manual",
    commit: bool = True,
) -> Memory:
    memory = Memory(content=content.strip(), source=source)
    db.add(memory)
    _save(db, commit)
    return memory


def update_memory(db: Session, memory_id: uuid.UUID, content: str) -> Memory:
    memory = _get_memory(db, memory_id)
    memory.content = content.strip()
    _save(db, commit=True)
    return memory


def delete_memory(db: Session, memory_id: uuid.UUID) -> None:
    db.delete(_get_memory(db, memory_id))
    db.commit()


def find_duplicate(db: Session, content: str) -> Memory | None:
    key = normalize(content)
    return next((memory for memory in list_memories(db) if normalize(memory.content) == key), None)


def normalize(content: str) -> str:
    """Ignora caixa, espaços e pontuação final ao comparar memórias."""
    return " ".join(content.casefold().split()).rstrip(".!")


def _get_memory(db: Session, memory_id: uuid.UUID) -> Memory:
    memory = db.get(Memory, memory_id)
    if not memory:
        raise MemoryNotFound
    return memory


def _save(db: Session, commit: bool) -> None:
    db.commit() if commit else db.flush()
