"""
Schemas Pydantic para choferes y vehículos
"""
from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator
from typing import Optional
from datetime import datetime
from models.enums import EstadoVisita, CategoriaVehiculoNombre, TipoVehiculoNombre


class ChoferBase(BaseModel):
    brevete: str = Field(..., min_length=1, max_length=40, description="Número de brevete")
    nombres: str = Field(..., min_length=1, max_length=120)
    apellidos: str = Field(..., min_length=1, max_length=120)
    
    @field_validator("brevete", "nombres", "apellidos", mode="before")
    @classmethod
    def strip_strings(cls, v: str) -> str:
        return v.strip()


class ChoferCreate(ChoferBase):
    pass


class ChoferUpdate(BaseModel):
    brevete: Optional[str] = Field(None, min_length=1, max_length=40)
    nombres: Optional[str] = Field(None, min_length=1, max_length=120)
    apellidos: Optional[str] = Field(None, min_length=1, max_length=120)
    activo: Optional[bool] = None


class ChoferRead(ChoferBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_chofer: int
    activo: bool = True
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None
    
    # password_hash NO se expone en la respuesta
    
    @computed_field(return_type=str)
    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}"


class VehiculoBase(BaseModel):
    id_tipo_vehiculo: int = Field(..., gt=0, description="FK a tipos_vehiculo")
    id_categoria: int = Field(..., gt=0, description="FK a categorias_vehiculo")
    placa: str = Field(..., min_length=1, max_length=15, description="Placa en mayúsculas")
    marca: str = Field(..., min_length=1, max_length=80)
    modelo: str = Field(..., min_length=1, max_length=80)
    
    @field_validator("placa", mode="before")
    @classmethod
    def upper_placa(cls, v: str) -> str:
        return v.strip().upper()
    
    @field_validator("marca", "modelo", mode="before")
    @classmethod
    def strip_strings(cls, v: str) -> str:
        return v.strip()


class VehiculoCreate(VehiculoBase):
    pass


class VehiculoUpdate(BaseModel):
    id_tipo_vehiculo: Optional[int] = Field(None, gt=0)
    id_categoria: Optional[int] = Field(None, gt=0)
    placa: Optional[str] = Field(None, min_length=1, max_length=15)
    marca: Optional[str] = Field(None, min_length=1, max_length=80)
    modelo: Optional[str] = Field(None, min_length=1, max_length=80)


class VehiculoRead(VehiculoBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_vehiculo: int
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None
    
    # Relaciones expandidas (opcional, para responses detallados)
    tipo_vehiculo_nombre: Optional[TipoVehiculoNombre] = None
    categoria_nombre: Optional[CategoriaVehiculoNombre] = None
    estado_actual: Optional[EstadoVisita] = None


class VehiculoConEstado(VehiculoRead):
    """Vehículo con su estado actual derivado (para listados)"""
    # FUERA no está en el enum de BD (solo DENTRO/SALIO), usamos string para vista derivada
    estado_actual: str = "FUERA"
