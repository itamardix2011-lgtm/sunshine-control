#!/usr/bin/env python
"""
Script de seed para datos iniciales de SUNSHINE CONTROL
Crea usuarios admin, catálogos base, y datos de prueba
"""
import asyncio
import sys
from pathlib import Path

# Configurar event loop policy para Windows (psycopg requiere SelectorEventLoop)
if sys.platform == "win32":
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass  # Ya configurado o no disponible

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import init_db, close_db, get_async_session
from models.catalogos import TipoVehiculo, CategoriaVehiculo, Naviera, TipoNave
from models.personas_vehiculos import Chofer
from models.enums import (
    TipoVehiculoNombre, CategoriaVehiculoNombre, TipoNaveNombre
)
from core.security import get_password_hash
from core.logging_config import get_logger

logger = get_logger(__name__)


async def seed_catalogos(session: AsyncSession):
    """Crea catálogos base si no existen"""
    logger.info("🌱 Seed: Catálogos base...")
    
    # Tipos de vehículo
    for nombre in TipoVehiculoNombre:
        stmt = select(TipoVehiculo).where(TipoVehiculo.nombre == nombre)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            session.add(TipoVehiculo(nombre=nombre))
            logger.info(f"  ✅ TipoVehiculo: {nombre.value}")
    
    # Categorías de vehículo
    for nombre in CategoriaVehiculoNombre:
        stmt = select(CategoriaVehiculo).where(CategoriaVehiculo.nombre == nombre)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            session.add(CategoriaVehiculo(nombre=nombre))
            logger.info(f"  ✅ CategoriaVehiculo: {nombre.value}")
    
    # Tipos de nave
    for nombre in TipoNaveNombre:
        stmt = select(TipoNave).where(TipoNave.nombre == nombre)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            session.add(TipoNave(nombre=nombre))
            logger.info(f"  ✅ TipoNave: {nombre.value}")
    
    # Navieras comunes
    navieras_default = [
        "MAERSK", "MSC", "CMA CGM", "HAPAG-LLOYD", "COSCO",
        "EVERGREEN", "OOCL", "YANG MING", "ZIM", "PIL"
    ]
    for nav in navieras_default:
        stmt = select(Naviera).where(Naviera.nombre == nav)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            session.add(Naviera(nombre=nav))
            logger.info(f"  ✅ Naviera: {nav}")
    
    await session.flush()


async def seed_admin_user(session: AsyncSession):
    """Crea usuario administrador por defecto"""
    logger.info("🌱 Seed: Usuario admin...")
    
    stmt = select(Chofer).where(Chofer.brevete == "ADMIN001")
    result = await session.execute(stmt)
    admin = result.scalar_one_or_none()
    
    if not admin:
        admin = Chofer(
            brevete="ADMIN001",
            nombres="Administrador",
            apellidos="Sistema",
            password_hash=get_password_hash("SunshineAdmin2024!"),
            activo=True,
        )
        session.add(admin)
        logger.info("  ✅ Admin creado: ADMIN001 / SunshineAdmin2024!")
    else:
        logger.info("  ℹ️ Admin ya existe")
    
    # Usuario operador de prueba
    stmt = select(Chofer).where(Chofer.brevete == "OPER001")
    result = await session.execute(stmt)
    oper = result.scalar_one_or_none()
    
    if not oper:
        oper = Chofer(
            brevete="OPER001",
            nombres="Operador",
            apellidos="Prueba",
            password_hash=get_password_hash("Operador123!"),
            activo=True,
        )
        session.add(oper)
        logger.info("  ✅ Operador creado: OPER001 / Operador123!")
    
    await session.flush()


