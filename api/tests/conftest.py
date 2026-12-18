import os

# Antes de importar o app: os testes nunca usam o .env nem serviços reais.
os.environ.update(
    ENV="local",
    DATABASE_URL="sqlite://",
    SUPABASE_URL="",
    OWNER_EMAIL="",
    IGDB_CLIENT_ID="",
    IGDB_CLIENT_SECRET="",
    STEAM_API_KEY="",
    STEAM_ID="",
    AI_MODEL="",
    AI_API_KEY="",
)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
    import app.models  # noqa: F401

    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as session:
        yield session


@pytest.fixture
def client(db):
    from app.main import app

    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()
