"""Schemas del formulario de registro operativo de contenedores."""
from datetime import date, time, datetime
import re
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator


FRESH_CONTENT_CANONICAL = "MANGO FRESCO"
SAKURA_TRANSPORT_CANONICAL = "TRANSPORTES SAKURA EIRL"
EXPORT_MOTIVO = "EXPORTACIÓN"
TRANSFER_MOTIVO = "TRASLADO"


def normalize_motivo(value: Optional[str]) -> str:
    """Solo se admiten dos motivos; cualquier otro valor se guarda como EXPORTACIÓN."""
    if value and re.search(r"traslado", value, flags=re.IGNORECASE):
        return TRANSFER_MOTIVO
    return EXPORT_MOTIVO


def normalize_fresh_content(value: Optional[str]) -> Optional[str]:
    if value and re.search(r"\bfrescos?\b", value, flags=re.IGNORECASE):
        return FRESH_CONTENT_CANONICAL
    return value


def normalize_transport_company(value: Optional[str]) -> Optional[str]:
    if value and re.search(r"\bsakura\b", value, flags=re.IGNORECASE):
        return SAKURA_TRANSPORT_CANONICAL
    return value


class RegistroContenedorBase(BaseModel):
    fecha: date
    codigo_contenedor: str = Field(..., min_length=1, max_length=30)
    hora_ingreso: Optional[time] = None
    hora_salida: Optional[time] = None
    motivo: Optional[str] = Field(None, max_length=255)
    id_chofer: Optional[int] = Field(None, gt=0)
    conductor: Optional[str] = Field(None, max_length=240)
    brevete: Optional[str] = Field(None, max_length=40)
    placa_tracto: Optional[str] = Field(None, max_length=15)
    placa_carreta: Optional[str] = Field(None, max_length=15)
    marca: Optional[str] = Field(None, max_length=80)
    empresa_transportista: Optional[str] = Field(None, max_length=160)
    guia_transportista: Optional[str] = Field(None, max_length=40)
    guia_sunshine: Optional[str] = Field(None, max_length=40)
    nave: Optional[str] = Field(None, max_length=120)
    precinto_sunshine: Optional[str] = Field(None, max_length=80)
    precinto_senasa: Optional[str] = Field(None, max_length=80)
    precinto_aphis: Optional[str] = Field(None, max_length=80)
    contenido: Optional[str] = Field(None, max_length=120)
    destino: Optional[str] = Field(None, max_length=160)
    observacion: Optional[str] = None
    estado: Literal["PATIO", "DESPACHADO", "RETENIDO"] = "PATIO"
    nota_estado: Optional[str] = Field(None, max_length=500)

    @field_validator(
        "codigo_contenedor", "motivo", "conductor", "brevete", "placa_tracto", "placa_carreta", "marca",
        "empresa_transportista", "guia_transportista", "guia_sunshine", "nave",
        "precinto_sunshine", "precinto_senasa", "precinto_aphis", "contenido", "destino",
        "observacion", "nota_estado", mode="before"
    )
    @classmethod
    def clean_text(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned.upper() or None

    @field_validator("codigo_contenedor", mode="after")
    @classmethod
    def uppercase_container_code(cls, value: Optional[str]) -> Optional[str]:
        return value.upper() if value else value

    @field_validator("placa_tracto", "placa_carreta", mode="after")
    @classmethod
    def uppercase_plates(cls, value: Optional[str]) -> Optional[str]:
        return value.upper() if value else value

    @field_validator("contenido", mode="after")
    @classmethod
    def canonicalize_fresh_content(cls, value: Optional[str]) -> Optional[str]:
        return normalize_fresh_content(value)

    @field_validator("empresa_transportista", mode="after")
    @classmethod
    def canonicalize_sakura(cls, value: Optional[str]) -> Optional[str]:
        return normalize_transport_company(value)

    @field_validator("motivo", mode="after")
    @classmethod
    def canonicalize_motivo(cls, value: Optional[str]) -> str:
        return normalize_motivo(value)


class RegistroContenedorCreate(RegistroContenedorBase):
    pass


class RegistroContenedorRead(RegistroContenedorBase):
    model_config = ConfigDict(from_attributes=True)

    id_registro: int
    codigo_contenedor: Optional[str] = None
    id_contenedor: Optional[int] = None
    creado_en: Optional[datetime] = None
    actualizado_en: Optional[datetime] = None


class RegistroContenedorPage(BaseModel):
    items: list[RegistroContenedorRead]
    total: int
    page: int
    page_size: int
    en_patio: int
    despachados: int
    retenidos: int
