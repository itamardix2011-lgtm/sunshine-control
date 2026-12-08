"""Cuentas de acceso del sistema, independientes de los registros de choferes."""
from datetime import datetime
from typing import Optional

from sqlalchemy import BigInteger, Boolean, CheckConstraint, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, BaseModelMixin


class UsuarioSistema(Base, BaseModelMixin):
    __tablename__ = "usuarios"

    id_usuario: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    nombre_completo: Mapped[str] = mapped_column(String(160), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    rol: Mapped[str] = mapped_column(String(20), nullable=False, default="vigilancia")
    activo: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    tokens_recuperacion: Mapped[list["TokenRecuperacion"]] = relationship(
        back_populates="usuario", cascade="all, delete-orphan", lazy="selectin"
    )

    __table_args__ = (
        CheckConstraint(
            "rol IN ('operador', 'vigilancia')",
            name="rol"
        ),
    )

    @property
    def id_chofer(self) -> None:
        """Compatibilidad con campos históricos opcionales ligados a choferes."""
        return None

    @property
    def brevete(self) -> str:
        return self.username

    @property
    def roles(self) -> list[str]:
        return [self.rol]


class TokenRecuperacion(Base, BaseModelMixin):
    __tablename__ = "tokens_recuperacion"

    id_token: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    id_usuario: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("usuarios.id_usuario", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expira_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    usado_en: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    usuario: Mapped[UsuarioSistema] = relationship(back_populates="tokens_recuperacion")

    __table_args__ = (
        Index("ix_tokens_recuperacion_usuario_expira", "id_usuario", "expira_en"),
    )
