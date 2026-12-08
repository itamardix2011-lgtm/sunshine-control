"""
Movimientos de vehículos: ingresos, salidas, fotos
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import Enum as SQLEnum, String, Text, ForeignKey, UniqueConstraint, Index, CheckConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, BaseModelMixin
from models.enums import EstadoVisita, TipoMimeFoto
from models.personas_vehiculos import Vehiculo, Chofer


class IngresoVehiculo(Base, BaseModelMixin):
    __tablename__ = "ingresos_vehiculo"
    
    id_ingreso: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_vehiculo: Mapped[int] = mapped_column(
        ForeignKey("vehiculos.id_vehiculo", ondelete="RESTRICT"),
        nullable=False
    )
    id_chofer: Mapped[int] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="RESTRICT"),
        nullable=False
    )
    ingresado_en: Mapped[datetime] = mapped_column(
        nullable=False,
        comment="Timestamp con zona horaria del ingreso"
    )
    procedencia: Mapped[str] = mapped_column(
        String(160),
        nullable=False,
        comment="Lugar de procedencia"
    )
    observacion_condicion: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Observación de condición del vehículo (requerida para fotos PLANTA)"
    )
    estado: Mapped[EstadoVisita] = mapped_column(
        SQLEnum(EstadoVisita, native_enum=False, length=10),
        default=EstadoVisita.DENTRO,
        nullable=False,
        comment="Estado: DENTRO o SALIO"
    )
    
    # Relaciones
    vehiculo: Mapped[Vehiculo] = relationship(back_populates="ingresos", lazy="selectin")
    chofer: Mapped[Chofer] = relationship(
        back_populates="ingresos_vehiculo", lazy="selectin", foreign_keys=[id_chofer]
    )
    salida: Mapped[Optional["SalidaVehiculo"]] = relationship(
        back_populates="ingreso", lazy="selectin", uselist=False
    )
    fotos: Mapped[list["FotoIngresoVehiculo"]] = relationship(
        back_populates="ingreso", lazy="selectin", cascade="all, delete-orphan"
    )
    estado_patio: Mapped[Optional["EstadoPatioVehiculo"]] = relationship(
        back_populates="ingreso", lazy="selectin", uselist=False, cascade="all, delete-orphan"
    )
    
    # Constraints y índices
    __table_args__ = (
        CheckConstraint(
            "estado IN ('DENTRO', 'SALIO')",
            name="ck_ingreso_vehiculo_estado"
        ),
        CheckConstraint(
            "btrim(procedencia) <> ''",
            name="ck_ingreso_vehiculo_procedencia"
        ),
        # Índice parcial: una sola visita abierta por vehículo
        Index(
            "uq_ingreso_vehiculo_abierto",
            "id_vehiculo",
            unique=True,
            postgresql_where=estado == EstadoVisita.DENTRO
        ),
        Index("ix_ingresos_vehiculo_vehiculo", "id_vehiculo"),
        Index("ix_ingresos_vehiculo_chofer", "id_chofer"),
        Index("ix_ingresos_vehiculo_fecha", "ingresado_en"),
    )
    
    @property
    def esta_dentro(self) -> bool:
        return self.estado == EstadoVisita.DENTRO
    
    def __repr__(self) -> str:
        return f"<IngresoVehiculo(id={self.id_ingreso}, vehiculo_id={self.id_vehiculo}, estado={self.estado.value})>"


class SalidaVehiculo(Base, BaseModelMixin):
    __tablename__ = "salidas_vehiculo"
    
    id_salida: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_ingreso: Mapped[int] = mapped_column(
        ForeignKey("ingresos_vehiculo.id_ingreso", ondelete="RESTRICT"),
        unique=True,
        nullable=False
    )
    id_chofer: Mapped[int] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="RESTRICT"),
        nullable=False
    )
    salido_en: Mapped[datetime] = mapped_column(
        nullable=False,
        comment="Timestamp con zona horaria de la salida"
    )
    destino: Mapped[str] = mapped_column(
        String(160),
        nullable=False,
        comment="Destino de la salida"
    )
    observacion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Relaciones
    ingreso: Mapped[IngresoVehiculo] = relationship(
        back_populates="salida", lazy="selectin"
    )
    chofer: Mapped[Chofer] = relationship(
        back_populates="salidas_vehiculo", lazy="selectin"
    )
    fotos: Mapped[list["FotoIngresoVehiculo"]] = relationship(
        back_populates="salida", lazy="selectin"
    )
    
    __table_args__ = (
        CheckConstraint(
            "btrim(destino) <> ''",
            name="ck_salida_vehiculo_destino"
        ),
        Index("ix_salidas_vehiculo_chofer", "id_chofer"),
        Index("ix_salidas_vehiculo_fecha", "salido_en"),
    )
    
    def __repr__(self) -> str:
        return f"<SalidaVehiculo(id={self.id_salida}, ingreso_id={self.id_ingreso}, salido_en={self.salido_en})>"


class FotoIngresoVehiculo(Base, BaseModelMixin):
    __tablename__ = "fotos_ingreso_vehiculo"
    
    id_foto: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_ingreso: Mapped[int] = mapped_column(
        ForeignKey("ingresos_vehiculo.id_ingreso", ondelete="RESTRICT"),
        nullable=False
    )
    id_salida: Mapped[Optional[int]] = mapped_column(
        ForeignKey("salidas_vehiculo.id_salida", ondelete="SET NULL"),
        nullable=True,
    )
    evento: Mapped[str] = mapped_column(String(10), nullable=False, default="INGRESO")
    ruta_archivo: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        comment="Ruta en almacenamiento (disco, S3, etc.)"
    )
    tipo_mime: Mapped[TipoMimeFoto] = mapped_column(
        String(30),
        nullable=False,
        comment="MIME type: image/jpeg, image/png, image/webp"
    )
    tamano_bytes: Mapped[int] = mapped_column(
        nullable=False,
        comment="Tamaño en bytes (max 10MB)"
    )
    hash_sha256: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        comment="Hash SHA-256 en hex (64 chars)"
    )
    tomada_en: Mapped[datetime] = mapped_column(
        server_default=func.now(),
        nullable=False,
        comment="Cuándo se tomó la foto"
    )
    registrada_por: Mapped[Optional[str]] = mapped_column(
        String(120),
        nullable=True,
        comment="Usuario/operador que registró la foto"
    )
    
    # Relaciones
    ingreso: Mapped[IngresoVehiculo] = relationship(back_populates="fotos", lazy="selectin")
    salida: Mapped[Optional[SalidaVehiculo]] = relationship(back_populates="fotos", lazy="selectin")
    
    __table_args__ = (
        CheckConstraint(
            "tipo_mime IN ('image/jpeg', 'image/png', 'image/webp')",
            name="ck_foto_tipo_mime"
        ),
        CheckConstraint(
            "tamano_bytes > 0 AND tamano_bytes <= 10485760",
            name="ck_foto_tamano"
        ),
        CheckConstraint(
            "btrim(ruta_archivo) <> ''",
            name="ck_foto_ruta"
        ),
        CheckConstraint(
            "hash_sha256 ~ '^[0-9a-f]{64}$'",
            name="ck_foto_hash"
        ),
        CheckConstraint(
            "evento IN ('INGRESO', 'SALIDA')",
            name="ck_foto_evento"
        ),
        CheckConstraint(
            "(evento = 'INGRESO' AND id_salida IS NULL) OR (evento = 'SALIDA' AND id_salida IS NOT NULL)",
            name="ck_foto_evento_salida"
        ),
        Index("ix_fotos_ingreso_vehiculo", "id_ingreso"),
    )
    
    def __repr__(self) -> str:
        return f"<FotoIngresoVehiculo(id={self.id_foto}, ingreso_id={self.id_ingreso}, mime={self.tipo_mime.value})>"


# Importación tardía para evitar circular
from models.patio import EstadoPatioVehiculo  # noqa: E402
