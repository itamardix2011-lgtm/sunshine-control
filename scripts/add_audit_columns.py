#!/usr/bin/env python
"""
Script para agregar columnas de auditoría (creado_en, actualizado_en) 
a las tablas existentes que no las tienen.
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text
from config import settings

async def add_audit_columns():
    engine = create_async_engine(settings.database_url_async)
    
    # Lista de tablas que necesitan las columnas de auditoría
    tables = [
        "tipos_vehiculo",
        "categorias_vehiculo", 
        "navieras",
        "tipos_nave",
        "choferes",
        "vehiculos",
        "ingresos_vehiculo",
        "salidas_vehiculo",
        "fotos_ingreso_vehiculo",
        "contenedores",
        "ingresos_contenedor",
        "salidas_contenedor",
        "precintos",
        "guias_remision",
        "visitantes",
        "visitas",
        "autorizaciones_visita",
        "estado_patio_vehiculo",
        "historial_patio_vehiculo",
        "estado_patio_contenedor",
        "historial_patio_contenedor",
        "auditoria_log",
    ]
    
    async with engine.begin() as conn:
        for table in tables:
            # Verificar si la tabla existe
            result = await conn.execute(text(f"""
                SELECT EXISTS (
                    SELECT FROM information_schema.tables 
                    WHERE table_name = '{table}'
                )
            """))
            exists = result.scalar()
            
            if not exists:
                print(f"[SKIP] Tabla {table} no existe, saltando...")
                continue
            
            # Verificar si ya tiene las columnas
            result = await conn.execute(text(f"""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = '{table}' 
                AND column_name IN ('creado_en', 'actualizado_en')
            """))
            existing = [row[0] for row in result.fetchall()]
            
            if 'creado_en' in existing and 'actualizado_en' in existing:
                print(f"[OK] {table}: ya tiene columnas de auditoría")
                continue
            
            # Agregar columnas faltantes
            print(f"[FIX] {table}: agregando columnas de auditoría...")
            
            if 'creado_en' not in existing:
                await conn.execute(text(f"""
                    ALTER TABLE {table} 
                    ADD COLUMN creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
                """))
                print(f"   + creado_en")
            
            if 'actualizado_en' not in existing:
                await conn.execute(text(f"""
                    ALTER TABLE {table} 
                    ADD COLUMN actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()
                """))
                print(f"   + actualizado_en")
            
            print(f"[OK] {table}: completado")
    
    await engine.dispose()
    print("\n[SUCCESS] Migración de columnas de auditoría completada")

if __name__ == "__main__":
    asyncio.run(add_audit_columns())