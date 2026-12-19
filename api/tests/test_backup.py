import gzip
import json
import os
import subprocess
import sys
import uuid
from datetime import UTC, date, datetime, timedelta
from pathlib import Path

import psycopg
import pytest
from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    Float,
    Integer,
    String,
    Uuid,
    create_engine,
    func,
    select,
    text,
)
from sqlalchemy.orm import Session

import backup
import restore
from app.db import UtcDateTime, build_engine
from app.models import Base, ChatMessage, Game, Memory
from seed import seed

NOW = datetime(2026, 12, 18, 19, 30)
SECRET = "senha-secreta"
BACKED_UP = [t for t in Base.metadata.sorted_tables if t.name not in backup.SKIPPED_TABLES]


def make_engine(path: Path, revision: str = "0003"):
    engine = build_engine(f"sqlite:///{path}")
    Base.metadata.create_all(engine)
    with engine.begin() as connection:
        connection.execute(text("CREATE TABLE alembic_version (version_num VARCHAR(32))"))
        connection.execute(text("INSERT INTO alembic_version VALUES (:r)"), {"r": revision})
    return engine


@pytest.fixture
def source(tmp_path):
    engine = make_engine(tmp_path / "origem.db")
    yield engine
    engine.dispose()


@pytest.fixture
def target(tmp_path):
    engine = make_engine(tmp_path / "destino.db")
    yield engine
    engine.dispose()


@pytest.fixture
def folder(tmp_path):
    return tmp_path / "backups"


def save(engine, folder, now=NOW):
    return backup.create_backup(engine, Base.metadata, folder, now)


def snapshot(engine):
    with engine.connect() as connection:
        return {
            table.name: connection.execute(select(table).order_by(*table.primary_key)).all()
            for table in BACKED_UP
        }


def sample_value(column, index):
    """Um valor difícil para cada tipo; o mesmo índice gera ids iguais e satisfaz as FKs."""
    kind = column.type
    if isinstance(kind, Uuid):
        return uuid.UUID(int=index)
    if isinstance(kind, UtcDateTime):
        return datetime(2026, 2, 28, 23, 59, 59, 123456, tzinfo=UTC) + timedelta(days=index)
    if isinstance(kind, Date):
        return date(2026, 12, 31) + timedelta(days=index)
    if isinstance(kind, JSON):
        return {"ação": [1, 0.1, None, True, "日本"], "vazio": {}}
    if isinstance(kind, Boolean):
        return index % 2 == 0
    if isinstance(kind, Float):
        return 0.1 + 0.2 + index
    if isinstance(kind, Integer):
        return index
    if isinstance(kind, String):
        return f"é\n'ç\" {index}"
    raise AssertionError(f"Inclua o tipo {kind!r} neste teste e em restore.decode")


def fill_every_column(engine):
    with engine.begin() as connection:
        for table in BACKED_UP:
            for index in (1, 2):
                values = {c.name: sample_value(c, index) for c in table.columns}
                connection.execute(table.insert().values(values))
            nulls = {c.name: None if c.nullable else sample_value(c, 3) for c in table.columns}
            connection.execute(table.insert().values(nulls))


def test_round_trip_keeps_every_table_and_type(source, target, folder):
    fill_every_column(source)

    document = backup.read_backup(save(source, folder))
    restore.restore(target, Base.metadata, document)

    assert set(document["tables"]) == {table.name for table in BACKED_UP}
    assert all(len(rows) == 3 for rows in document["tables"].values())
    assert snapshot(target) == snapshot(source)


def test_round_trip_of_seeded_library(source, target, folder):
    with Session(source) as db:
        seed(db)

    restore.restore(target, Base.metadata, backup.read_backup(save(source, folder)))

    assert len(snapshot(target)["games"]) > 0
    assert snapshot(target) == snapshot(source)


def test_json_null_is_not_confused_with_sql_null(source, target, folder):
    with Session(source) as db:
        db.add(ChatMessage(role="json", content="", trace=JSON.NULL))
        db.add(ChatMessage(role="sql", content="", trace=None))
        db.commit()

    restore.restore(target, Base.metadata, backup.read_backup(save(source, folder)))

    with target.connect() as connection:
        rows = connection.execute(text("SELECT role, trace FROM chat_messages")).all()
    assert dict(map(tuple, rows)) == {"json": "null", "sql": None}


