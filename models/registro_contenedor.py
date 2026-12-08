"""Registro operativo de contenedores con el formato usado en portería."""
from datetime import date, time
from typing import Optional

from sqlalchemy import CheckConstraint, Date, ForeignKey, Index, Integer, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column

from models.base import Base, BaseModelMixin


class RegistroContenedor(Base, BaseModelMixin):
    __tablename__ = "registros_contenedores"

    id_registro: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    id_contenedor: Mapped[Optional[int]] = mapped_column(
        ForeignKey("contenedores.id_contenedor", ondelete="SET NULL"), nullable=True
    )
    id_chofer: Mapped[Optional[int]] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="SET NULL"), nullable=True
    )
    fecha: Mapped[date] = mapped_column(Date, nullable=False)
    # Optional for historical imports where the source spreadsheet did not record it.
    codigo_contenedor: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    hora_ingreso: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    hora_salida: Mapped[Optional[time]] = mapped_column(Time, nullable=True)
    motivo: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    conductor: Mapped[Optional[str]] = mapped_column(String(240), nullable=True)
    brevete: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    placa_tracto: Mapped[Optional[str]] = mapped_column(String(15), nullable=True)
    placa_carreta: Mapped[Optional[str]] = mapped_column(String(15), nullable=True)
    marca: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    empresa_transportista: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    guia_transportista: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    guia_sunshine: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    nave: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    precinto_sunshine: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    precinto_senasa: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    precinto_aphis: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    contenido: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    destino: Mapped[Optional[str]] = mapped_column(String(160), nullable=True)
    observacion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    estado: Mapped[str] = mapped_column(String(12), nullable=False, default="PATIO")
    nota_estado: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)

    __table_args__ = (
        CheckConstraint(
            "estado IN ('PATIO', 'DESPACHADO', 'RETENIDO')",
            name="estado_registro_contenedor",
        ),
        Index("ix_registros_contenedores_fecha", "fecha"),
        Index("ix_registros_contenedores_codigo", "codigo_contenedor"),
        Index("ix_registros_contenedores_estado_fecha", "estado", "fecha"),
        Index("ix_registros_contenedores_placa_tracto", "placa_tracto"),
        Index("ix_registros_contenedores_placa_carreta", "placa_carreta"),
    )
