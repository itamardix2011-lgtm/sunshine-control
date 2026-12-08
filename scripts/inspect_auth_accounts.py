"""Inspección de solo lectura de cuentas y verificación local de contraseñas conocidas."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import create_engine, text
from config import settings
from core.security import verify_password

KNOWN = {
    "ADMIN001": "SunshineAdmin2024!",
    "OPER001": "Operador123!",
    "CHOPE001": "Chofer123!",
    "CHOPE002": "Chofer123!",
    "CHOPE003": "Chofer123!",
}


def main() -> None:
    engine = create_engine(settings.database_url_sync)
    with engine.connect() as conn:
        for table in ("usuarios", "tokens_recuperacion"):
            exists = conn.execute(
                text("SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema='public' AND table_name=:table)"),
                {"table": table},
            ).scalar()
            print(f"TABLA {table}: {'existe' if exists else 'ausente'}")
            if exists:
                columns = [row[0] for row in conn.execute(
                    text("SELECT column_name FROM information_schema.columns WHERE table_schema='public' AND table_name=:table ORDER BY ordinal_position"),
                    {"table": table},
                ).fetchall()]
                print("COLUMNAS:", ", ".join(columns))

        print("\nCHOFERES:")
        rows = conn.execute(text("SELECT id_chofer, brevete, activo, password_hash FROM choferes ORDER BY id_chofer")).fetchall()
        for row in rows:
            password_hash = row[3] or ""
            known = KNOWN.get(row[1])
            verification = "sin password conocida"
            if known:
                try:
                    verification = str(verify_password(known, password_hash))
                except Exception as exc:
                    verification = f"ERROR {type(exc).__name__}"
            print(f"{row[1]}: activo={row[2]}, hash={password_hash[:7]}... ({len(password_hash)} chars), verify={verification}")

        if conn.execute(text("SELECT EXISTS (SELECT 1 FROM information_schema.tables WHERE table_schema='public' AND table_name='usuarios')")).scalar():
            print("\nUSUARIOS:")
            rows = conn.execute(text("SELECT username, email, rol, activo FROM usuarios ORDER BY id_usuario")).fetchall()
            for row in rows:
                print(f"{row[0]}: email={row[1]}, rol={row[2]}, activo={row[3]}")
    engine.dispose()


if __name__ == "__main__":
    main()
