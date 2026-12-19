"""Salva uma cópia do banco em backups/: uv run python backup.py"""

import argparse
import gzip
import json
import os
import re
import sys
import time
import traceback
import uuid
import zlib
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import (
    JSON,
    URL,
    Column,
    Connection,
    Engine,
    MetaData,
    Table,
    Text,
    cast,
    inspect,
    select,
    text,
)
from sqlalchemy.exc import SQLAlchemyError

BACKUP_DIR = Path(__file__).resolve().parent.parent / "backups"
FORMAT_VERSION = 1
KEEP = 30
RETRY_WAIT_SECONDS = 600
LOG_MAX_BYTES = 100_000

# O cache do catálogo se refaz sozinho.
SKIPPED_TABLES = {"catalog_cache"}
FILE_NAME = re.compile(r"lhgames-\d{4}-\d{2}-\d{2}-\d{6}\.json\.gz")

Document = dict[str, Any]


class BackupError(Exception):
    """Falha com mensagem pronta para o usuário, sem dados sensíveis."""


def load_database() -> tuple[Engine, MetaData]:
    # O import lê o .env e falha se ele estiver errado. Feito aqui, e não no topo, o erro
    # chega ao log e sem o texto original, que pode conter a senha do banco.
    try:
        from app import models
        from app.db import engine
    except Exception as error:
        raise BackupError(
            f"Configuração inválida ({type(error).__name__}). Confira o arquivo api/.env."
        ) from None
    return engine, models.Base.metadata


def describe_target(url: URL) -> str:
    return f"{url.host or 'arquivo local'} / {url.database}"


def describe_error(error: Exception) -> str:
    """Explica a falha sem repetir a mensagem original, que pode expor dados da conexão."""
    if isinstance(error, BackupError):
        return str(error)
    if isinstance(error, SQLAlchemyError):
        code = getattr(getattr(error, "orig", None), "sqlstate", None)
        detail = type(error).__name__ + (f", código {code}" if code else "")
        return (
            f"Falha ao acessar o banco ({detail}). Confira a internet, a DATABASE_URL "
            "e se o projeto não está pausado no Supabase."
        )
    if isinstance(error, OSError):
        return f"Falha ao acessar um arquivo ({type(error).__name__}): {error.strerror}"
    frame = traceback.extract_tb(error.__traceback__)[-1]
    place = f"{Path(frame.filename).name}:{frame.lineno}"
    return f"Erro inesperado ({type(error).__name__} em {place})."


# Leitura do banco


def current_revision(connection: Connection) -> str | None:
    if not inspect(connection).has_table("alembic_version"):
        return None
    return connection.scalar(text("SELECT version_num FROM alembic_version"))


def read_database(engine: Engine, metadata: MetaData) -> Document:
    with engine.connect() as connection:
        if connection.dialect.name == "postgresql":
            connection = connection.execution_options(
                isolation_level="REPEATABLE READ", postgresql_readonly=True
            )
        revision = current_revision(connection)
        if revision is None:
            raise BackupError(
                "O banco não tem as tabelas do LHGames. Rode o comando dentro da pasta api/ "
                "e confira a DATABASE_URL."
            )
        return {
            "format_version": FORMAT_VERSION,
            "alembic_revision": revision,
            "created_at": datetime.now().astimezone().isoformat(),
            "tables": {
                table.name: read_rows(connection, table, columns)
                for table, columns in stored_tables(connection, metadata)
            },
        }


def stored_tables(
    connection: Connection, metadata: MetaData
) -> Iterator[tuple[Table, list[Column]]]:
    """Tabelas e colunas que existem no banco, que pode estar uma migration atrás do código."""
    inspector = inspect(connection)
    existing = set(inspector.get_table_names())
    unknown = existing - set(metadata.tables) - {"alembic_version"}
    if unknown:
        print(f"AVISO: tabelas desconhecidas ficaram fora do backup: {', '.join(sorted(unknown))}")

    for table in metadata.sorted_tables:
        if table.name in SKIPPED_TABLES or table.name not in existing:
            continue
        names = {column["name"] for column in inspector.get_columns(table.name)}
        if missing := names - set(table.columns.keys()):
            raise BackupError(
                f"O banco tem colunas que este código não conhece em {table.name}: "
                f"{', '.join(sorted(missing))}. Atualize o projeto (git pull)."
            )
        yield table, [column for column in table.columns if column.name in names]


def read_rows(connection: Connection, table: Table, columns: list[Column]) -> list[Document]:
    # O JSON vem como texto porque, já convertido, o null do JSON e o NULL do SQL viram None.
    selected = [
        cast(column, Text).label(column.name) if isinstance(column.type, JSON) else column
        for column in columns
    ]
    rows = connection.execute(select(*selected).order_by(*table.primary_key)).mappings()
    return [{column.name: encode(column, row[column.name]) for column in columns} for row in rows]


