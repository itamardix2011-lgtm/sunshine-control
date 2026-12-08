"""
Configuración de base de datos: engine, session, lifespan para FastAPI
"""
from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event, inspect, text
from sqlalchemy.engine import Engine

from models.base import Base
from models.usuarios import UsuarioSistema, TokenRecuperacion
from config import settings


# ============================================================
# ENGINE ASÍNCRONO (para FastAPI, Starlette, etc.)
# ============================================================

def create_async_engine_with_pool() -> AsyncEngine:
    """Crea el engine asíncrono con pool configurado para producción."""
    import sys
    if sys.platform == "win32":
        # Windows: configurar un event loop compatible con los controladores async.
        import asyncio
        try:
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        except Exception:
            pass  # Ya configurado o no disponible
        # Usar psycopg3 asíncrono en Windows para evitar el cierre de conexiones asyncpg.
        database_url = settings.database_url_async
        connect_args = {"ssl": "require"} if settings.database_ssl else {}
        connect_args["timeout"] = 10
        if settings.db_disable_statement_cache:
            connect_args["statement_cache_size"] = 0
        return create_async_engine(
            database_url,
            echo=settings.db_echo,
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
            pool_pre_ping=True,
            pool_recycle=3600,
            connect_args=connect_args,
        )
    else:
        # Linux/Mac: usar asyncpg
        database_url = settings.database_url_async.replace(
            "postgresql+psycopg", "postgresql+asyncpg"
        )
        connect_args = {
            "server_settings": {
                "application_name": "sunshine-api",
                "timezone": "America/Lima",
            },
            "command_timeout": 60,
            # Fail fast instead of waiting 60 s when the database is unreachable.
            "timeout": 10,
        }
        if settings.database_ssl:
            connect_args["ssl"] = "require"
        if settings.db_disable_statement_cache:
            connect_args["statement_cache_size"] = 0
        return create_async_engine(
            database_url,
            echo=settings.db_echo,
            pool_size=settings.db_pool_size,
            max_overflow=settings.db_max_overflow,
            pool_pre_ping=True,
            pool_recycle=3600,
            connect_args=connect_args,
        )


# Engine global (se inicializa en lifespan)
async_engine: AsyncEngine | None = None
AsyncSessionLocal: async_sessionmaker[AsyncSession] | None = None


async def init_db() -> None:
    """Inicializa engine y session factory"""
    global async_engine, AsyncSessionLocal
    async_engine = create_async_engine_with_pool()
    AsyncSessionLocal = async_sessionmaker(
        async_engine,
        class_=AsyncSession,
        expire_on_commit=False,
        autoflush=False,
    )
    # create_all solo se permite fuera de producción. Los despliegues usan Alembic.
    if settings.db_create_tables and settings.environment != "production":
        async with async_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
            await conn.run_sync(ensure_container_code_schema)
            await conn.run_sync(ensure_vehicle_photo_event_schema)


def ensure_container_code_schema(connection) -> None:
    """Completa el código de contenedor en bases locales creadas antes del catálogo."""
    inspector = inspect(connection)
    if not inspector.has_table("registros_contenedores") or not inspector.has_table("contenedores_carga"):
        return
    columns = {column["name"] for column in inspector.get_columns("registros_contenedores")}
    if "codigo_contenedor" not in columns:
        connection.execute(text("ALTER TABLE registros_contenedores ADD COLUMN codigo_contenedor VARCHAR(30)"))
    connection.execute(text("""
        UPDATE registros_contenedores
        SET codigo_contenedor = 'LEGACY-' || id_registro
        WHERE codigo_contenedor IS NULL OR btrim(codigo_contenedor) = ''
    """))
    connection.execute(text("""
        INSERT INTO contenedores_carga (codigo)
        SELECT DISTINCT codigo_contenedor
        FROM registros_contenedores
        WHERE codigo_contenedor IS NOT NULL
        ON CONFLICT (codigo) DO NOTHING
    """))
    connection.execute(text("ALTER TABLE registros_contenedores ALTER COLUMN codigo_contenedor SET NOT NULL"))
    connection.execute(text("CREATE INDEX IF NOT EXISTS ix_registros_contenedores_codigo ON registros_contenedores (codigo_contenedor)"))


