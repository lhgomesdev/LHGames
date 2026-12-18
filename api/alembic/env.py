import app.models  # noqa: F401 - registra as tabelas no metadata
from alembic import context
from app.config import get_settings
from app.db import Base, engine, normalize_url


def run_offline() -> None:
    context.configure(
        url=normalize_url(get_settings().database_url),
        target_metadata=Base.metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_online() -> None:
    with engine.connect() as connection:
        # O SQLite quase não tem ALTER TABLE; o modo batch recria a tabela.
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            render_as_batch=connection.dialect.name == "sqlite",
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_offline()
else:
    run_online()
