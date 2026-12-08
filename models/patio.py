"""
Modelos de Estados de Patio - Tracking operacional de vehículos/contenedores en playa
"""
import enum
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, ForeignKey, Index, Enum as SQLEnum, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, BaseModelMixin
from models.personas_vehiculos import Chofer
# Usar strings para evitar imports circulares
# from models.contenedores import Contenedor, IngresoContenedor
# from models.movimientos_vehiculo import IngresoVehiculo
# from models.personas_vehiculos import Vehiculo


class EstadoPatio(str, enum.Enum):
    """Estados operacionales en patio/playa"""
    EN_PATIO = "EN_PATIO"           # Recién ingresado, en zona de espera
    EN_OBSERVACION = "EN_OBSERVACION"  # Inspección calidad, SENASA, aduanas
    RETENIDO = "RETENIDO"           # Bloqueado (docs, peso, sanción, etc.)
    EN_CARGA = "EN_CARGA"           # Cargando/descargando
    DESPACHADO = "DESPACHADO"       # Listo para salir, autorizado
    EN_TRANSITO = "EN_TRANSITO"     # Movimiento interno


class MotivoRetencion(str, enum.Enum):
    """Motivos estandarizados para retención"""
    DOCUMENTACION_INCOMPLETA = "DOCUMENTACION_INCOMPLETA"
    PESO_FUERA_RANGO = "PESO_FUERA_RANGO"
    CALIDAD_NO_CUMPLE = "CALIDAD_NO_CUMPLE"
    SENASA_OBSERVACION = "SENASA_OBSERVACION"
    ADUANA_REVISION = "ADUANA_REVISION"
    FALTA_AUTORIZACION = "FALTA_AUTORIZACION"
    VEHICULO_DEFECTUOSO = "VEHICULO_DEFECTUOSO"
    OTRO = "OTRO"


class TipoMovimientoPatio(str, enum.Enum):
    """Tipos de movimiento entre estados"""
    INGRESO = "INGRESO"                    # Llegada a patio
    CAMBIO_ESTADO = "CAMBIO_ESTADO"        # Cambio manual de estado
    INICIO_INSPECCION = "INICIO_INSPECCION" # Inicio observación
    FIN_INSPECCION = "FIN_INSPECCION"      # Fin observación
    RETENCION = "RETENCION"                # Puesta en retención
    LIBERACION = "LIBERACION"              # Liberación de retención
    INICIO_CARGA = "INICIO_CARGA"          # Inicio carga/descarga
    FIN_CARGA = "FIN_CARGA"                # Fin carga/descarga
    DESPACHO = "DESPACHO"                  # Autorización salida
    TRASLADO = "TRASLADO"                  # Movimiento interno
    SALIDA = "SALIDA"                      # Salida del predio


class EstadoPatioVehiculo(Base, BaseModelMixin):
    """
    Estado actual del vehículo en patio.
    Uno por cada ingreso de vehículo (1:1 con IngresoVehiculo).
    """
    __tablename__ = "estado_patio_vehiculo"
    
    id_estado: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Vinculación directa con ingreso (1:1)
    id_ingreso: Mapped[int] = mapped_column(
        ForeignKey("ingresos_vehiculo.id_ingreso", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    
    # Estado actual
    estado: Mapped[EstadoPatio] = mapped_column(
        SQLEnum(EstadoPatio),
        nullable=False,
        default=EstadoPatio.EN_PATIO
    )
    
    # Ubicación en patio
    zona: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, comment="Zona A, B, C, Muelles, etc.")
    posicion: Mapped[Optional[str]] = mapped_column(String(50), nullable=True, comment="Posición exacta: Fila 3, Pos 12")
    
    # Detalles según estado
    motivo_retencion: Mapped[Optional[MotivoRetencion]] = mapped_column(
        SQLEnum(MotivoRetencion), nullable=True
    )
    detalle_retencion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Inspector/operador que registró
    registrado_por_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="SET NULL"),
        nullable=True
    )
    
    # Fechas de cambios de estado
    fecha_estado_actual: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.now
    )
    fecha_ingreso_patio: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.now
    )
    fecha_despacho: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    fecha_salida_patio: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Observaciones
    observaciones: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Relaciones (usar strings para evitar imports circulares)
    ingreso: Mapped["IngresoVehiculo"] = relationship(back_populates="estado_patio", lazy="selectin")
    registrado_por: Mapped[Optional[Chofer]] = relationship(lazy="selectin")
    historial: Mapped[list["HistorialPatioVehiculo"]] = relationship(back_populates="estado_patio", lazy="selectin")
    
    # Índices
    __table_args__ = (
        Index("ix_estado_patio_vehiculo_estado", "estado"),
        Index("ix_estado_patio_vehiculo_zona", "zona"),
        Index("ix_estado_patio_vehiculo_fecha", "fecha_estado_actual"),
    )
    
    def __repr__(self) -> str:
        return f"<EstadoPatioVehiculo(ingreso={self.id_ingreso}, estado={self.estado.value}, zona={self.zona})>"


