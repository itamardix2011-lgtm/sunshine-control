"""
Schemas Pydantic para Visitantes - Optimizados para portería
"""
from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Optional, List
from datetime import datetime, date
from models.enums import EstadoVisita
from models.visitantes import TipoVisitante, EstadoVisitaVisitante


# ============================================================
# VISITANTES (Maestro - Admin)
# ============================================================

class VisitanteBase(BaseModel):
    tipo_documento: str = Field("DNI", max_length=20)
    numero_documento: str = Field(..., min_length=1, max_length=20)
    nombres: str = Field(..., min_length=1, max_length=120)
    apellidos: str = Field(..., min_length=1, max_length=120)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=120)
    empresa: Optional[str] = Field(None, max_length=160)
    cargo: Optional[str] = Field(None, max_length=80)
    tipo_visitante: TipoVisitante = TipoVisitante.VISITA_GENERAL
    observaciones: Optional[str] = None

    @field_validator("numero_documento", "nombres", "apellidos", "empresa", mode="before")
    @classmethod
    def strip_strings(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v else v

    @field_validator("tipo_documento", mode="before")
    @classmethod
    def upper_tipo_doc(cls, v: str) -> str:
        return v.strip().upper()


class VisitanteCreate(VisitanteBase):
    pass


class VisitanteUpdate(BaseModel):
    nombres: Optional[str] = Field(None, min_length=1, max_length=120)
    apellidos: Optional[str] = Field(None, min_length=1, max_length=120)
    telefono: Optional[str] = Field(None, max_length=20)
    email: Optional[str] = Field(None, max_length=120)
    empresa: Optional[str] = Field(None, max_length=160)
    cargo: Optional[str] = Field(None, max_length=80)
    tipo_visitante: Optional[TipoVisitante] = None
    activo: Optional[bool] = None
    observaciones: Optional[str] = None


class VisitanteRead(VisitanteBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_visitante: int
    activo: bool = True
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None
    
    # Computados
    nombre_completo: str
    identificacion_completa: str
    
    # Estado actual
    visita_actual: Optional["VisitaReadSimple"] = None


class VisitanteReadSimple(BaseModel):
    """Para listas y selects"""
    model_config = ConfigDict(from_attributes=True)
    
    id_visitante: int
    tipo_documento: str
    numero_documento: str
    nombres: str
    apellidos: str
    empresa: Optional[str] = None
    tipo_visitante: TipoVisitante
    activo: bool
    
    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}"


# ============================================================
# VISITAS (Operativo - Vigilancia)
# ============================================================

class VisitaBase(BaseModel):
    id_visitante: int
    fecha_programada: date
    hora_ingreso_programada: Optional[datetime] = None
    hora_salida_programada: Optional[datetime] = None
    proposito: str = Field(..., min_length=1)
    area_destino: str = Field(..., min_length=1, max_length=120)
    contacto_interno: str = Field(..., min_length=1, max_length=120)
    id_autorizacion: Optional[int] = None
    id_chofer_acompanante: Optional[int] = None
    id_vehiculo: Optional[int] = None


class VisitaCreate(VisitaBase):
    """Para crear visita programada (Admin/Recepción)"""
    pass


class VisitaCreateRapida(BaseModel):
    """
    Para ingreso rápido en portería (Vigilancia).
    Solo lo indispensable: busca visitante por documento y registra ingreso.
    """
    tipo_documento: str = Field("DNI", max_length=20)
    numero_documento: str = Field(..., min_length=1, max_length=20)
    proposito: str = Field(..., min_length=1)
    area_destino: str = Field(..., min_length=1, max_length=120)
    contacto_interno: str = Field(..., min_length=1, max_length=120)
    id_chofer_acompanante: Optional[int] = None
    id_vehiculo: Optional[int] = None
    observacion_ingreso: Optional[str] = None


class VisitaIngresoRapido(BaseModel):
    """
    Solo para registrar el INGRESO de una visita ya programada o crear+ingresar.
    Uso en portería: escanea DNI → confirma → ingresa.
    """
    tipo_documento: str = Field("DNI", max_length=20)
    numero_documento: str = Field(..., min_length=1, max_length=20)
    nombres: Optional[str] = Field(None, max_length=150)
    apellidos: Optional[str] = Field(None, max_length=150)
    proposito: Optional[str] = Field(None, max_length=255)
    area_destino: Optional[str] = Field(None, max_length=255)
    contacto_interno: Optional[str] = Field(None, max_length=255)
    id_chofer_acompanante: Optional[int] = None
    observacion: Optional[str] = None


class VisitaSalidaRapida(BaseModel):
    """
    Para registrar la SALIDA en portería.
    Uso: escanea badge/DNI → confirma salida.
    Basta con el badge o con el documento.
    """
    tipo_documento: str = Field("DNI", max_length=20)
    numero_documento: Optional[str] = Field(None, max_length=20)
    badge_numero: Optional[str] = None
    observacion: Optional[str] = None


class VisitaUpdate(BaseModel):
    """Actualización admin (reprogramar, cambiar área, etc.)"""
    fecha_programada: Optional[date] = None
    hora_ingreso_programada: Optional[datetime] = None
    hora_salida_programada: Optional[datetime] = None
    proposito: Optional[str] = None
    area_destino: Optional[str] = None
    contacto_interno: Optional[str] = None
    id_autorizacion: Optional[int] = None
    id_chofer_acompanante: Optional[int] = None
    id_vehiculo: Optional[int] = None


class VisitaReadSimple(BaseModel):
    """Para listas en portería"""
    model_config = ConfigDict(from_attributes=True)
    
    id_visita: int
    fecha_programada: date
    hora_ingreso_programada: Optional[datetime] = None
    estado: EstadoVisitaVisitante
    proposito: str
    area_destino: str
    contacto_interno: str
    
    # Visitante
    visitante_nombre: str
    visitante_documento: str
    visitante_tipo: TipoVisitante
    visitante_empresa: Optional[str] = None
    
    # Badge
    badge_numero: Optional[str] = None
    badge_entregado: bool = False


class VisitaRead(VisitaBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_visita: int
    estado: EstadoVisitaVisitante
    ingresado_en: Optional[datetime] = None
    salido_en: Optional[datetime] = None
    ingresado_por_id: Optional[int] = None
    salido_por_id: Optional[int] = None
    observacion_ingreso: Optional[str] = None
    observacion_salida: Optional[str] = None
    badge_numero: Optional[str] = None
    badge_entregado: bool = False
    badge_devuelto: bool = False
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None
    
    # Relaciones expandidas
    visitante: Optional[VisitanteReadSimple] = None
    chofer_acompanante_nombre: Optional[str] = None
    vehiculo_placa: Optional[str] = None
    autorizacion_vigente: Optional[bool] = None


# ============================================================
# AUTORIZACIONES (Admin)
# ============================================================

class AutorizacionVisitaBase(BaseModel):
    id_visitante: int
    fecha_desde: date
    fecha_hasta: date
    areas_permitidas: List[str] = Field(..., min_length=1)
    requiere_acompanante: bool = True
    max_visitas_dia: int = Field(1, ge=1, le=10)
    id_vehiculo: Optional[int] = None
    motivo: str = Field(..., min_length=1)


class AutorizacionVisitaCreate(AutorizacionVisitaBase):
    autorizado_por_id: int  # Se toma del usuario autenticado


class AutorizacionVisitaUpdate(BaseModel):
    fecha_hasta: Optional[date] = None
    areas_permitidas: Optional[List[str]] = None
    requiere_acompanante: Optional[bool] = None
    max_visitas_dia: Optional[int] = Field(None, ge=1, le=10)
    id_vehiculo: Optional[int] = None
    activa: Optional[bool] = None
    motivo: Optional[str] = None


class AutorizacionVisitaRead(AutorizacionVisitaBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_autorizacion: int
    autorizado_por_id: int
    activa: bool
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None
    
    # Expandidas
    visitante: Optional[VisitanteReadSimple] = None
    autorizado_por_nombre: Optional[str] = None
    vehiculo_placa: Optional[str] = None
    vigente: bool = False  # Computado


# ============================================================
# PORTERÍA - Vista unificada para vigilancia
# ============================================================

class PorteriaDashboard(BaseModel):
    """Resumen para la pantalla principal de portería"""
    visitas_programadas_hoy: int
    visitas_en_planta: int
    visitas_pendientes_salida: int
    alertas: List["AlertaPorteria"]


class AlertaPorteria(BaseModel):
    tipo: str  # "SIN_AUTORIZACION", "EXPIRADA", "CHOFIER_SIN_BREVETE", "VEHICULO_NO_AUTORIZADO"
    mensaje: str
    nivel: str  # "info", "warning", "danger"
    recurso_tipo: str
    recurso_id: int


class BusquedaVisitanteRapida(BaseModel):
    """Resultado de búsqueda por documento para portería"""
    visitante: Optional[VisitanteReadSimple] = None
    autorizacion_vigente: Optional[AutorizacionVisitaRead] = None
    visita_programada_hoy: Optional[VisitaReadSimple] = None
    visita_en_curso: Optional[VisitaReadSimple] = None
    alertas: List[str] = []


class DocumentoOCRResponse(BaseModel):
    """Respuesta de OCR para documento de identidad"""
    tipo_documento: str  # "DNI", "CE", "LICENCIA", "PASAPORTE" o "DESCONOCIDO"
    numero_documento: str
    nombres: Optional[str] = None
    apellidos: Optional[str] = None
    fecha_nacimiento: Optional[str] = None
    sexo: Optional[str] = None
    fecha_emision: Optional[str] = None
    fecha_vencimiento: Optional[str] = None
    domicilio: Optional[str] = None
    restrictivo: Optional[str] = None
    nacionalidad: Optional[str] = None
    categoria: Optional[str] = None
    confianza: float  # 0.0 - 1.0
    visitante_existente: bool
    raw_text: Optional[str] = None


# Rebuild forward references
VisitanteRead.model_rebuild()
VisitaReadSimple.model_rebuild()