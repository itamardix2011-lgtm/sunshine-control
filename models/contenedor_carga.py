"""Catálogo de códigos de contenedor de carga."""
from sqlalchemy import Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base, BaseModelMixin


class ContenedorCarga(Base, BaseModelMixin):
    __tablename__ = "contenedores_carga"

    id_contenedor_carga: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    codigo: Mapped[str] = mapped_column(String(30), nullable=False)

    __table_args__ = (
        UniqueConstraint("codigo", name="uq_contenedores_carga_codigo"),
        Index("ix_contenedores_carga_codigo", "codigo"),
    )
