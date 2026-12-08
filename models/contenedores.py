"""
Contenedores: contenedores, ingresos, salidas, precintos, guías de remisión
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import DateTime, Enum as SQLEnum, String, Text, ForeignKey, UniqueConstraint, Index, CheckConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, BaseModelMixin
from models.enums import EstadoVisita, TipoPrecinto
from models.catalogos import Naviera, TipoNave
from models.personas_vehiculos import Chofer


class Contenedor(Base, BaseModelMixin):
    __tablename__ = "contenedores"
    
    id_contenedor: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    placa_tracto: Mapped[str] = mapped_column(
        String(15),
        nullable=False,
        comment="Placa del tracto (cabezal) en mayúsculas"
    )
    placa_carreta: Mapped[str] = mapped_column(
        String(15),
        nullable=False,
        comment="Placa de la carreta (chasis) en mayúsculas"
    )
    marca_contenedor: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
        comment="Marca del contenedor"
    )
    
    # Relaciones
    ingresos: Mapped[list["IngresoContenedor"]] = relationship(
        back_populates="contenedor", lazy="selectin"
    )
    
    __table_args__ = (
        CheckConstraint(
            "placa_tracto = upper(btrim(placa_tracto)) AND placa_tracto <> ''",
            name="ck_contenedor_placa_tracto"
        ),
        CheckConstraint(
            "placa_carreta = upper(btrim(placa_carreta)) AND placa_carreta <> ''",
            name="ck_contenedor_placa_carreta"
        ),
        CheckConstraint(
            "btrim(marca_contenedor) <> ''",
            name="ck_contenedor_marca"
        ),
        UniqueConstraint(
            "placa_tracto", "placa_carreta",
            name="uq_contenedor_tracto_carreta"
        ),
    )
    
    @property
    def identificador_completo(self) -> str:
        return f"{self.placa_tracto} / {self.placa_carreta}"
    
    def __repr__(self) -> str:
        return f"<Contenedor(id={self.id_contenedor}, tracto={self.placa_tracto}, carreta={self.placa_carreta})>"


class IngresoContenedor(Base, BaseModelMixin):
    __tablename__ = "ingresos_contenedor"
    
    id_ingreso: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_contenedor: Mapped[int] = mapped_column(
        ForeignKey("contenedores.id_contenedor", ondelete="RESTRICT"),
        nullable=False
    )
    id_chofer: Mapped[int] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="RESTRICT"),
        nullable=False
    )
    ingresado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    observacion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    estado: Mapped[EstadoVisita] = mapped_column(
        SQLEnum(EstadoVisita, native_enum=False, length=10),
        default=EstadoVisita.DENTRO,
        nullable=False
    )
    
    # Relaciones
    contenedor: Mapped[Contenedor] = relationship(back_populates="ingresos", lazy="selectin")
    chofer: Mapped[Chofer] = relationship(
        back_populates="ingresos_contenedor", lazy="selectin"
    )
    salida: Mapped[Optional["SalidaContenedor"]] = relationship(
        back_populates="ingreso", lazy="selectin", uselist=False
    )
    estado_patio: Mapped[Optional["EstadoPatioContenedor"]] = relationship(
        back_populates="ingreso", lazy="selectin", uselist=False, cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        CheckConstraint(
            "estado IN ('DENTRO', 'SALIO')",
            name="ck_ingreso_contenedor_estado"
        ),
        # Índice parcial: una sola visita abierta por contenedor
        Index(
            "uq_ingreso_contenedor_abierto",
            "id_contenedor",
            unique=True,
            postgresql_where=estado == EstadoVisita.DENTRO
        ),
        Index("ix_ingresos_contenedor_contenedor", "id_contenedor"),
        Index("ix_ingresos_contenedor_chofer", "id_chofer"),
        Index("ix_ingresos_contenedor_fecha", "ingresado_en"),
    )
    
    @property
    def esta_dentro(self) -> bool:
        return self.estado == EstadoVisita.DENTRO
    
    def __repr__(self) -> str:
        return f"<IngresoContenedor(id={self.id_ingreso}, contenedor_id={self.id_contenedor}, estado={self.estado.value})>"


class SalidaContenedor(Base, BaseModelMixin):
    __tablename__ = "salidas_contenedor"
    
    id_salida: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_ingreso: Mapped[int] = mapped_column(
        ForeignKey("ingresos_contenedor.id_ingreso", ondelete="RESTRICT"),
        unique=True,
        nullable=False
    )
    salido_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    tipo_producto: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
        comment="Tipo de producto transportado"
    )
    destino: Mapped[str] = mapped_column(
        String(160),
        nullable=False
    )
    observacion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    id_naviera: Mapped[Optional[int]] = mapped_column(
        ForeignKey("navieras.id_naviera", ondelete="RESTRICT"),
        nullable=True
    )
    id_tipo_nave: Mapped[Optional[int]] = mapped_column(
        ForeignKey("tipos_nave.id_tipo_nave", ondelete="RESTRICT"),
        nullable=True
    )
    
    # Relaciones
    ingreso: Mapped[IngresoContenedor] = relationship(
        back_populates="salida", lazy="selectin"
    )
    naviera: Mapped[Optional[Naviera]] = relationship(
        back_populates="salidas_contenedor", lazy="selectin"
    )
    tipo_nave: Mapped[Optional[TipoNave]] = relationship(
        back_populates="salidas_contenedor", lazy="selectin"
    )
    precintos: Mapped[list["Precinto"]] = relationship(
        back_populates="salida", lazy="selectin", cascade="all, delete-orphan"
    )
    guias_remision: Mapped[list["GuiaRemision"]] = relationship(
        back_populates="salida", lazy="selectin", cascade="all, delete-orphan"
    )
    
    __table_args__ = (
        CheckConstraint(
            "btrim(tipo_producto) <> ''",
            name="ck_salida_contenedor_producto"
        ),
        CheckConstraint(
            "btrim(destino) <> ''",
            name="ck_salida_contenedor_destino"
        ),
        Index("ix_salidas_contenedor_fecha", "salido_en"),
        Index("ix_salidas_contenedor_destino", "destino"),
        Index("ix_salidas_contenedor_producto", "tipo_producto"),
        Index("ix_salidas_contenedor_naviera", "id_naviera"),
        Index("ix_salidas_contenedor_tipo_nave", "id_tipo_nave"),
    )
    
    def __repr__(self) -> str:
        return f"<SalidaContenedor(id={self.id_salida}, ingreso_id={self.id_ingreso}, producto={self.tipo_producto})>"


class Precinto(Base, BaseModelMixin):
    __tablename__ = "precintos"
    
    id_precinto: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_salida: Mapped[int] = mapped_column(
        ForeignKey("salidas_contenedor.id_salida", ondelete="CASCADE"),
        nullable=False
    )
    tipo: Mapped[TipoPrecinto] = mapped_column(
        String(20),
        nullable=False,
        comment="SUNSHINE, APHIS, SENASA"
    )
    codigo: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
        comment="Código del precinto"
    )
    
    # Relaciones
    salida: Mapped[SalidaContenedor] = relationship(back_populates="precintos", lazy="selectin")
    
    __table_args__ = (
        CheckConstraint(
            "tipo IN ('SUNSHINE', 'APHIS', 'SENASA')",
            name="ck_precinto_tipo"
        ),
        CheckConstraint(
            "btrim(codigo) <> ''",
            name="ck_precinto_codigo"
        ),
        UniqueConstraint(
            "id_salida", "tipo", "codigo",
            name="uq_precinto_salida_tipo_codigo"
        ),
        Index("ix_precintos_salida", "id_salida"),
    )
    
    def __repr__(self) -> str:
        return f"<Precinto(id={self.id_precinto}, salida_id={self.id_salida}, tipo={self.tipo.value}, codigo={self.codigo})>"


class GuiaRemision(Base, BaseModelMixin):
    __tablename__ = "guias_remision"
    
    id_guia: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_salida: Mapped[int] = mapped_column(
        ForeignKey("salidas_contenedor.id_salida", ondelete="CASCADE"),
        nullable=False
    )
    numero: Mapped[str] = mapped_column(
        String(40),
        unique=True,
        nullable=False,
        comment="Número de guía de remisión (único en el sistema)"
    )
    
    # Relaciones
    salida: Mapped[SalidaContenedor] = relationship(back_populates="guias_remision", lazy="selectin")
    
    __table_args__ = (
        CheckConstraint(
            "btrim(numero) <> ''",
            name="ck_guia_numero"
        ),
        Index("ix_guias_salida", "id_salida"),
    )
    
    def __repr__(self) -> str:
        return f"<GuiaRemision(id={self.id_guia}, salida_id={self.id_salida}, numero={self.numero})>"


# Importación tardía para evitar circular
from models.patio import EstadoPatioContenedor  # noqa: E402