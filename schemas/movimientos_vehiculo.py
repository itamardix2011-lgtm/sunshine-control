"""
Schemas Pydantic para ingresos, salidas y fotos de vehículos
"""
from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Optional
from datetime import datetime
from models.enums import EstadoVisita, TipoMimeFoto


class IngresoVehiculoBase(BaseModel):
    id_vehiculo: int = Field(..., gt=0)
    id_chofer: int = Field(..., gt=0)
    ingresado_en: datetime = Field(..., description="Timestamp con timezone")
    procedencia: str = Field(..., min_length=1, max_length=160)
    observacion_condicion: Optional[str] = Field(None, description="Requerido para fotos PLANTA")
    
    @field_validator("procedencia", "observacion_condicion", mode="before")
    @classmethod
    def strip_optional(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v else v


class IngresoVehiculoCreate(IngresoVehiculoBase):
    pass


class IngresoVehiculoRead(IngresoVehiculoBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_ingreso: int
    estado: EstadoVisita = EstadoVisita.DENTRO
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None
    
    # Relaciones expandidas
    vehiculo_placa: Optional[str] = None
    chofer_brevete: Optional[str] = None
    chofer_nombre: Optional[str] = None


class SalidaVehiculoBase(BaseModel):
    id_ingreso: int = Field(..., gt=0, description="Debe ser un ingreso con estado DENTRO")
    id_chofer: int = Field(..., gt=0)
    salido_en: datetime = Field(..., description="Timestamp con timezone, >= ingresado_en")
    destino: str = Field(..., min_length=1, max_length=160)
    observacion: Optional[str] = None
    
    @field_validator("destino", "observacion", mode="before")
    @classmethod
    def strip_optional(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v else v


class SalidaVehiculoCreate(SalidaVehiculoBase):
    pass


class SalidaVehiculoRead(SalidaVehiculoBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_salida: int
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None
    
    # Relaciones expandidas
    vehiculo_placa: Optional[str] = None
    chofer_brevete: Optional[str] = None
    ingreso_ingresado_en: Optional[datetime] = None


class FotoIngresoBase(BaseModel):
    id_ingreso: int = Field(..., gt=0, description="Debe ser ingreso de vehículo PLANTA con observación")
    ruta_archivo: str = Field(..., min_length=1, max_length=255)
    tipo_mime: TipoMimeFoto
    tamano_bytes: int = Field(..., gt=0, le=10_485_760, description="Máx 10MB")
    hash_sha256: str = Field(..., min_length=64, max_length=64, pattern=r"^[0-9a-f]{64}$")
    registrada_por: Optional[str] = Field(None, max_length=120)
    
    @field_validator("ruta_archivo", "registrada_por", mode="before")
    @classmethod
    def strip_optional(cls, v: Optional[str]) -> Optional[str]:
        return v.strip() if v else v


class FotoIngresoCreate(FotoIngresoBase):
    pass


class FotoIngresoRead(FotoIngresoBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_foto: int
    id_salida: Optional[int] = None
    evento: str = "INGRESO"
    tomada_en: datetime
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None
    
    # Relaciones expandidas
    vehiculo_placa: Optional[str] = None
    chofer_brevete: Optional[str] = None
    ingreso_ingresado_en: Optional[datetime] = None