def encode(column: Column, value: Any) -> Any:
    if value is None:
        return None
    if isinstance(column.type, JSON):
        return {"json": json.loads(value)}
    if isinstance(value, uuid.UUID):
        return str(value)
    if isinstance(value, date):  # inclui datetime
        return value.isoformat()
    return value


# Arquivos


def create_backup(engine: Engine, metadata: MetaData, folder: Path, now: datetime) -> Path:
    document = read_database(engine, metadata)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"lhgames-{now:%Y-%m-%d-%H%M%S}.json.gz"
    write_backup(path, document)
    print(f"Backup salvo: {path} ({describe_rows(document)})")
    rotate(folder, path, has_games(document))
    return path


def write_backup(path: Path, document: Document) -> None:
    """Só dá o nome final ao arquivo depois de gravado por inteiro e conferido."""
    temporary = path.with_name("lhgames-backup.tmp")
    try:
        with open(temporary, "wb") as raw:
            with gzip.open(raw, "wt", encoding="utf-8") as file:
                json.dump(document, file, ensure_ascii=False, indent=1)
            raw.flush()
            os.fsync(raw.fileno())
        if count_rows(read_backup(temporary)) != count_rows(document):
            raise BackupError("O arquivo gravado não confere com o banco; backup descartado.")
        temporary.rename(path)
    finally:
        temporary.unlink(missing_ok=True)


def read_backup(path: Path) -> Document:
    try:
        with gzip.open(path, "rt", encoding="utf-8") as file:
            document = json.load(file)
    except FileNotFoundError:
        raise BackupError(f"Arquivo não encontrado: {path}") from None
    except (gzip.BadGzipFile, EOFError, ValueError, zlib.error):
        raise BackupError(f"O arquivo {path.name} está corrompido ou não é um backup.") from None
    if not isinstance(document, dict) or document.get("format_version") != FORMAT_VERSION:
        raise BackupError(f"O arquivo {path.name} não está no formato {FORMAT_VERSION} de backup.")
    return document


def count_rows(document: Document) -> dict[str, int]:
    return {name: len(rows) for name, rows in document["tables"].items()}


def describe_rows(document: Document) -> str:
    return ", ".join(f"{name}: {count}" for name, count in count_rows(document).items())


def has_games(document: Document) -> bool:
    return bool(document["tables"].get("games"))


def rotate(folder: Path, newest: Path, newest_has_games: bool) -> None:
    previous = sorted(
        (path for path in folder.iterdir() if FILE_NAME.fullmatch(path.name) and path != newest),
        reverse=True,
    )
    expired = previous[KEEP - 1 :]
    if not newest_has_games:
        last_with_games = next((path for path in previous if file_has_games(path)), None)
        if last_with_games:
            print(f"AVISO: a biblioteca está vazia. O último backup com jogos é {last_with_games}")
            expired = [path for path in expired if path != last_with_games]

    for path in expired:
        try:
            path.unlink()
        except OSError:
            print(f"AVISO: não foi possível apagar o backup antigo {path.name}")


def file_has_games(path: Path) -> bool:
    try:
        return has_games(read_backup(path))
    except BackupError:
        return False


# Linha de comando


@contextmanager
def redirect_output(log: Path | None) -> Iterator[None]:
    """Manda a saída para o log: o pythonw, usado na tarefa agendada, não tem console."""
    if log is None:
        yield
        return
    log.parent.mkdir(parents=True, exist_ok=True)
    trim_log(log)
    previous = sys.stdout, sys.stderr
    with open(log, "a", encoding="utf-8", buffering=1) as file:
        sys.stdout = sys.stderr = file
        try:
            yield
        finally:
            sys.stdout, sys.stderr = previous


def trim_log(log: Path) -> None:
    if log.exists() and log.stat().st_size > LOG_MAX_BYTES:
        lines = log.read_text(encoding="utf-8", errors="replace").splitlines(keepends=True)
        log.write_text("".join(lines[-200:]), encoding="utf-8")


def run_with_retries(action: Callable[[], object], retries: int) -> int:
    for remaining in range(retries, -1, -1):
        print(f"[{datetime.now():%d/%m/%Y %H:%M:%S}] Iniciando backup")
        try:
            action()
            return 0
        except Exception as error:
            print(f"ERRO: {describe_error(error)}", file=sys.stderr)
        if remaining:
            print(f"Nova tentativa em {RETRY_WAIT_SECONDS // 60} minutos.")
            time.sleep(RETRY_WAIT_SECONDS)
    return 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Salva uma cópia do banco do LHGames.")
    parser.add_argument("--pasta", dest="folder", type=Path, default=BACKUP_DIR)
    parser.add_argument("--log", type=Path, help="grava a saída neste arquivo")
    parser.add_argument("--tentativas-extras", dest="retries", type=int, default=0)
    args = parser.parse_args(argv)

    with redirect_output(args.log):
        return run_with_retries(
            lambda: create_backup(*load_database(), args.folder, datetime.now()), args.retries
        )


if __name__ == "__main__":
    sys.exit(main())
