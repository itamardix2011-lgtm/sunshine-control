"""Agrega columnas de auditoría faltantes sin eliminar datos (idempotente)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from config import settings

TABLES = [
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


def main() -> None:
    engine = create_engine(settings.database_url_sync)
    with engine.begin() as conn:
        for table in TABLES:
            exists = conn.execute(
                text("SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema='public' AND table_name=:table)"),
                {"table": table},
            ).scalar()
            if not exists:
                print(f"[SKIP] {table}: tabla ausente")
                continue

            conn.execute(text(f'ALTER TABLE "{table}" ADD COLUMN IF NOT EXISTS creado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()'))
            conn.execute(text(f'ALTER TABLE "{table}" ADD COLUMN IF NOT EXISTS actualizado_en TIMESTAMPTZ NOT NULL DEFAULT NOW()'))
            print(f"[OK] {table}")
    engine.dispose()
    print("Migracion de columnas de auditoria completada")


if __name__ == "__main__":
    main()
