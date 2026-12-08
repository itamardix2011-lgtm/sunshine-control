"""
Endpoints de Salud y Monitoreo del Sistema
"""
import logging
import time

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text, select, func
from sqlalchemy.pool import Pool

import database
from database import get_async_session
from models.catalogos import TipoVehiculo, CategoriaVehiculo, Naviera, TipoNave
from models.personas_vehiculos import Chofer, Vehiculo
from models.movimientos_vehiculo import IngresoVehiculo, SalidaVehiculo, FotoIngresoVehiculo
from models.contenedores import Contenedor, IngresoContenedor, SalidaContenedor, Precinto, GuiaRemision
from config import settings
from core.dependencies import require_roles

router = APIRouter()
logger = logging.getLogger(__name__)


@router.get(
    "/live",
    summary="Liveness probe (Kubernetes)",
    description="Verifica que la aplicación está corriendo"
)
async def liveness():
    return {"status": "alive", "service": "sunshine-control"}


@router.get(
    "/ready",
    summary="Readiness probe (Kubernetes)",
    description="Verifica que la aplicación está lista para recibir tráfico (BD conectada)"
)
async def readiness():
    started = time.perf_counter()
    try:
        if database.async_engine is None:
            raise RuntimeError("La conexión a la base de datos aún no se ha inicializado")
        async with database.async_engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return {
            "status": "ready",
            "database": "connected",
            "elapsed_ms": round((time.perf_counter() - started) * 1000),
        }
    except Exception as e:
        elapsed_ms = round((time.perf_counter() - started) * 1000)
        # Log the real cause: the HTTP response stays intentionally generic.
        logger.exception("Readiness check failed after %s ms", elapsed_ms)
        return JSONResponse(
            status_code=503,
            content={
                "status": "not_ready",
                "database": "disconnected",
                "error_type": type(e).__name__,
                "error": str(e) or repr(e),
                "elapsed_ms": elapsed_ms,
            },
        )


@router.get(
    "/db",
    summary="Estado detallado de base de datos",
    description="Información de conexiones, pool, y conteos de tablas principales",
    dependencies=[Depends(require_roles("superadmin", "admin"))],
)
async def database_status(
    session: AsyncSession = Depends(get_async_session)
):
    # Pool info
    if database.async_engine is None:
        return {"database": "disconnected", "error": "La conexión a la base de datos aún no se ha inicializado"}
    pool: Pool = database.async_engine.pool
    pool_info = {
        "size": pool.size(),
        "checked_in": pool.checkedin(),
        "checked_out": pool.checkedout(),
        "overflow": pool.overflow(),
        "total": pool.size() + pool.overflow(),
    }
    
    # Conteo de registros por tabla principal
    tables = [
        ("tipos_vehiculo", TipoVehiculo),
        ("categorias_vehiculo", CategoriaVehiculo),
        ("navieras", Naviera),
        ("tipos_nave", TipoNave),
        ("choferes", Chofer),
        ("vehiculos", Vehiculo),
        ("ingresos_vehiculo", IngresoVehiculo),
        ("salidas_vehiculo", SalidaVehiculo),
        ("fotos_ingreso_vehiculo", FotoIngresoVehiculo),
        ("contenedores", Contenedor),
        ("ingresos_contenedor", IngresoContenedor),
        ("salidas_contenedor", SalidaContenedor),
        ("precintos", Precinto),
        ("guias_remision", GuiaRemision),
    ]
    
    counts = {}
    for name, model in tables:
        try:
            stmt = select(func.count()).select_from(model.__table__)
            result = await session.execute(stmt)
            counts[name] = result.scalar() or 0
        except Exception:
            counts[name] = -1
    
    # Estado de ingresos abiertos
    from models.enums import EstadoVisita
    stmt = select(func.count(IngresoVehiculo.id_ingreso)).where(IngresoVehiculo.estado == EstadoVisita.DENTRO)
    result = await session.execute(stmt)
    vehiculos_dentro = result.scalar() or 0
    
    stmt = select(func.count(IngresoContenedor.id_ingreso)).where(IngresoContenedor.estado == EstadoVisita.DENTRO)
    result = await session.execute(stmt)
    contenedores_dentro = result.scalar() or 0
    
    return {
        "database": "connected",
        "pool": pool_info,
        "table_counts": counts,
        "estados_actuales": {
            "vehiculos_dentro": vehiculos_dentro,
            "contenedores_dentro": contenedores_dentro,
        },
        "config": {
            "pool_size": settings.db_pool_size,
            "max_overflow": settings.db_max_overflow,
        }
    }


@router.get(
    "/version",
    summary="Versión de la aplicación"
)
async def version():
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "debug": settings.debug,
    }


@router.get(
    "/config",
    summary="Configuración no sensible",
    description="Muestra configuración pública (sin secrets)"
)
async def config_info():
    return {
        "app_name": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "debug": settings.debug,
        "cors_origins": settings.cors_origins,
        "log_level": settings.log_level,
        "log_format": settings.log_format,
        "database_ssl": settings.database_ssl,
        "db_pool_size": settings.db_pool_size,
        "db_max_overflow": settings.db_max_overflow,
        "access_token_expire_minutes": settings.access_token_expire_minutes,
        "storage_type": settings.storage_type,
    }
