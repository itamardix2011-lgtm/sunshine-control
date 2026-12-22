"""
Modelos de Visitantes - Control de acceso de personas externas
"""
from datetime import datetime, date
from typing import Optional
from sqlalchemy import String, Text, ForeignKey, Index, Enum as SQLEnum, DateTime
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, BaseModelMixin
from models.personas_vehiculos import Chofer
from models.catalogos import TipoVehiculo
import enum


class TipoVisitante(str, enum.Enum):
    """Tipos de visitante con flujos diferenciados"""
    PROVEEDOR = "PROVEEDOR"          # Entrega/retiro materiales
    CLIENTE = "CLIENTE"              # Visita comercial, auditoría
    AUDITOR = "AUDITOR"              # Certificaciones, inspecciones
    CONTRATISTA = "CONTRATISTA"      # Servicios externos (mantención, limpieza)
    TRANSPORTISTA = "TRANSPORTISTA"  # Chofer externo sin vehículo propio
    VISITA_GENERAL = "VISITA_GENERAL"  # Otros


class EstadoVisitaVisitante(str, enum.Enum):
    """Estados de la visita"""
    PROGRAMADA = "PROGRAMADA"    # Pre-registrada, pendiente de ingreso
    EN_PLANTAS = "EN_PLANTAS"    # Dentro de las instalaciones
    FINALIZADA = "FINALIZADA"    # Salió correctamente
    CANCELADA = "CANCELADA"      # No vino / se canceló
    EXPIRADA = "EXPIRADA"        # Pasó la hora de salida sin registrar


class Visitante(Base, BaseModelMixin):
    """
    Persona externa que visita las instalaciones.
    Puede tener múltiples visitas a lo largo del tiempo.
    """
    __tablename__ = "visitantes"
    
    id_visitante: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Identificación
    tipo_documento: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="DNI",
        comment="DNI, CE, LICENCIA, PASAPORTE, RUC"
    )
    numero_documento: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        comment="Número de documento de identidad"
    )
    nombres: Mapped[str] = mapped_column(String(120), nullable=False)
    apellidos: Mapped[str] = mapped_column(String(120), nullable=False)
    
    # Contacto
    telefono: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    email: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    empresa: Mapped[Optional[str]] = mapped_column(String(160), nullable=True, comment="Empresa a la que representa")
    cargo: Mapped[Optional[str]] = mapped_column(String(80), nullable=True)
    
    # Tipo y categorización
    tipo_visitante: Mapped[TipoVisitante] = mapped_column(
        SQLEnum(TipoVisitante),
        nullable=False,
        default=TipoVisitante.VISITA_GENERAL
    )
    
    # Foto/badge (opcional)
    foto_ruta: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    foto_hash: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    
    # Estado
    activo: Mapped[bool] = mapped_column(nullable=False, default=True)
    observaciones: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Relaciones
    visitas: Mapped[list["Visita"]] = relationship(back_populates="visitante", lazy="selectin")
    autorizaciones: Mapped[list["AutorizacionVisita"]] = relationship(back_populates="visitante", lazy="selectin")
    
    # Constraints
    __table_args__ = (
        Index("ix_visitante_documento", "tipo_documento", "numero_documento", unique=True),
        Index("ix_visitante_empresa", "empresa"),
        Index("ix_visitante_tipo_activo", "tipo_visitante", "activo"),
    )
    
    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}"
    
    @property
    def identificacion_completa(self) -> str:
        return f"{self.tipo_documento} {self.numero_documento}"
    
    def __repr__(self) -> str:
        return f"<Visitante(id={self.id_visitante}, {self.identificacion_completa}, {self.nombre_completo}, tipo={self.tipo_visitante.value})>"


