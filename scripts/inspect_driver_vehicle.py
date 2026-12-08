"""Muestra choferes con datos completos de unidad para validar autocompletado."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from sqlalchemy import create_engine, text
from config import settings

engine = create_engine(settings.database_url_sync)
with engine.connect() as conn:
    rows = conn.execute(text("""
        SELECT id_chofer, conductor, brevete, placa_tracto, placa_carreta, marca, empresa_transportista
        FROM registros_contenedores
        WHERE id_chofer IS NOT NULL
          AND placa_tracto IS NOT NULL
          AND placa_carreta IS NOT NULL
          AND marca IS NOT NULL
          AND empresa_transportista IS NOT NULL
        ORDER BY fecha DESC, id_registro DESC
        LIMIT 5
    """)).fetchall()
    for row in rows:
        print(dict(row._mapping))
engine.dispose()
