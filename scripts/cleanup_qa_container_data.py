"""Elimina solo los datos temporales usados en la validación QATEST."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from sqlalchemy import create_engine, text
from config import settings

CODES = ("QATEST1234567", "QATEST7654321", "QATEST9999999")

engine = create_engine(settings.database_url_sync)
with engine.begin() as conn:
    deleted = conn.execute(
        text("DELETE FROM registros_contenedores WHERE codigo_contenedor = ANY(:codes)"),
        {"codes": list(CODES)},
    )
    print("Movimientos QA eliminados:", deleted.rowcount)

    deleted = conn.execute(
        text("DELETE FROM contenedores_carga WHERE codigo = ANY(:codes)"),
        {"codes": list(CODES)},
    )
    print("Contenedores QA eliminados:", deleted.rowcount)

    deleted = conn.execute(text("DELETE FROM contenedores WHERE placa_tracto = 'T9T898'"))
    print("Unidades QA eliminadas:", deleted.rowcount)

    deleted = conn.execute(text("DELETE FROM choferes WHERE brevete LIKE 'QATEST%'"))
    print("Choferes QA eliminados:", deleted.rowcount)

    deleted = conn.execute(text("DELETE FROM usuarios WHERE username = 'qa_contenedor_2026'"))
    print("Cuentas QA eliminadas:", deleted.rowcount)
engine.dispose()
