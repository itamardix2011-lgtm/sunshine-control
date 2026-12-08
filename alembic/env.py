"""
Alembic environment configuration for SUNSHINE CONTROL
"""
import sys
from pathlib import Path
from logging.config import fileConfig

from sqlalchemy import create_engine, pool
from sqlalchemy.engine import Connection

from alembic import context

# Agregar directorio raíz al path para importar models
sys.path.append(str(Path(__file__).parent.parent))

# Importar modelos y config
from models.base import Base
import models
from config import settings

# this is the Alembic Config object
config = context.config

# Interpret the config file for Python logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Set target metadata for autogenerate
target_metadata = Base.metadata

# Override sqlalchemy.url from settings
config.set_main_option("sqlalchemy.url", settings.database_url_sync.replace("%", "%%"))


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
        compare_server_default=True,
        include_schemas=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection) -> None:
    context.configure(
        connection=connection,
        target_metadata=target_metadata,
        compare_type=True,
        compare_server_default=True,
        include_schemas=True,
        # Incluir funciones y triggers en detección de cambios
        include_object=include_object,
    )

    with context.begin_transaction():
        context.run_migrations()


def include_object(object, name, type_, reflected, compare_to):
    """
    Filtra qué objetos incluir en autogenerate.
    Excluye índices parciales que son difíciles de detectar.
    """
    # Excluir índices parciales (postgresql_where) - se manejan manualmente
    if type_ == "index" and getattr(object, "postgresql_where", None) is not None:
        return False
    return True


def run_migrations_online() -> None:
    """Run migrations through the synchronous PostgreSQL driver."""
    section = config.get_section(config.config_ini_section, {})
    connectable = create_engine(section["sqlalchemy.url"], poolclass=pool.NullPool)
    with connectable.connect() as connection:
        do_run_migrations(connection)
    connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
