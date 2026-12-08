"""
Schemas Pydantic para catálogos
"""
from pydantic import BaseModel, ConfigDict, Field
from typing import Optional
from datetime import datetime
from models.enums import TipoVehiculoNombre, CategoriaVehiculoNombre, TipoNaveNombre


class TipoVehiculoBase(BaseModel):
    nombre: TipoVehiculoNombre = Field(..., description="CAMIONETA, CAMION, TRACTOR, REMOLQUE, AUTOMOVIL, MOTOCICLETA, OTRO")


class TipoVehiculoCreate(TipoVehiculoBase):
    pass


class TipoVehiculoRead(TipoVehiculoBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_tipo_vehiculo: int
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None


class CategoriaVehiculoBase(BaseModel):
    nombre: CategoriaVehiculoNombre = Field(..., description="PLANTA, INTERNO o EXTERNO")


class CategoriaVehiculoCreate(CategoriaVehiculoBase):
    pass


class CategoriaVehiculoRead(CategoriaVehiculoBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_categoria: int
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None


class NavieraBase(BaseModel):
    nombre: str = Field(..., min_length=1, max_length=120, description="Nombre de la naviera")


class NavieraCreate(NavieraBase):
    pass


class NavieraRead(NavieraBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_naviera: int
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None


class TipoNaveBase(BaseModel):
    nombre: TipoNaveNombre = Field(..., description="Pack en frescos o Nave de congelados")


class TipoNaveCreate(TipoNaveBase):
    pass


class TipoNaveRead(TipoNaveBase):
    model_config = ConfigDict(from_attributes=True)
    
    id_tipo_nave: int
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None