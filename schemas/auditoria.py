"""
Schemas Pydantic para Auditoría
"""
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, Any
from datetime import datetime


class AuditoriaLogBase(BaseModel):
    accion: str = Field(..., max_length=50, description="CREATE, READ, UPDATE, DELETE, LOGIN, etc.")
    recurso_tipo: str = Field(..., max_length=50, description="Tipo de recurso")
    recurso_id: Optional[str] = Field(None, max_length=100)
    descripcion: Optional[str] = None
    datos_anteriores: Optional[str] = None
    datos_nuevos: Optional[str] = None
    metadata_extra: Optional[str] = None
    exito: bool = True
    codigo_error: Optional[str] = Field(None, max_length=50)
    mensaje_error: Optional[str] = None


class AuditoriaLogCreate(AuditoriaLogBase):
    id_chofer: Optional[int] = None
    usuario_ip: Optional[str] = Field(None, max_length=45)
    user_agent: Optional[str] = Field(None, max_length=500)


class AuditoriaLogRead(AuditoriaLogBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_auditoria: int
    id_chofer: Optional[int] = None
    usuario_ip: Optional[str] = None
    user_agent: Optional[str] = None
    creado_en: datetime
    
    # Relaciones expandidas
    chofer_brevete: Optional[str] = None
    chofer_nombre: Optional[str] = None


class AuditoriaLogFilter(BaseModel):
    """Filtros para búsqueda de auditoría"""
    id_chofer: Optional[int] = None
    accion: Optional[str] = None
    recurso_tipo: Optional[str] = None
    recurso_id: Optional[str] = None
    exito: Optional[bool] = None
    fecha_desde: Optional[datetime] = None
    fecha_hasta: Optional[datetime] = None
    page: int = Field(1, ge=1)
    page_size: int = Field(50, ge=1, le=200)


class AuditoriaEstadisticas(BaseModel):
    """Estadísticas de auditoría"""
    total_registros: int
    por_accion: dict[str, int]
    por_recurso: dict[str, int]
    por_usuario: dict[str, int]
    exitosos: int
    fallidos: int
    periodo: dict[str, Optional[str]]