def test_restores_backup_from_older_schema(tmp_path, source, folder):
    """O código pode estar à frente da produção; a coluna nova ainda não existe lá."""
    target = make_engine(tmp_path / "antigo.db", "0002")
    for engine in (source, target):
        with engine.begin() as connection:
            connection.execute(text("ALTER TABLE recommendations DROP COLUMN trace"))
            connection.execute(text("UPDATE alembic_version SET version_num = '0002'"))
    with Session(source) as db:
        seed(db)
        game_id = db.scalar(select(Game.id).limit(1))
    with source.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO recommendations (id, game_id, reason, source, based_on, created_at)"
                " VALUES (:id, :game, 'r', 'ai', '{}', '2026-12-18 10:00:00')"
            ),
            {"id": uuid.uuid4().hex, "game": game_id.hex},
        )

    restore.restore(target, Base.metadata, backup.read_backup(save(source, folder)))

    with target.connect() as connection:
        assert connection.scalar(text("SELECT reason FROM recommendations")) == "r"
    target.dispose()


def test_restores_backup_from_before_the_spending_tables(tmp_path, folder):
    engines = [make_engine(tmp_path / f"{name}.db", "0004") for name in ("antes", "depois")]
    for engine in engines:
        with engine.begin() as connection:
            connection.execute(text("DROP TABLE purchases"))
            connection.execute(text("DROP TABLE spending_limit"))
    old, new = engines
    with Session(old) as db:
        seed(db)

    restore.restore(new, Base.metadata, backup.read_backup(save(old, folder)))

    with new.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(Game)) == 18
    for engine in engines:
        engine.dispose()


def test_fails_when_database_has_unknown_column(source, folder):
    with source.begin() as connection:
        connection.execute(text("ALTER TABLE games ADD COLUMN nova TEXT"))

    with pytest.raises(backup.BackupError, match="nova"):
        save(source, folder)
    assert not folder.exists()


def test_rotation_keeps_recent_and_ignores_other_files(source, folder):
    with Session(source) as db:
        seed(db)
    folder.mkdir()
    strangers = [
        folder / "lhgames-2020-01-01-000000.json.gz.bak",
        folder / "lhgames-2020-01-01.json.gz",
        folder / "copia-lhgames-2020-01-01-000000.json.gz",
        folder / "backup.log",
    ]
    for path in strangers:
        path.write_text("meu")

    saved = [save(source, folder, NOW + timedelta(days=day)) for day in range(backup.KEEP + 2)]

    assert [path.exists() for path in saved] == [False] * 2 + [True] * backup.KEEP
    assert all(path.exists() for path in strangers)


def test_empty_library_never_removes_last_backup_with_games(source, folder, capsys):
    with Session(source) as db:
        seed(db)
    older = save(source, folder, NOW - timedelta(days=1))
    last_with_games = save(source, folder)
    with source.begin() as connection:
        connection.execute(Game.__table__.delete())

    empty = [save(source, folder, NOW + timedelta(days=d)) for d in range(1, backup.KEEP + 5)]

    assert last_with_games.exists()
    assert not older.exists()
    assert empty[-1].exists()
    assert len(list(folder.iterdir())) == backup.KEEP + 1
    assert "biblioteca está vazia" in capsys.readouterr().out


def test_interrupted_write_leaves_nothing_behind(source, folder, monkeypatch):
    previous = save(source, folder)

    def interrupt(document, file, **_):
        file.write('{"format_version": 1')
        raise KeyboardInterrupt

    monkeypatch.setattr(backup.json, "dump", interrupt)
    with pytest.raises(KeyboardInterrupt):
        save(source, folder, NOW + timedelta(days=1))

    assert list(folder.iterdir()) == [previous]


def test_discards_file_that_does_not_match_database(source, folder, monkeypatch):
    with Session(source) as db:
        seed(db)
    dump = json.dump

    def lose_games(document, file, **options):
        dump({**document, "tables": {**document["tables"], "games": []}}, file, **options)

    monkeypatch.setattr(backup.json, "dump", lose_games)
    with pytest.raises(backup.BackupError, match="não confere"):
        save(source, folder)
    assert list(folder.iterdir()) == []


