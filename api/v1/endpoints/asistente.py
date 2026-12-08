"""Authenticated help assistant for SUNSHINE CONTROL."""
from typing import Literal

import httpx
from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from config import settings
from core.dependencies import get_current_token_data
from core.logging_config import get_logger

router = APIRouter()
logger = get_logger(__name__)


class ConversationTurn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=2000)


class AssistantQuestion(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    history: list[ConversationTurn] = Field(default_factory=list, max_length=10)


class AssistantAnswer(BaseModel):
    answer: str
    mode: Literal["ai", "guide"]


class AssistantStatus(BaseModel):
    mode: Literal["ai", "guide"]


SYSTEM_PROMPT = """Eres el asistente de ayuda de SUNSHINE CONTROL, una aplicación interna para operaciones de transporte y contenedores.
Responde en español claro y breve. Ayuda a navegar y usar estos módulos: Dashboard, Portería, Movimientos de contenedores, Movimientos de unidades (camionetas propias, un chofer por cada ciclo de ingreso/salida), Contenedores, Choferes (nombres, apellidos y brevete), Visitantes, Patio, Reportes, Usuarios y Configuración.
Un contenedor nuevo se registra ingresando su código. Los movimientos de contenedores guardan los datos del viaje. Las fotos de camionetas son opcionales en ingresos y salidas, únicamente para vehículos de planta; para adjuntar una foto de ingreso se necesita una observación de condición.
No inventes datos de la operación ni afirmes que cambiaste registros. No pidas ni reveles contraseñas, tokens o claves. Si no sabes cómo resolver algo específico de la cuenta, indica el módulo adecuado y sugiere consultar a un administrador."""


def local_help(question: str) -> str:
    text = question.casefold()
    if any(term in text for term in ("contenedor", "container")):
        return "Para registrar el código, abre Contenedores. Para anotar un viaje y su carga, abre Movimientos de contenedores."
    if any(term in text for term in ("camioneta", "unidad", "vehículo", "vehiculo", "chofer", "conductor")):
        return "Las camionetas propias se administran en Unidades de planta. Registra cada entrada y salida en Movimientos de unidades; puedes asignar un chofer diferente en cada ciclo."
    if any(term in text for term in ("foto", "imagen")):
        return "En **Movimientos de unidades**, selecciona una imagen opcional al registrar el ingreso o la salida. Las imágenes admitidas son JPEG, PNG y WebP, hasta 10 MB. Para una foto de ingreso también debes registrar la observación de condición."
    if any(term in text for term in ("contraseña", "contrasena", "password", "clave")):
        return "Puedes cambiar tu contraseña en Configuración. Si no puedes iniciar sesión, utiliza la opción de recuperación de contraseña de la pantalla de acceso. No compartas tu contraseña en el chat."
    if any(term in text for term in ("permiso", "acceso", "usuario", "rol")):
        return "Las cuentas y perfiles se administran en Usuarios. Si tu cuenta no puede abrir un módulo, solicita al administrador que revise el perfil y sus permisos."
    if any(term in text for term in ("reporte", "dashboard", "indicador", "estadística", "estadistica")):
        return "El Dashboard resume los registros operativos. Reportes permite revisar y exportar información; el acceso depende del permiso reporte:read."
    if any(term in text for term in ("patio", "estado", "retenido", "despachado")):
        return "Abre Patio para revisar qué recursos están dentro de planta y actualizar su estado o ubicación, según los permisos de tu perfil."
    return "Puedo orientarte sobre el uso de los módulos y sus procesos. Para responder preguntas abiertas con IA generativa, el administrador debe configurar AI_API_KEY en el archivo .env y reiniciar la API."


@router.post("/preguntar", response_model=AssistantAnswer, summary="Consultar al asistente de ayuda")
async def ask_assistant(
    request: AssistantQuestion,
    _user=Depends(get_current_token_data),
) -> AssistantAnswer:
    if not settings.ai_api_key:
        return AssistantAnswer(answer=local_help(request.question), mode="guide")

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend({"role": turn.role, "content": turn.content} for turn in request.history[-8:])
    messages.append({"role": "user", "content": request.question.strip()})
    try:
        async with httpx.AsyncClient(timeout=settings.ai_timeout_seconds) as client:
            response = await client.post(
                f"{settings.ai_base_url.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.ai_api_key}"},
                json={"model": settings.ai_model, "messages": messages, "temperature": 0.3, "max_tokens": 500},
            )
            response.raise_for_status()
            answer = response.json()["choices"][0]["message"]["content"]
        return AssistantAnswer(answer=str(answer).strip(), mode="ai")
    except (httpx.HTTPError, KeyError, IndexError, TypeError, ValueError) as exc:
        logger.warning("El asistente IA no pudo completar la consulta: %s", type(exc).__name__)
        return AssistantAnswer(answer=local_help(request.question), mode="guide")


@router.get("/estado", response_model=AssistantStatus, summary="Estado del asistente")
async def assistant_status(_user=Depends(get_current_token_data)) -> AssistantStatus:
    return AssistantStatus(mode="ai" if settings.ai_api_key else "guide")