def ensure_vehicle_photo_event_schema(connection) -> None:
    """Adds event-specific egress photo fields to existing local databases."""
    inspector = inspect(connection)
    if not inspector.has_table("fotos_ingreso_vehiculo") or not inspector.has_table("salidas_vehiculo"):
        return

    columns = {column["name"] for column in inspector.get_columns("fotos_ingreso_vehiculo")}
    if "id_salida" not in columns:
        connection.execute(text(
            "ALTER TABLE fotos_ingreso_vehiculo ADD COLUMN id_salida INTEGER "
            "REFERENCES salidas_vehiculo(id_salida) ON DELETE SET NULL"
        ))
    if "evento" not in columns:
        connection.execute(text(
            "ALTER TABLE fotos_ingreso_vehiculo ADD COLUMN evento VARCHAR(10) "
            "NOT NULL DEFAULT 'INGRESO'"
        ))

    check_names = {constraint["name"] for constraint in inspect(connection).get_check_constraints("fotos_ingreso_vehiculo")}
    if "ck_fotos_ingreso_vehiculo_ck_foto_evento" not in check_names:
        connection.execute(text(
            "ALTER TABLE fotos_ingreso_vehiculo ADD CONSTRAINT "
            "ck_fotos_ingreso_vehiculo_ck_foto_evento CHECK (evento IN ('INGRESO', 'SALIDA'))"
        ))
    if "ck_fotos_ingreso_vehiculo_ck_foto_evento_salida" not in check_names:
        connection.execute(text(
            "ALTER TABLE fotos_ingreso_vehiculo ADD CONSTRAINT "
            "ck_fotos_ingreso_vehiculo_ck_foto_evento_salida CHECK "
            "((evento = 'INGRESO' AND id_salida IS NULL) OR "
            "(evento = 'SALIDA' AND id_salida IS NOT NULL))"
        ))
    connection.execute(text("""
        CREATE OR REPLACE FUNCTION fn_foto_solo_planta() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE
            v_categoria VARCHAR(40);
            v_observacion TEXT;
            v_salida_ingreso INTEGER;
        BEGIN
            SELECT cv.nombre, i.observacion_condicion INTO v_categoria, v_observacion
            FROM ingresos_vehiculo i
            JOIN vehiculos v ON v.id_vehiculo = i.id_vehiculo
            JOIN categorias_vehiculo cv ON cv.id_categoria = v.id_categoria
            WHERE i.id_ingreso = NEW.id_ingreso;

            IF v_categoria IS DISTINCT FROM 'PLANTA' THEN
                RAISE EXCEPTION 'Solo se pueden registrar fotos de vehículos de PLANTA (ingreso %)', NEW.id_ingreso;
            END IF;
            IF NEW.evento = 'INGRESO' AND (v_observacion IS NULL OR btrim(v_observacion) = '') THEN
                RAISE EXCEPTION 'La foto de ingreso requiere una observación de condición (ingreso %)', NEW.id_ingreso;
            END IF;
            IF NEW.evento = 'SALIDA' THEN
                SELECT id_ingreso INTO v_salida_ingreso FROM salidas_vehiculo WHERE id_salida = NEW.id_salida;
                IF v_salida_ingreso IS DISTINCT FROM NEW.id_ingreso THEN
                    RAISE EXCEPTION 'La salida no corresponde al ingreso %', NEW.id_ingreso;
                END IF;
            END IF;
            RETURN NEW;
        END;
        $$
    """))
    connection.execute(text("DROP TRIGGER IF EXISTS tr_foto_solo_planta ON fotos_ingreso_vehiculo"))
    connection.execute(text("""
        CREATE TRIGGER tr_foto_solo_planta
        BEFORE INSERT OR UPDATE OF id_ingreso, id_salida, evento ON fotos_ingreso_vehiculo
        FOR EACH ROW EXECUTE FUNCTION fn_foto_solo_planta()
    """))


async def close_db() -> None:
    """Cierra conexiones"""
    global async_engine
    if async_engine:
        await async_engine.dispose()
        async_engine = None


# Dependency that returns a session factory - FastAPI will call it for each request
def get_async_session_factory():
    """Returns a factory function that creates new async sessions"""
    if AsyncSessionLocal is None:
        raise RuntimeError("DB no inicializada. Llama init_db() al inicio.")
    return AsyncSessionLocal


async def get_async_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency para FastAPI: yield session asíncrona"""
    if AsyncSessionLocal is None:
        raise RuntimeError("DB no inicializada. Llama init_db() al inicio.")
    async with AsyncSessionLocal() as session:
        yield session


# ============================================================
# ENGINE SÍNCRONO (para scripts, CLI, migraciones, Celery)
# ============================================================

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

sync_engine: Engine | None = None
SyncSessionLocal: sessionmaker[Session] | None = None


def init_sync_db() -> None:
    """Inicializa engine síncrono"""
    global sync_engine, SyncSessionLocal
    sync_engine = create_engine(
        settings.database_url_sync,
        echo=settings.db_echo,
        pool_size=settings.db_pool_size,
        max_overflow=settings.db_max_overflow,
        pool_pre_ping=True,
        pool_recycle=3600,
        connect_args={
            "application_name": "sunshine-sync",
            "options": "-c timezone=America/Lima",
            **({"sslmode": "require"} if settings.database_ssl else {}),
        },
    )
    SyncSessionLocal = sessionmaker(
        sync_engine,
        class_=Session,
        expire_on_commit=False,
        autoflush=False,
    )
    if settings.db_create_tables:
        Base.metadata.create_all(sync_engine)


def close_sync_db() -> None:
    global sync_engine
    if sync_engine:
        sync_engine.dispose()
        sync_engine = None


def get_sync_session() -> Session:
    """Session síncrona para scripts/CLI"""
    if SyncSessionLocal is None:
        raise RuntimeError("Sync DB no inicializada. Llama init_sync_db()")
    return SyncSessionLocal()


# ============================================================
# UTILIDADES
# ============================================================

def get_table_names() -> list[str]:
    """Lista nombres de tablas en orden de dependencia (para truncate, etc.)"""
    return [table.name for table in Base.metadata.sorted_tables]


# Event listeners para debugging (opcional)
@event.listens_for(Engine, "before_cursor_execute")
def before_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    if settings.db_echo:
        print(f"SQL: {statement[:200]}...")


@event.listens_for(Engine, "after_cursor_execute")
def after_cursor_execute(conn, cursor, statement, parameters, context, executemany):
    if settings.db_echo:
        pass  # Log timing si se desea
