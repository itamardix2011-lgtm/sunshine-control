"""Private object storage adapters used by the vehicle photo API."""
from urllib.parse import quote

import httpx

from config import settings


def is_supabase_path(path: str) -> bool:
    return path.startswith("supabase://")


def supabase_path(bucket: str, key: str) -> str:
    return f"supabase://{bucket}/{key}"


def parse_supabase_path(path: str) -> tuple[str, str]:
    if not path.startswith("supabase://"):
        raise ValueError("Ruta de archivo Supabase inválida")
    object_path = path.removeprefix("supabase://")
    bucket, _, key = object_path.partition("/")
    if not bucket or not key:
        raise ValueError("Ruta de archivo Supabase inválida")
    return bucket, key


def _headers() -> dict[str, str]:
    key = settings.supabase_service_role_key
    if not settings.supabase_url or not key:
        raise RuntimeError("El almacenamiento Supabase no está configurado")
    return {
        "Authorization": f"Bearer {key}",
        "apikey": key,
    }


def _object_url(bucket: str, key: str) -> str:
    base_url = (settings.supabase_url or "").rstrip("/")
    return f"{base_url}/storage/v1/object/{quote(bucket, safe='')}/{quote(key, safe='/')}"


async def upload_supabase_object(key: str, content: bytes, content_type: str) -> str:
    bucket = settings.supabase_storage_bucket
    headers = {**_headers(), "Content-Type": content_type, "x-upsert": "false"}
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(_object_url(bucket, key), headers=headers, content=content)
    if response.is_error:
        raise RuntimeError(f"Supabase Storage rechazó la carga (HTTP {response.status_code})")
    return supabase_path(bucket, key)


async def download_supabase_object(path: str) -> bytes:
    bucket, key = parse_supabase_path(path)
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(_object_url(bucket, key), headers=_headers())
    if response.is_error:
        raise RuntimeError(f"No se pudo leer el archivo de Supabase Storage (HTTP {response.status_code})")
    return response.content


async def delete_supabase_object(path: str) -> None:
    bucket, key = parse_supabase_path(path)
    url = f"{(settings.supabase_url or '').rstrip('/')}/storage/v1/object/{quote(bucket, safe='')}"
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.delete(url, headers=_headers(), json={"prefixes": [key]})
    if response.is_error:
        raise RuntimeError(f"No se pudo eliminar el archivo de Supabase Storage (HTTP {response.status_code})")
