from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool

from tech_support.infrastructure.settings import settings
from tech_support.infrastructure.database.base import Base
from tech_support.infrastructure.database import models

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)


target_metadata = Base.metadata

SCHEMA_NAME = "technical_support"


def include_name(name, type_, parent_names):
    """
    Restrict Alembic inspection to the technical_support schema.
    """
    if type_ == "schema":
        return name == SCHEMA_NAME

    if type_ == "table":
        return parent_names.get("schema_name") == SCHEMA_NAME

    return True


def get_database_url() -> str:
    if not settings.database_url:
        raise RuntimeError("DATABASE_URL is missing. Check your .env file.")

    return settings.database_url


def run_migrations_offline() -> None:
    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        include_schemas=True,
        include_name=include_name,
        version_table="alembic_version",
        version_table_schema=SCHEMA_NAME,
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = create_engine(
        get_database_url(),
        poolclass=pool.NullPool,
    )

    try:
        with connectable.connect() as connection:
            context.configure(
                connection=connection,
                target_metadata=target_metadata,
                include_schemas=True,
                include_name=include_name,
                version_table="alembic_version",
                version_table_schema=SCHEMA_NAME,
                compare_type=True,
            )

            with context.begin_transaction():
                context.run_migrations()
    finally:
        connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
