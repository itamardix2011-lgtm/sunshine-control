"""
Schemas Pydantic para contenedores, ingresos, salidas, precintos, guías
"""
from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Optional, List, Literal
from datetime import datetime
from zoneinfo import ZoneInfo
from models.enums import EstadoVisita, TipoPrecinto
from schemas.catalogos import NavieraRead, TipoNaveRead
from schemas.personas_vehiculos import ChoferRead


LIMA_TIMEZONE = ZoneInfo("America/Lima")


def ensure_timezone(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=LIMA_TIMEZONE)
    return value


class ContenedorBase(BaseModel):
    placa_tracto: str = Field(..., min_length=1, max_length=15)
    placa_carreta: str = Field(..., min_length=1, max_length=15)
    marca_contenedor: str = Field(..., min_length=1, max_length=80)
    
    @field_validator("placa_tracto", "placa_carreta", mode="before")
    @classmethod
    def upper_placa(cls, v: str) -> str:
        return v.strip().upper()
    
    @field_validator("marca_contenedor", mode="before")
    @classmethod
    def strip_strings(cls, v: str) -> str:
        return v.strip()


class ContenedorCreate(ContenedorBase):
    pass


class ContenedorUpdate(BaseModel):
    placa_tracto: Optional[str] = Field(None, min_length=1, max_length=15)
    placa_carreta: Optional[str] = Field(None, min_length=1, max_length=15)
    marca_contenedor: Optional[str] = Field(None, min_length=1, max_length=80)


class ContenedorRead(ContenedorBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_contenedor: int
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None
    estado_actual: Optional[Literal["DENTRO", "SALIO", "FUERA"]] = None


class IngresoContenedorBase(BaseModel):
    id_contenedor: int = Field(..., gt=0)
    id_chofer: int = Field(..., gt=0)
    ingresado_en: datetime
    observacion: Optional[str] = None

    @field_validator("ingresado_en")
    @classmethod
    def set_ingreso_timezone(cls, value: datetime) -> datetime:
        return ensure_timezone(value)


class IngresoContenedorCreate(IngresoContenedorBase):
    pass


class IngresoContenedorRead(IngresoContenedorBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_ingreso: int
    estado: EstadoVisita = EstadoVisita.DENTRO
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None
    
    contenedor_tracto: Optional[str] = None
    contenedor_carreta: Optional[str] = None
    chofer_brevete: Optional[str] = None
    contenedor: ContenedorRead
    chofer: ChoferRead


class SalidaContenedorBase(BaseModel):
    id_ingreso: int = Field(..., gt=0, description="Debe ser ingreso con estado DENTRO")
    salido_en: datetime
    tipo_producto: str = Field(..., min_length=1, max_length=120)
    destino: str = Field(..., min_length=1, max_length=160)
    observacion: Optional[str] = None
    id_naviera: Optional[int] = Field(None, gt=0)
    id_tipo_nave: Optional[int] = Field(None, gt=0)

    @field_validator("salido_en")
    @classmethod
    def set_salida_timezone(cls, value: datetime) -> datetime:
        return ensure_timezone(value)
    
    @field_validator("tipo_producto", "destino", "observacion", mode="before")
    @classmethod
    def strip_optional(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v else v


class SalidaContenedorCreate(SalidaContenedorBase):
    pass


class SalidaContenedorRead(SalidaContenedorBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_salida: int
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None
    
    # Relaciones expandidas
    contenedor_tracto: Optional[str] = None
    contenedor_carreta: Optional[str] = None
    ingreso_ingresado_en: Optional[datetime] = None
    naviera_nombre: Optional[str] = None
    tipo_nave_nombre: Optional[str] = None
    ingreso: IngresoContenedorRead
    naviera: Optional[NavieraRead] = None
    tipo_nave: Optional[TipoNaveRead] = None
    
    # Colecciones anidadas
    precintos: List["PrecintoRead"] = []
    guias_remision: List["GuiaRemisionRead"] = []


class PrecintoBase(BaseModel):
    id_salida: int = Field(..., gt=0)
    tipo: TipoPrecinto
    codigo: str = Field(..., min_length=1, max_length=80)
    
    @field_validator("codigo", mode="before")
    @classmethod
    def strip_strings(cls, v: str) -> str:
        return v.strip()


class PrecintoCreate(PrecintoBase):
    pass


class PrecintoRead(PrecintoBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_precinto: int
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None


class GuiaRemisionBase(BaseModel):
    id_salida: int = Field(..., gt=0)
    numero: str = Field(..., min_length=1, max_length=40, description="Único en el sistema")
    
    @field_validator("numero", mode="before")
    @classmethod
    def strip_strings(cls, v: str) -> str:
        return v.strip()


class GuiaRemisionCreate(GuiaRemisionBase):
    pass


class GuiaRemisionRead(GuiaRemisionBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_guia: int
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None


# Resolver forward references
SalidaContenedorRead.model_rebuild()