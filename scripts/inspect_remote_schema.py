"""Inspección de solo lectura del esquema configurado en DATABASE_URL."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from config import settings

TABLES = [
    "tipos_vehiculo", "categorias_vehiculo", "navieras", "tipos_nave",
    "choferes", "vehiculos", "ingresos_vehiculo", "salidas_vehiculo",
    "fotos_ingreso_vehiculo", "contenedores", "ingresos_contenedor",
    "salidas_contenedor", "precintos", "guias_remision", "visitantes",
    "visitas", "autorizaciones_visita", "estado_patio_vehiculo",
    "historial_patio_vehiculo", "estado_patio_contenedor",
    "historial_patio_contenedor", "auditoria_log",
]


def main() -> None:
    engine = create_engine(settings.database_url_sync)
    with engine.connect() as conn:
        print("COLUMNAS DE AUDITORIA FALTANTES:")
        missing_count = 0
        for table in TABLES:
            exists = conn.execute(
                text("SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema='public' AND table_name=:table)"),
                {"table": table},
            ).scalar()
            if not exists:
                print(f"[TABLA AUSENTE] {table}")
                missing_count += 1
                continue
            columns = {
                row[0]
                for row in conn.execute(
                    text("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name=:table AND column_name IN ('creado_en','actualizado_en')"),
                    {"table": table},
                ).fetchall()
            }
            missing = {"creado_en", "actualizado_en"} - columns
            if missing:
                print(f"{table}: falta {', '.join(sorted(missing))}")
                missing_count += 1
        if not missing_count:
            print("Ninguna")

        alembic_table = conn.execute(
            text("SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema='public' AND table_name='alembic_version')")
        ).scalar()
        if alembic_table:
            print("ALEMBIC_VERSION:", conn.execute(text("SELECT version_num FROM alembic_version")).scalar())
        else:
            print("ALEMBIC_VERSION: tabla ausente")
    engine.dispose()


if __name__ == "__main__":
    main()