class HistorialPatioVehiculo(Base, BaseModelMixin):
    """
    Historial inmutable de todos los cambios de estado en patio.
    Auditoría completa de movimientos.
    """
    __tablename__ = "historial_patio_vehiculo"
    
    id_historial: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    id_estado_patio: Mapped[int] = mapped_column(
        ForeignKey("estado_patio_vehiculo.id_estado", ondelete="CASCADE"),
        nullable=False
    )
    
    # Qué pasó
    tipo_movimiento: Mapped[TipoMovimientoPatio] = mapped_column(
        SQLEnum(TipoMovimientoPatio), nullable=False
    )
    estado_anterior: Mapped[Optional[EstadoPatio]] = mapped_column(SQLEnum(EstadoPatio), nullable=True)
    estado_nuevo: Mapped[EstadoPatio] = mapped_column(SQLEnum(EstadoPatio), nullable=False)
    
    # Quién y cuándo
    realizado_por_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="SET NULL"),
        nullable=True
    )
    realizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.now)
    
    # Detalles
    motivo: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    observaciones: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    zona: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    posicion: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    # Metadatos (JSON)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True, comment="Datos extra: peso, temperatura, inspector, etc.")
    
    # Relaciones (strings para evitar imports circulares)
    estado_patio: Mapped["EstadoPatioVehiculo"] = relationship(back_populates="historial", lazy="selectin")
    realizado_por: Mapped[Optional[Chofer]] = relationship(lazy="selectin")
    
    # Índices
    __table_args__ = (
        Index("ix_historial_patio_vehiculo_fecha", "realizado_en"),
        Index("ix_historial_patio_vehiculo_tipo", "tipo_movimiento"),
    )
    
    def __repr__(self) -> str:
        return f"<HistorialPatioVehiculo({self.tipo_movimiento.value}: {self.estado_anterior} -> {self.estado_nuevo})>"


class EstadoPatioContenedor(Base, BaseModelMixin):
    """
    Estado actual del contenedor en patio.
    Uno por cada ingreso de contenedor (1:1 con IngresoContenedor).
    """
    __tablename__ = "estado_patio_contenedor"
    
    id_estado: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Vinculación directa con ingreso (1:1)
    id_ingreso: Mapped[int] = mapped_column(
        ForeignKey("ingresos_contenedor.id_ingreso", ondelete="CASCADE"),
        unique=True,
        nullable=False
    )
    
    # Estado actual
    estado: Mapped[EstadoPatio] = mapped_column(
        SQLEnum(EstadoPatio),
        nullable=False,
        default=EstadoPatio.EN_PATIO
    )
    
    # Ubicación
    zona: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    posicion: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    
    # Detalles retención
    motivo_retencion: Mapped[Optional[MotivoRetencion]] = mapped_column(
        SQLEnum(MotivoRetencion), nullable=True
    )
    detalle_retencion: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Precintos en patio (verificación)
    precintos_verificados: Mapped[bool] = mapped_column(nullable=False, default=False)
    precintos_intactos: Mapped[Optional[bool]] = mapped_column(nullable=True)
    
    # Temperatura (para reefers)
    temperatura_registro: Mapped[Optional[float]] = mapped_column(nullable=True, comment="°C al ingreso")
    temperatura_actual: Mapped[Optional[float]] = mapped_column(nullable=True)
    
    # Responsable
    registrado_por_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="SET NULL"),
        nullable=True
    )
    
    # Fechas
    fecha_estado_actual: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.now)
    fecha_ingreso_patio: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.now)
    fecha_despacho: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    fecha_salida_patio: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    observaciones: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Relaciones (strings para evitar imports circulares)
    ingreso: Mapped["IngresoContenedor"] = relationship(back_populates="estado_patio", lazy="selectin")
    registrado_por: Mapped[Optional[Chofer]] = relationship(lazy="selectin")
    historial: Mapped[list["HistorialPatioContenedor"]] = relationship(back_populates="estado_patio", lazy="selectin")
    
    __table_args__ = (
        Index("ix_estado_patio_contenedor_estado", "estado"),
        Index("ix_estado_patio_contenedor_zona", "zona"),
        Index("ix_estado_patio_contenedor_temp", "temperatura_actual"),
    )
    
    def __repr__(self) -> str:
        return f"<EstadoPatioContenedor(ingreso={self.id_ingreso}, estado={self.estado.value}, temp={self.temperatura_actual})>"


class HistorialPatioContenedor(Base, BaseModelMixin):
    """Historial de cambios de estado para contenedores"""
    __tablename__ = "historial_patio_contenedor"
    
    id_historial: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    id_estado_patio: Mapped[int] = mapped_column(
        ForeignKey("estado_patio_contenedor.id_estado", ondelete="CASCADE"),
        nullable=False
    )
    
    tipo_movimiento: Mapped[TipoMovimientoPatio] = mapped_column(
        SQLEnum(TipoMovimientoPatio), nullable=False
    )
    estado_anterior: Mapped[Optional[EstadoPatio]] = mapped_column(SQLEnum(EstadoPatio), nullable=True)
    estado_nuevo: Mapped[EstadoPatio] = mapped_column(SQLEnum(EstadoPatio), nullable=False)
    
    realizado_por_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="SET NULL"),
        nullable=True
    )
    realizado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=datetime.now)
    
    motivo: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    observaciones: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    zona: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    posicion: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    metadata_json: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Relaciones (strings para evitar imports circulares)
    estado_patio: Mapped["EstadoPatioContenedor"] = relationship(back_populates="historial", lazy="selectin")
    realizado_por: Mapped[Optional[Chofer]] = relationship(lazy="selectin")
    
    __table_args__ = (
        Index("ix_historial_patio_contenedor_fecha", "realizado_en"),
        Index("ix_historial_patio_contenedor_tipo", "tipo_movimiento"),
    )
    
    def __repr__(self) -> str:
        return f"<HistorialPatioContenedor({self.tipo_movimiento.value}: {self.estado_anterior} -> {self.estado_nuevo})>"