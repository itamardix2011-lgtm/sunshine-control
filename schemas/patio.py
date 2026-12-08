"""
Schemas Pydantic para Estados de Patio
"""
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional, List, Any, Literal
from datetime import datetime
from models.patio import EstadoPatio, MotivoRetencion, TipoMovimientoPatio


# ============================================================
# ENUMS PARA FRONTEND
# ============================================================

class EstadoPatioLabel(BaseModel):
    """Para mostrar en UI con colores"""
    value: EstadoPatio
    label: str
    color: str  # hex para badge
    icon: str   # lucide/heroicon name
    descripcion: str


ESTADOS_PATIO_UI = [
    EstadoPatioLabel(
        value=EstadoPatio.EN_PATIO,
        label="En Patio",
        color="#3B82F6",  # blue
        icon="parking-circle",
        descripcion="Vehículo/contenedor en zona de espera"
    ),
    EstadoPatioLabel(
        value=EstadoPatio.EN_OBSERVACION,
        label="En Observación",
        color="#F59E0B",  # amber
        icon="search",
        descripcion="Inspección de calidad, SENASA, aduanas"
    ),
    EstadoPatioLabel(
        value=EstadoPatio.RETENIDO,
        label="Retenido",
        color="#EF4444",  # red
        icon="lock",
        descripcion="Bloqueado por documentación, peso, sanción"
    ),
    EstadoPatioLabel(
        value=EstadoPatio.EN_CARGA,
        label="En Carga",
        color="#8B5CF6",  # violet
        icon="package",
        descripcion="Cargando/descargando mercancía"
    ),
    EstadoPatioLabel(
        value=EstadoPatio.DESPACHADO,
        label="Despachado",
        color="#10B981",  # emerald
        icon="check-circle",
        descripcion="Autorizado para salir, listo para salida"
    ),
    EstadoPatioLabel(
        value=EstadoPatio.EN_TRANSITO,
        label="En Tránsito",
        color="#06B6D4",  # cyan
        icon="truck",
        descripcion="Moviéndose dentro del predio"
    ),
]


# ============================================================
# VEHÍCULOS
# ============================================================

class EstadoPatioVehiculoBase(BaseModel):
    estado: EstadoPatio
    zona: Optional[str] = Field(None, max_length=50)
    posicion: Optional[str] = Field(None, max_length=50)
    motivo_retencion: Optional[MotivoRetencion] = None
    detalle_retencion: Optional[str] = None
    observaciones: Optional[str] = None


class EstadoPatioVehiculoCreate(EstadoPatioVehiculoBase):
    id_ingreso: int
    registrado_por_id: Optional[int] = None


class EstadoPatioVehiculoUpdate(BaseModel):
    estado: Optional[EstadoPatio] = None
    zona: Optional[str] = Field(None, max_length=50)
    posicion: Optional[str] = Field(None, max_length=50)
    motivo_retencion: Optional[MotivoRetencion] = None
    detalle_retencion: Optional[str] = None
    observaciones: Optional[str] = None
    registrado_por_id: Optional[int] = None


