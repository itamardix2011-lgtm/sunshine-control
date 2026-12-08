"""
Base y mixins comunes para modelos SQLAlchemy 2.0
"""
from datetime import datetime
from typing import Any, ClassVar
from sqlalchemy import DateTime, func, MetaData
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, declared_attr

# Convención de nombres para constraints (coincide con PostgreSQL)
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}

class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)
    
    # Para que las tablas hereden automáticamente el schema si se usa
    @declared_attr.directive
    def __tablename__(cls) -> str:
        return cls.__name__.lower()


class BaseModelMixin:
    """Mixin con campos de auditoría básicos"""
    
    # Campos de timestamp con zona horaria (TIMESTAMPTZ)
    creado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        comment="Fecha de creación del registro"
    )
    actualizado_en: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        comment="Fecha de última actualización"
    )
    
    # Método helper para convertir a dict (útil para Pydantic/logging)
    def to_dict(self, exclude: set[str] | None = None) -> dict[str, Any]:
        exclude = exclude or set()
        return {
            c.key: getattr(self, c.key)
            for c in self.__table__.columns
            if c.key not in exclude
        }
    
    def __repr__(self) -> str:
        attrs = ", ".join(
            f"{c.key}={getattr(self, c.key)!r}"
            for c in self.__table__.columns
            if c.primary_key
        )
        return f"<{self.__class__.__name__}({attrs})>"