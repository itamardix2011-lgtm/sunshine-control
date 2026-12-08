#!/usr/bin/env python
"""Reset a local Sunshine account password without sending it over email."""
import asyncio
import getpass
import sys
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import or_, select

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from core.security import get_password_hash
from database import close_db, get_async_session_factory, init_db
from models.personas_vehiculos import Chofer
from models.usuarios import TokenRecuperacion, UsuarioSistema


async def reset_password(identifier: str, new_password: str) -> str:
    await init_db()
    try:
        session_factory = get_async_session_factory()
        async with session_factory() as session:
            normalized = identifier.strip()
            account = await session.scalar(
                select(UsuarioSistema).where(
                    or_(
                        UsuarioSistema.username.ilike(normalized),
                        UsuarioSistema.email.ilike(normalized),
                    )
                )
            )
            if account is None:
                account = await session.scalar(
                    select(Chofer).where(Chofer.brevete.ilike(normalized))
                )
            if account is None:
                raise ValueError("No se encontró una cuenta con ese usuario, correo o brevete.")
            if not account.activo:
                raise ValueError("La cuenta está inactiva. Un administrador debe habilitarla.")

            account.password_hash = get_password_hash(new_password)
            if isinstance(account, UsuarioSistema):
                tokens = await session.scalars(
                    select(TokenRecuperacion).where(
                        TokenRecuperacion.id_usuario == account.id_usuario,
                        TokenRecuperacion.usado_en.is_(None),
                    )
                )
                now = datetime.now(timezone.utc)
                for token in tokens:
                    token.usado_en = now
            await session.commit()
            return account.username if isinstance(account, UsuarioSistema) else account.brevete
    finally:
        await close_db()


def main() -> int:
    identifier = sys.argv[1].strip() if len(sys.argv) > 1 else input("Usuario, correo o brevete [ADMIN001]: ").strip() or "ADMIN001"
    password = getpass.getpass("Nueva contraseña (mínimo 12 caracteres): ")
    confirmation = getpass.getpass("Repite la nueva contraseña: ")
    if len(password) < 12:
        print("La contraseña debe tener al menos 12 caracteres.")
        return 1
    if password != confirmation:
        print("Las contraseñas no coinciden.")
        return 1

    try:
        updated_identifier = asyncio.run(reset_password(identifier, password))
    except Exception as error:
        print(f"No se pudo restablecer la contraseña: {error}")
        return 1

    print(f"Contraseña actualizada para {updated_identifier}. Ya puedes iniciar sesión.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