class EstadoPatioVehiculoRead(EstadoPatioVehiculoBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_estado: int
    id_ingreso: int
    fecha_estado_actual: datetime
    fecha_ingreso_patio: datetime
    fecha_despacho: Optional[datetime] = None
    fecha_salida_patio: Optional[datetime] = None
    registrado_por_id: Optional[int] = None
    
    # Expandido
    ingreso_placa: Optional[str] = None
    ingreso_chofer: Optional[str] = None
    registrado_por_nombre: Optional[str] = None


class HistorialPatioVehiculoRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id_historial: int
    id_estado_patio: int
    tipo_movimiento: TipoMovimientoPatio
    estado_anterior: Optional[EstadoPatio] = None
    estado_nuevo: EstadoPatio
    realizado_por_id: Optional[int] = None
    realizado_en: datetime
    motivo: Optional[str] = None
    observaciones: Optional[str] = None
    zona: Optional[str] = None
    posicion: Optional[str] = None
    metadata_json: Optional[str] = None
    
    # Expandido
    realizado_por_nombre: Optional[str] = None


# ============================================================
# CONTENEDORES
# ============================================================

class EstadoPatioContenedorBase(BaseModel):
    estado: EstadoPatio
    zona: Optional[str] = Field(None, max_length=50)
    posicion: Optional[str] = Field(None, max_length=50)
    motivo_retencion: Optional[MotivoRetencion] = None
    detalle_retencion: Optional[str] = None
    observaciones: Optional[str] = None
    precintos_verificados: bool = False
    precintos_intactos: Optional[bool] = None
    temperatura_registro: Optional[float] = None
    temperatura_actual: Optional[float] = None


class EstadoPatioContenedorCreate(EstadoPatioContenedorBase):
    id_ingreso: int
    registrado_por_id: Optional[int] = None


class EstadoPatioContenedorUpdate(BaseModel):
    estado: Optional[EstadoPatio] = None
    zona: Optional[str] = Field(None, max_length=50)
    posicion: Optional[str] = Field(None, max_length=50)
    motivo_retencion: Optional[MotivoRetencion] = None
    detalle_retencion: Optional[str] = None
    observaciones: Optional[str] = None
    precintos_verificados: Optional[bool] = None
    precintos_intactos: Optional[bool] = None
    temperatura_actual: Optional[float] = None
    registrado_por_id: Optional[int] = None


class EstadoPatioContenedorRead(EstadoPatioContenedorBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_estado: int
    id_ingreso: int
    fecha_estado_actual: datetime
    fecha_ingreso_patio: datetime
    fecha_despacho: Optional[datetime] = None
    fecha_salida_patio: Optional[datetime] = None
    registrado_por_id: Optional[int] = None
    
    # Expandido
    ingreso_tracto: Optional[str] = None
    ingreso_carreta: Optional[str] = None
    registrado_por_nombre: Optional[str] = None


class HistorialPatioContenedorRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    
    id_historial: int
    id_estado_patio: int
    tipo_movimiento: TipoMovimientoPatio
    estado_anterior: Optional[EstadoPatio] = None
    estado_nuevo: EstadoPatio
    realizado_por_id: Optional[int] = None
    realizado_en: datetime
    motivo: Optional[str] = None
    observaciones: Optional[str] = None
    zona: Optional[str] = None
    posicion: Optional[str] = None
    metadata_json: Optional[str] = None
    
    realizado_por_nombre: Optional[str] = None


# ============================================================
# CONTENEDORES - VISTA DESDE MOVIMIENTOS OPERATIVOS
# ============================================================

class ContenedorPatioMovimiento(BaseModel):
    """Item de patio construido desde registros_contenedores."""
    id_registro: int
    codigo_contenedor: Optional[str] = None
    estado: EstadoPatio
    estado_registro: str
    fecha_estado_actual: datetime
    ingreso_tracto: Optional[str] = None
    ingreso_carreta: Optional[str] = None
    ingreso_chofer: Optional[str] = None
    zona: Optional[str] = None
    posicion: Optional[str] = None
    observacion: Optional[str] = None


class CambioEstadoMovimiento(BaseModel):
    """Cambio de estado de un movimiento de contenedor desde patio."""
    id_registro: int
    nuevo_estado: Literal["PATIO", "DESPACHADO", "RETENIDO"]
    motivo: Optional[str] = Field(None, max_length=500)


# ============================================================
# OPERACIONES RÁPIDAS PARA PATIO (Vigilancia/Operadores)
# ============================================================

class CambioEstadoRapido(BaseModel):
    """Para cambios rápidos desde app móvil/portería"""
    id_ingreso: int
    tipo: str  # "vehiculo" | "contenedor"
    nuevo_estado: EstadoPatio
    zona: Optional[str] = None
    posicion: Optional[str] = None
    motivo: Optional[str] = None
    observaciones: Optional[str] = None
    # Para contenedores
    temperatura_actual: Optional[float] = None
    precintos_verificados: Optional[bool] = None
    precintos_intactos: Optional[bool] = None


class DashboardPatio(BaseModel):
    """Resumen para monitor de patio"""
    total_en_patio: int
    total_en_observacion: int
    total_retenidos: int
    total_en_carga: int
    total_despachados: int
    total_en_transito: int
    
    # Por tipo
    vehiculos_por_estado: dict[str, int]
    contenedores_por_estado: dict[str, int]
    
    # Alertas
    retenidos_sin_motivo: int
    observacion_mas_24h: int
    reefers_sin_temperatura: int
    
    # Últimos movimientos
    ultimos_movimientos: List["MovimientoPatioReciente"]


class MovimientoPatioReciente(BaseModel):
    tipo: str  # "vehiculo" | "contenedor"
    placa_identificador: str
    estado_anterior: Optional[EstadoPatio]
    estado_nuevo: EstadoPatio
    realizado_por: str
    realizado_en: datetime
    zona: Optional[str] = None


class FiltroPatio(BaseModel):
    estado: Optional[EstadoPatio] = None
    zona: Optional[str] = None
    tipo: Optional[str] = None  # "vehiculo" | "contenedor"
    fecha_desde: Optional[datetime] = None
    fecha_hasta: Optional[datetime] = None
    page: int = 1
    page_size: int = 50