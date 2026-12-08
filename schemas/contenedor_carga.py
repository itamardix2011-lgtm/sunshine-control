"""Schemas para el registro simple de contenedores de carga."""
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ContenedorCargaCreate(BaseModel):
    codigo: str = Field(..., min_length=1, max_length=30, description="Código visible del contenedor")

    @field_validator("codigo", mode="before")
    @classmethod
    def normalize_code(cls, value: str) -> str:
        return value.strip().upper()


class ContenedorCargaRead(ContenedorCargaCreate):
    model_config = ConfigDict(from_attributes=True)

    id_contenedor_carga: int
    creado_en: datetime
    actualizado_en: datetime