async def seed_test_data(session: AsyncSession):
    """Crea datos de prueba para desarrollo"""
    logger.info("🌱 Seed: Datos de prueba...")
    
    # Choferes de prueba
    choferes_test = [
        {"brevete": "CHOPE001", "nombres": "Carlos", "apellidos": "García López", "password": "Chofer123!"},
        {"brevete": "CHOPE002", "nombres": "María", "apellidos": "Rodríguez Pérez", "password": "Chofer123!"},
        {"brevete": "CHOPE003", "nombres": "Luis", "apellidos": "Martínez Silva", "password": "Chofer123!"},
    ]
    
    for ch_data in choferes_test:
        stmt = select(Chofer).where(Chofer.brevete == ch_data["brevete"])
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            chofer = Chofer(
                brevete=ch_data["brevete"],
                nombres=ch_data["nombres"],
                apellidos=ch_data["apellidos"],
                password_hash=get_password_hash(ch_data["password"]),
                activo=True,
            )
            session.add(chofer)
            logger.info(f"  ✅ Chofer: {ch_data['brevete']}")
    
    await session.flush()
    
    # Obtener IDs para vehículos de prueba
    stmt = select(TipoVehiculo).where(TipoVehiculo.nombre == TipoVehiculoNombre.CAMIONETA)
    result = await session.execute(stmt)
    tipo_camioneta = result.scalar_one()
    
    stmt = select(TipoVehiculo).where(TipoVehiculo.nombre == TipoVehiculoNombre.CAMION)
    result = await session.execute(stmt)
    tipo_camion = result.scalar_one()
    
    stmt = select(CategoriaVehiculo).where(CategoriaVehiculo.nombre == CategoriaVehiculoNombre.PLANTA)
    result = await session.execute(stmt)
    cat_planta = result.scalar_one()
    
    stmt = select(CategoriaVehiculo).where(CategoriaVehiculo.nombre == CategoriaVehiculoNombre.EXTERNO)
    result = await session.execute(stmt)
    cat_externo = result.scalar_one()
    
    stmt = select(Chofer).where(Chofer.brevete == "CHOPE001")
    result = await session.execute(stmt)
    chofer1 = result.scalar_one()
    
    from models.personas_vehiculos import Vehiculo
    
    vehiculos_test = [
        {"placa": "ABC-123", "marca": "Toyota", "modelo": "Hilux", "id_tipo_vehiculo": tipo_camioneta.id_tipo_vehiculo, "id_categoria": cat_planta.id_categoria},
        {"placa": "XYZ-789", "marca": "Ford", "modelo": "Ranger", "id_tipo_vehiculo": tipo_camioneta.id_tipo_vehiculo, "id_categoria": cat_planta.id_categoria},
        {"placa": "TRK-001", "marca": "Volvo", "modelo": "FH16", "id_tipo_vehiculo": tipo_camion.id_tipo_vehiculo, "id_categoria": cat_externo.id_categoria},
    ]
    
    for v_data in vehiculos_test:
        stmt = select(Vehiculo).where(Vehiculo.placa == v_data["placa"])
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            vehiculo = Vehiculo(**v_data)
            session.add(vehiculo)
            logger.info(f"  ✅ Vehículo: {v_data['placa']}")
    
    # Contenedores de prueba
    from models.contenedores import Contenedor
    
    contenedores_test = [
        {"placa_tracto": "TRA-001", "placa_carreta": "CAR-001", "marca_contenedor": "CIMC"},
        {"placa_tracto": "TRA-002", "placa_carreta": "CAR-002", "marca_contenedor": "SINGAMAS"},
    ]
    
    for c_data in contenedores_test:
        stmt = select(Contenedor).where(
            Contenedor.placa_tracto == c_data["placa_tracto"],
            Contenedor.placa_carreta == c_data["placa_carreta"]
        )
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            contenedor = Contenedor(**c_data)
            session.add(contenedor)
            logger.info(f"  ✅ Contenedor: {c_data['placa_tracto']}/{c_data['placa_carreta']}")
    
    await session.flush()


async def main():
    """Ejecuta todos los seeds"""
    logger.info("🌞 Iniciando seed de SUNSHINE CONTROL...")
    
    await init_db()
    
    from database import AsyncSessionLocal
    async with AsyncSessionLocal() as session:
        try:
            await seed_catalogos(session)
            await seed_admin_user(session)
            await seed_test_data(session)
            
            await session.commit()
            logger.info("✅ Seed completado exitosamente")
            
        except Exception as e:
            await session.rollback()
            logger.error(f"❌ Error en seed: {e}")
            raise
        finally:
            await close_db()


if __name__ == "__main__":
    asyncio.run(main())