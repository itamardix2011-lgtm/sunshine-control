#!/usr/bin/env python
"""
Script de seed síncrono para datos iniciales de SUNSHINE CONTROL
Crea usuarios admin, catálogos base, y datos de prueba
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.orm import Session

from database import init_sync_db, close_sync_db, get_sync_session
from models.catalogos import TipoVehiculo, CategoriaVehiculo, Naviera, TipoNave
from models.personas_vehiculos import Chofer, Vehiculo
from models.contenedores import Contenedor
from models.enums import (
    TipoVehiculoNombre, CategoriaVehiculoNombre, TipoNaveNombre
)
from core.security import get_password_hash
from core.logging_config import get_logger

logger = get_logger(__name__)


def seed_catalogos(session: Session):
    """Crea catálogos base si no existen"""
    logger.info("🌱 Seed: Catálogos base...")
    
    # Tipos de vehículo
    for nombre in TipoVehiculoNombre:
        stmt = select(TipoVehiculo).where(TipoVehiculo.nombre == nombre)
        result = session.execute(stmt)
        if not result.scalar_one_or_none():
            session.add(TipoVehiculo(nombre=nombre))
            logger.info(f"  ✅ TipoVehiculo: {nombre.value}")
    
    # Categorías de vehículo
    for nombre in CategoriaVehiculoNombre:
        stmt = select(CategoriaVehiculo).where(CategoriaVehiculo.nombre == nombre)
        result = session.execute(stmt)
        if not result.scalar_one_or_none():
            session.add(CategoriaVehiculo(nombre=nombre))
            logger.info(f"  ✅ CategoriaVehiculo: {nombre.value}")
    
    # Tipos de nave
    for nombre in TipoNaveNombre:
        stmt = select(TipoNave).where(TipoNave.nombre == nombre)
        result = session.execute(stmt)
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
        result = session.execute(stmt)
        if not result.scalar_one_or_none():
            session.add(Naviera(nombre=nav))
            logger.info(f"  ✅ Naviera: {nav}")
    
    session.flush()


def seed_admin_user(session: Session):
    """Crea usuario administrador por defecto"""
    logger.info("🌱 Seed: Usuario admin...")
    
    stmt = select(Chofer).where(Chofer.brevete == "ADMIN001")
    result = session.execute(stmt)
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
    result = session.execute(stmt)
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
    
    session.flush()


def seed_test_data(session: Session):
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
        result = session.execute(stmt)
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
    
    session.flush()
    
    # Obtener IDs para vehículos de prueba
    stmt = select(TipoVehiculo).where(TipoVehiculo.nombre == TipoVehiculoNombre.CAMIONETA)
    result = session.execute(stmt)
    tipo_camioneta = result.scalar_one()
    
    stmt = select(TipoVehiculo).where(TipoVehiculo.nombre == TipoVehiculoNombre.CAMION)
    result = session.execute(stmt)
    tipo_camion = result.scalar_one()
    
    stmt = select(CategoriaVehiculo).where(CategoriaVehiculo.nombre == CategoriaVehiculoNombre.PLANTA)
    result = session.execute(stmt)
    cat_planta = result.scalar_one()
    
    stmt = select(CategoriaVehiculo).where(CategoriaVehiculo.nombre == CategoriaVehiculoNombre.EXTERNO)
    result = session.execute(stmt)
    cat_externo = result.scalar_one()
    
    stmt = select(Chofer).where(Chofer.brevete == "CHOPE001")
    result = session.execute(stmt)
    chofer1 = result.scalar_one()
    
    vehiculos_test = [
        {"placa": "ABC-123", "marca": "Toyota", "modelo": "Hilux", "id_tipo_vehiculo": tipo_camioneta.id_tipo_vehiculo, "id_categoria": cat_planta.id_categoria},
        {"placa": "XYZ-789", "marca": "Ford", "modelo": "Ranger", "id_tipo_vehiculo": tipo_camioneta.id_tipo_vehiculo, "id_categoria": cat_planta.id_categoria},
        {"placa": "TRK-001", "marca": "Volvo", "modelo": "FH16", "id_tipo_vehiculo": tipo_camion.id_tipo_vehiculo, "id_categoria": cat_externo.id_categoria},
    ]
    
    for v_data in vehiculos_test:
        stmt = select(Vehiculo).where(Vehiculo.placa == v_data["placa"])
        result = session.execute(stmt)
        if not result.scalar_one_or_none():
            vehiculo = Vehiculo(**v_data)
            session.add(vehiculo)
            logger.info(f"  ✅ Vehículo: {v_data['placa']}")
    
    # Contenedores de prueba
    contenedores_test = [
        {"placa_tracto": "TRA-001", "placa_carreta": "CAR-001", "marca_contenedor": "CIMC"},
        {"placa_tracto": "TRA-002", "placa_carreta": "CAR-002", "marca_contenedor": "SINGAMAS"},
    ]
    
    for c_data in contenedores_test:
        stmt = select(Contenedor).where(
            Contenedor.placa_tracto == c_data["placa_tracto"],
            Contenedor.placa_carreta == c_data["placa_carreta"]
        )
        result = session.execute(stmt)
        if not result.scalar_one_or_none():
            contenedor = Contenedor(**c_data)
            session.add(contenedor)
            logger.info(f"  ✅ Contenedor: {c_data['placa_tracto']}/{c_data['placa_carreta']}")
    
    session.flush()


def main():
    """Ejecuta todos los seeds"""
    logger.info("🌞 Iniciando seed de SUNSHINE CONTROL...")
    
    init_sync_db()
    
    session = get_sync_session()
    try:
        seed_catalogos(session)
        seed_admin_user(session)
        seed_test_data(session)
        
        session.commit()
        logger.info("✅ Seed completado exitosamente")
        
    except Exception as e:
        session.rollback()
        logger.error(f"❌ Error en seed: {e}")
        raise
    finally:
        session.close()
        close_sync_db()


if __name__ == "__main__":
    main()