"""
Modelos de Auditoría - Log de todas las acciones del sistema
"""
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, ForeignKey, Index, BigInteger
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, BaseModelMixin
from models.personas_vehiculos import Chofer


class AuditoriaLog(Base, BaseModelMixin):
    """
    Log inmutable de auditoría para trazabilidad completa.
    Registra TODAS las acciones importantes del sistema.
    """
    __tablename__ = "auditoria_log"
    
    id_auditoria: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    
    # Quién realizó la acción
    id_chofer: Mapped[Optional[int]] = mapped_column(
        ForeignKey("choferes.id_chofer", ondelete="SET NULL"),
        nullable=True,
        comment="Usuario que realizó la acción (NULL si sistema automático)"
    )
    usuario_ip: Mapped[Optional[str]] = mapped_column(
        String(45),
        nullable=True,
        comment="IP del cliente (IPv4 o IPv6)"
    )
    user_agent: Mapped[Optional[str]] = mapped_column(
        String(500),
        nullable=True,
        comment="User-Agent del cliente"
    )
    
    # Qué acción
    accion: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="CREATE, READ, UPDATE, DELETE, LOGIN, LOGOUT, EXPORT, ERROR, etc."
    )
    recurso_tipo: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="chofer, vehiculo, ingreso_vehiculo, contenedor, etc."
    )
    recurso_id: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        comment="ID del recurso afectado (string para flexibilidad)"
    )
    
    # Detalles
    descripcion: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Descripción legible de la acción"
    )
    datos_anteriores: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="JSON con valores antes del cambio (UPDATE/DELETE)"
    )
    datos_nuevos: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="JSON con valores después del cambio (CREATE/UPDATE)"
    )
    metadata_extra: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="JSON con contexto adicional (endpoint, request_id, etc.)"
    )
    
    # Resultado
    exito: Mapped[bool] = mapped_column(
        nullable=False,
        default=True,
        comment="Si la operación fue exitosa"
    )
    codigo_error: Mapped[Optional[str]] = mapped_column(
        String(50),
        nullable=True,
        comment="Código de error si falló (VALIDATION_ERROR, NOT_FOUND, etc.)"
    )
    mensaje_error: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Mensaje de error detallado"
    )
    
    # Timestamp con zona horaria
    creado_en: Mapped[datetime] = mapped_column(
        nullable=False,
        comment="Cuándo ocurrió la acción"
    )
    
    # Relaciones
    chofer: Mapped[Optional[Chofer]] = relationship(lazy="selectin")
    
    # Índices para consultas frecuentes
    __table_args__ = (
        Index("ix_auditoria_chofer_fecha", "id_chofer", "creado_en"),
        Index("ix_auditoria_recurso", "recurso_tipo", "recurso_id"),
        Index("ix_auditoria_accion_fecha", "accion", "creado_en"),
        Index("ix_auditoria_fecha", "creado_en"),
        Index("ix_auditoria_exito", "exito"),
    )
    
    def __repr__(self) -> str:
        return f"<AuditoriaLog(id={self.id_auditoria}, accion={self.accion}, recurso={self.recurso_tipo}:{self.recurso_id}, exito={self.exito})>"