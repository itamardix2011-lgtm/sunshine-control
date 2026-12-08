#!/usr/bin/env python
"""
Script de verificación: importa todos los modelos y verifica que no hay errores
"""
import sys
from pathlib import Path

# Asegurar que el paquete models sea importable
sys.path.insert(0, str(Path(__file__).parent.parent))

def verify_imports():
    print("[VERIFY] Verificando importaciones...")
    
    # Base y enums
    from models.base import Base, BaseModelMixin
    from models.enums import (
        EstadoVisita, TipoMimeFoto, TipoPrecinto,
        TipoVehiculoNombre, CategoriaVehiculoNombre, TipoNaveNombre
    )
    print("  [OK] base, enums")
    
    # Catálogos
    from models.catalogos import TipoVehiculo, CategoriaVehiculo, Naviera, TipoNave
    print("  [OK] catalogos")
    
    # Personas y vehículos
    from models.personas_vehiculos import Chofer, Vehiculo
    print("  [OK] personas_vehiculos")
    
    # Movimientos vehículo
    from models.movimientos_vehiculo import (
        IngresoVehiculo, SalidaVehiculo, FotoIngresoVehiculo
    )
    print("  [OK] movimientos_vehiculo")
    
    # Contenedores
    from models.contenedores import (
        Contenedor, IngresoContenedor, SalidaContenedor,
        Precinto, GuiaRemision
    )
    print("  [OK] contenedores")
    
    # Paquete completo
    import models
    print(f"  [OK] models.__all__ ({len(models.__all__)} exports)")
    
    # Schemas
    import schemas
    print(f"  [OK] schemas.__all__ ({len(schemas.__all__)} exports)")
    
    # Database
    from database import init_db, close_db, get_async_session, init_sync_db
    from config import settings
    print("  [OK] database, config")
    
    print("\n[OK] Todas las importaciones OK")

def verify_table_metadata():
    print("\n[VERIFY] Verificando metadatos de tablas...")
    from models.base import Base
    
    tables = Base.metadata.sorted_tables
    print(f"  Tablas definidas: {len(tables)}")
    for table in tables:
        pk_cols = [c.name for c in table.primary_key.columns]
        fk_count = len(table.foreign_keys)
        idx_count = len(table.indexes)
        print(f"    • {table.name}: PK={pk_cols}, FKs={fk_count}, Índices={idx_count}")
    
    # Verificar orden de dependencia (para CREATE/DROP)
    print(f"\n  Orden de creación (sorted_tables):")
    for i, table in enumerate(tables, 1):
        print(f"    {i:2d}. {table.name}")

def verify_relationships():
    print("\n[VERIFY] Verificando relaciones...")
    from models import (
        Chofer, Vehiculo, IngresoVehiculo, SalidaVehiculo, FotoIngresoVehiculo,
        Contenedor, IngresoContenedor, SalidaContenedor, Precinto, GuiaRemision,
        TipoVehiculo, CategoriaVehiculo, Naviera, TipoNave
    )
    from sqlalchemy.orm import class_mapper
    
    models_to_check = [
        Chofer, Vehiculo, IngresoVehiculo, SalidaVehiculo, FotoIngresoVehiculo,
        Contenedor, IngresoContenedor, SalidaContenedor, Precinto, GuiaRemision,
        TipoVehiculo, CategoriaVehiculo, Naviera, TipoNave
    ]
    
    for model in models_to_check:
        mapper = class_mapper(model)
        relationships = list(mapper.relationships.keys())
        print(f"  • {model.__name__}: {relationships}")

def verify_enums():
    print("\n[VERIFY] Verificando enums...")
    from models.enums import (
        EstadoVisita, TipoMimeFoto, TipoPrecinto,
        TipoVehiculoNombre, CategoriaVehiculoNombre, TipoNaveNombre
    )
    
    for enum_cls in [EstadoVisita, TipoMimeFoto, TipoPrecinto, 
                      TipoVehiculoNombre, CategoriaVehiculoNombre, TipoNaveNombre]:
        values = [e.value for e in enum_cls]
        print(f"  • {enum_cls.__name__}: {values}")

if __name__ == "__main__":
    try:
        verify_imports()
        verify_table_metadata()
        verify_relationships()
        verify_enums()
        print("\n[SUCCESS] VERIFICACIÓN COMPLETA - Todo OK")
        sys.exit(0)
    except Exception as e:
        print(f"\n[ERROR] {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)