class Visita(Base, BaseModelMixin):
    """
    Registro de una visita puntual a las instalaciones.
    Vincula visitante + área/autorización + ingreso/salida.
    """
    __tablename__ = "visitas"
    
    id_visita: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Relaciones principales
    id_visitante: Mapped[int] = mapped_column(
        ForeignKey("visitantes.id_visitante", ondelete="RESTRICT"),
        nullable=False
    )
    id_autorizacion: Mapped[Optional[int]] = mapped_column(
        ForeignKey("autorizaciones_visita.id_autorizacion", ondelete="SET NULL"),
        nullable=True
    )
    
    # Chofer que acompaña (opcional, para transportistas)
    id_chofer_acompanante: Mapped[Optional[int]] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="SET NULL"),
        nullable=True
    )
    
    # Vehículo del visitante (si trae propio)
    id_vehiculo: Mapped[Optional[int]] = mapped_column(
        ForeignKey("vehiculos.id_vehiculo", ondelete="SET NULL"),
        nullable=True
    )
    
    # Fechas programadas
    fecha_programada: Mapped[date] = mapped_column(nullable=False, comment="Fecha de la visita")
    hora_ingreso_programada: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    hora_salida_programada: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Fechas reales
    ingresado_en: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    salido_en: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Quién registra ingreso/salida
    ingresado_por_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="SET NULL"),
        nullable=True
    )
    salido_por_id: Mapped[Optional[int]] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="SET NULL"),
        nullable=True
    )
    
    # Estado
    estado: Mapped[EstadoVisitaVisitante] = mapped_column(
        SQLEnum(EstadoVisitaVisitante),
        nullable=False,
        default=EstadoVisitaVisitante.PROGRAMADA
    )
    
    # Detalles
    proposito: Mapped[str] = mapped_column(Text, nullable=False, comment="Motivo de la visita")
    area_destino: Mapped[str] = mapped_column(String(120), nullable=False, comment="Área/planta a visitar")
    contacto_interno: Mapped[str] = mapped_column(String(120), nullable=False, comment="Persona que recibe/autoriza")
    
    # Observaciones
    observacion_ingreso: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    observacion_salida: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Badge/credencial
    badge_numero: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    badge_entregado: Mapped[bool] = mapped_column(nullable=False, default=False)
    badge_devuelto: Mapped[bool] = mapped_column(nullable=False, default=False)
    
    # Relaciones
    visitante: Mapped[Visitante] = relationship(back_populates="visitas", lazy="selectin")
    autorizacion: Mapped[Optional["AutorizacionVisita"]] = relationship(back_populates="visitas", lazy="selectin")
    chofer_acompanante: Mapped[Optional[Chofer]] = relationship(lazy="selectin", foreign_keys=[id_chofer_acompanante])
    vehiculo: Mapped[Optional["Vehiculo"]] = relationship(lazy="selectin")
    ingresado_por: Mapped[Optional[Chofer]] = relationship(lazy="selectin", foreign_keys=[ingresado_por_id])
    salido_por: Mapped[Optional[Chofer]] = relationship(lazy="selectin", foreign_keys=[salido_por_id])
    
    # Índices
    __table_args__ = (
        Index("ix_visita_fecha_estado", "fecha_programada", "estado"),
        Index("ix_visita_visitante_fecha", "id_visitante", "fecha_programada"),
        Index("ix_visita_estado", "estado"),
        Index("ix_visita_badge", "badge_numero", unique=True),
    )
    
    @property
    def esta_en_planta(self) -> bool:
        return self.estado == EstadoVisitaVisitante.EN_PLANTAS
    
    @property
    def duracion_minutos(self) -> Optional[int]:
        if self.ingresado_en and self.salido_en:
            return int((self.salido_en - self.ingresado_en).total_seconds() / 60)
        return None
    
    def __repr__(self) -> str:
        return f"<Visita(id={self.id_visita}, visitante={self.visitante.nombre_completo if self.visitante else 'N/A'}, estado={self.estado.value})>"


class AutorizacionVisita(Base, BaseModelMixin):
    """
    Autorización previa para visitas recurrentes o programadas.
    Permite pre-registrar visitantes frecuentes.
    """
    __tablename__ = "autorizaciones_visita"
    
    id_autorizacion: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    
    # Visitante autorizado
    id_visitante: Mapped[int] = mapped_column(
        ForeignKey("visitantes.id_visitante", ondelete="RESTRICT"),
        nullable=False
    )
    
    # Quién autoriza (interno)
    autorizado_por_id: Mapped[int] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="RESTRICT"),
        nullable=False,
        comment="Empleado que autoriza la visita"
    )
    
    # Vigencia
    fecha_desde: Mapped[date] = mapped_column(nullable=False)
    fecha_hasta: Mapped[date] = mapped_column(nullable=False)
    
    # Restricciones
    areas_permitidas: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="JSON array con áreas permitidas: ['PLANTA_1', 'ALMACEN', 'OFICINAS']"
    )
    requiere_acompanante: Mapped[bool] = mapped_column(
        nullable=False,
        default=True,
        comment="Si debe ir acompañado por personal interno"
    )
    max_visitas_dia: Mapped[int] = mapped_column(
        nullable=False,
        default=1,
        comment="Máximo de ingresos por día"
    )
    
    # Vehículo autorizado (opcional)
    id_vehiculo: Mapped[Optional[int]] = mapped_column(
        ForeignKey("vehiculos.id_vehiculo", ondelete="SET NULL"),
        nullable=True
    )
    
    # Estado
    activa: Mapped[bool] = mapped_column(nullable=False, default=True)
    motivo: Mapped[str] = mapped_column(Text, nullable=False)
    
    # Relaciones
    visitante: Mapped[Visitante] = relationship(back_populates="autorizaciones", lazy="selectin")
    autorizado_por: Mapped[Chofer] = relationship(lazy="selectin", foreign_keys=[autorizado_por_id])
    vehiculo: Mapped[Optional["Vehiculo"]] = relationship(lazy="selectin")
    visitas: Mapped[list[Visita]] = relationship(back_populates="autorizacion", lazy="selectin")
    
    # Índices
    __table_args__ = (
        Index("ix_autorizacion_vigencia", "fecha_desde", "fecha_hasta", "activa"),
        Index("ix_autorizacion_visitante", "id_visitante", "activa"),
    )
    
    def __repr__(self) -> str:
        return f"<AutorizacionVisita(id={self.id_autorizacion}, visitante_id={self.id_visitante}, vigente={self.activa})>"


# Importación tardía para evitar circular
from models.personas_vehiculos import Vehiculo  # noqa: E402