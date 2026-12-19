"""Restaura um backup em um banco vazio: uv run python restore.py <arquivo>"""

import argparse
import sys
import uuid
from datetime import date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import (
    JSON,
    Column,
    Connection,
    Date,
    DateTime,
    Engine,
    MetaData,
    Table,
    Uuid,
    column,
    inspect,
    literal,
    select,
    table,
)

from backup import (
    BackupError,
    Document,
    current_revision,
    describe_error,
    describe_rows,
    describe_target,
    load_database,
    read_backup,
)

CONFIRMATION = "RESTAURAR"


def check_target(connection: Connection, metadata: MetaData, document: Document) -> None:
    check_revision(current_revision(connection), document["alembic_revision"])
    existing = set(inspect(connection).get_table_names())
    for name in document["tables"]:
        if name not in metadata.tables or name not in existing:
            raise BackupError(f"A tabela {name} do backup não existe no banco ou neste código.")
        if connection.scalar(select(literal(1)).select_from(metadata.tables[name]).limit(1)):
            raise BackupError(f"A tabela {name} já tem dados. A restauração exige um banco vazio.")


def check_revision(current: str | None, expected: str) -> None:
    if current == expected:
        return
    raise BackupError(
        f"O backup é da revisão {expected} e o banco está em {current or 'nenhuma'}. "
        "Em um banco novo e vazio:\n"
        f"  1. uv run alembic upgrade {expected}\n"
        "  2. rode este comando de novo\n"
        "  3. uv run alembic upgrade head"
    )


def restore(engine: Engine, metadata: MetaData, document: Document) -> None:
    with engine.begin() as connection:
        check_target(connection, metadata, document)
        for target in metadata.sorted_tables:
            if rows := document["tables"].get(target.name):
                insert_rows(connection, target, rows)


def insert_rows(connection: Connection, target: Table, rows: list[Document]) -> None:
    if unknown := set(rows[0]) - set(target.columns.keys()):
        raise BackupError(
            f"Este código não tem mais as colunas {', '.join(sorted(unknown))} de {target.name}. "
            "Use a versão do projeto da época do backup."
        )
    columns = [target.columns[name] for name in rows[0]]
    # Sem os defaults do modelo, que preencheriam colunas ainda inexistentes nessa revisão.
    plain_table = table(target.name, *(column(item.name, item.type) for item in columns))
    connection.execute(
        plain_table.insert(),
        [{item.name: decode(item, row[item.name]) for item in columns} for row in rows],
    )


def decode(item: Column, value: Any) -> Any:
    if value is None:
        return None
    if isinstance(item.type, JSON):
        return JSON.NULL if value["json"] is None else value["json"]
    if isinstance(item.type, Uuid):
        return uuid.UUID(value)
    if isinstance(getattr(item.type, "impl_instance", item.type), DateTime):
        return datetime.fromisoformat(value)
    if isinstance(item.type, Date):
        return date.fromisoformat(value)
    return value


def confirm() -> None:
    if input(f"Digite {CONFIRMATION} para continuar: ").strip() != CONFIRMATION:
        raise BackupError("Restauração cancelada.")


def run(path: Path, confirmed: bool) -> None:
    document = read_backup(path)
    engine, metadata = load_database()
    print(f"Backup: {path.name}, criado em {document['created_at']}")
    print(f"Conteúdo: {describe_rows(document)}")
    print(f"Destino: {describe_target(engine.url)}")
    with engine.connect() as connection:
        check_target(connection, metadata, document)
    if not confirmed:
        confirm()
    restore(engine, metadata, document)
    print("Backup restaurado.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Restaura um backup em um banco vazio.")
    parser.add_argument("file", metavar="arquivo", type=Path)
    parser.add_argument("--sim", dest="confirmed", action="store_true", help="não pede confirmação")
    args = parser.parse_args(argv)
    try:
        run(args.file, args.confirmed)
    except Exception as error:
        print(f"ERRO: {describe_error(error)}\nNada foi alterado.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
