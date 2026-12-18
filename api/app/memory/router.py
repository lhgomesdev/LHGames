import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.memory import service
from app.memory.schemas import MemoryIn, MemoryOut
from app.models import Memory

router = APIRouter(prefix="/memories", tags=["memory"])
Db = Annotated[Session, Depends(get_db)]

NOT_FOUND = "Essa memória não existe mais."


@router.get("", response_model=list[MemoryOut])
def list_memories(db: Db) -> list[Memory]:
    return service.list_memories(db)


@router.post("", response_model=MemoryOut, status_code=status.HTTP_201_CREATED)
def add_memory(data: MemoryIn, db: Db) -> Memory:
    return service.add_memory(db, data.content)


@router.patch("/{memory_id}", response_model=MemoryOut)
def update_memory(memory_id: uuid.UUID, data: MemoryIn, db: Db) -> Memory:
    try:
        return service.update_memory(db, memory_id, data.content)
    except service.MemoryNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from error


@router.delete("/{memory_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_memory(memory_id: uuid.UUID, db: Db) -> None:
    try:
        service.delete_memory(db, memory_id)
    except service.MemoryNotFound as error:
        raise HTTPException(status.HTTP_404_NOT_FOUND, NOT_FOUND) from error