@pytest.mark.parametrize(
    "content", [b"", b"texto", gzip.compress(b"{}"), gzip.compress(b"{" * 99)[:-9]]
)
def test_rejects_invalid_file(tmp_path, content):
    path = tmp_path / "lhgames.json.gz"
    path.write_bytes(content)
    with pytest.raises(backup.BackupError):
        backup.read_backup(path)


def use_database(monkeypatch, engine):
    for module in (backup, restore):
        monkeypatch.setattr(module, "load_database", lambda: (engine, Base.metadata))


def test_restore_refuses_target_with_data(source, target, folder, monkeypatch, capsys):
    path = save(source, folder)
    with Session(target) as db:
        db.add(Memory(content="já existia"))
        db.commit()
    before = snapshot(target)
    use_database(monkeypatch, target)

    assert restore.main([str(path), "--sim"]) == 1
    assert "memories já tem dados" in capsys.readouterr().err
    assert snapshot(target) == before


def test_restore_explains_revision_mismatch(source, tmp_path, folder, monkeypatch, capsys):
    path = save(source, folder)
    other = make_engine(tmp_path / "outro.db", "0001")
    use_database(monkeypatch, other)

    assert restore.main([str(path), "--sim"]) == 1
    assert "alembic upgrade 0003" in capsys.readouterr().err
    other.dispose()


def test_restore_rolls_back_everything_on_failure(source, target, folder):
    fill_every_column(source)
    document = backup.read_backup(save(source, folder))
    document["tables"]["recommendations"][0]["game_id"] = str(uuid.uuid4())

    with pytest.raises(Exception, match="FOREIGN KEY"):
        restore.restore(target, Base.metadata, document)
    assert not any(snapshot(target).values())


@pytest.mark.parametrize(("answer", "code", "games"), [("sim", 1, 0), ("RESTAURAR", 0, 18)])
def test_restore_asks_for_typed_confirmation(
    source, target, folder, monkeypatch, capsys, answer, code, games
):
    with Session(source) as db:
        seed(db)
    path = save(source, folder)
    use_database(monkeypatch, target)
    monkeypatch.setattr("builtins.input", lambda _: answer)

    assert restore.main([str(path)]) == code
    assert "destino.db" in capsys.readouterr().out
    with target.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(Game)) == games


def test_connection_failure_does_not_expose_password(folder, tmp_path, monkeypatch, capsys):
    def refuse():
        raise psycopg.OperationalError(f"connection failed: password={SECRET}")

    engine = create_engine(f"postgresql+psycopg://usuario:{SECRET}@host/banco", creator=refuse)
    use_database(monkeypatch, engine)
    log = tmp_path / "backup.log"
    waits = []
    monkeypatch.setattr(backup.time, "sleep", waits.append)

    args = ["--pasta", str(folder), "--log", str(log), "--tentativas-extras", "2"]
    assert backup.main(args) == 1
    assert len(waits) == 2
    content = log.read_text(encoding="utf-8")
    assert content.count("Falha ao acessar o banco (OperationalError)") == 3
    assert SECRET not in content

    assert backup.main(["--pasta", str(folder)]) == 1
    output = capsys.readouterr()
    assert SECRET not in output.out + output.err
    assert not folder.exists()


@pytest.mark.parametrize("script", ["backup.py", "restore.py"])
def test_invalid_configuration_does_not_expose_password(source, folder, tmp_path, script):
    file = [str(save(source, folder))] if script == "restore.py" else []
    result = subprocess.run(
        [sys.executable, str(Path(backup.__file__).with_name(script)), *file],
        # Fora de api/, para não ler o .env.
        cwd=tmp_path,
        env={**os.environ, "DATABASE_URL": f"postgresql://usuario:{SECRET}@host:{SECRET}/banco"},
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )
    assert result.returncode == 1
    assert SECRET not in result.stdout + result.stderr
    assert "api/.env" in result.stderr


def test_log_stays_small(tmp_path):
    log = tmp_path / "backup.log"
    log.write_text("linha de histórico\n" * 10_000, encoding="utf-8")
    with backup.redirect_output(log):
        print("última")
    lines = log.read_text(encoding="utf-8").splitlines()
    assert len(lines) == 201
    assert lines[-1] == "última"
