"""
Endpoints de Fotos de Ingreso (solo vehículos PLANTA)
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, status, UploadFile, File, Form
from fastapi.responses import FileResponse, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from database import get_async_session
from models.movimientos_vehiculo import FotoIngresoVehiculo, IngresoVehiculo, SalidaVehiculo
from models.personas_vehiculos import Vehiculo, Chofer
from schemas.movimientos_vehiculo import FotoIngresoCreate, FotoIngresoRead
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, BusinessRuleException, ConflictException
from core.logging_config import log_audit, get_logger
from config import settings
from core.object_storage import delete_supabase_object, download_supabase_object, is_supabase_path, upload_supabase_object
import hashlib
import os
from pathlib import Path

router = APIRouter()
logger = get_logger(__name__)

# Configuración de almacenamiento
STORAGE_PATH = Path(settings.storage_local_path)
if settings.storage_type.lower() != "supabase":
    STORAGE_PATH.mkdir(parents=True, exist_ok=True)

ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB


@router.get(
    "",
    response_model=list[FotoIngresoRead],
    summary="Listar fotos de ingresos",
    dependencies=[Depends(require_permissions("foto:read"))]
)
async def list_fotos(
    ingreso_id: Optional[int] = Query(None, description="Filtrar por ingreso"),
    salida_id: Optional[int] = Query(None, description="Filtrar por salida"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(FotoIngresoVehiculo).options(
        selectinload(FotoIngresoVehiculo.ingreso).selectinload(IngresoVehiculo.vehiculo),
        selectinload(FotoIngresoVehiculo.ingreso).selectinload(IngresoVehiculo.chofer),
    ).order_by(FotoIngresoVehiculo.tomada_en.desc())
    
    if ingreso_id:
        stmt = stmt.where(FotoIngresoVehiculo.id_ingreso == ingreso_id)
    if salida_id:
        stmt = stmt.where(FotoIngresoVehiculo.id_salida == salida_id)
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post(
    "",
    response_model=FotoIngresoRead,
    status_code=status.HTTP_201_CREATED,
    summary="Subir foto de ingreso",
    description="""
Sube una foto asociada a un ingreso de vehículo.

Reglas de negocio (validados en BD):
- El ingreso debe ser de un vehículo categoría PLANTA
- El ingreso debe tener observacion_condicion registrada
- Tipos MIME permitidos: JPEG, PNG, WebP
- Tamaño máximo: 10MB
- Se calcula y almacena hash SHA-256 para integridad
""",
    dependencies=[Depends(require_permissions("foto:create"))]
)
async def upload_foto(
    ingreso_id: int = Form(..., description="ID del ingreso de vehículo"),
    evento: str = Form("INGRESO", description="Evento asociado: INGRESO o SALIDA"),
    salida_id: Optional[int] = Form(None, description="ID de la salida, requerido para evento SALIDA"),
    file: UploadFile = File(..., description="Archivo de imagen"),
    registrada_por: Optional[str] = Form(None, description="Operador que registra"),
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar ingreso existe
    stmt = select(IngresoVehiculo).options(
        selectinload(IngresoVehiculo.vehiculo).selectinload(Vehiculo.categoria)
    ).where(IngresoVehiculo.id_ingreso == ingreso_id)
    result = await session.execute(stmt)
    ingreso = result.scalar_one_or_none()
    
    if not ingreso:
        raise NotFoundException("Ingreso de vehículo", ingreso_id)

    evento = evento.strip().upper()
    salida = None
    if evento not in {"INGRESO", "SALIDA"}:
        raise BusinessRuleException("El evento de la foto debe ser INGRESO o SALIDA")
    if evento == "SALIDA":
        if salida_id is None:
            raise BusinessRuleException("La foto de salida requiere el ID de la salida")
        salida = await session.get(SalidaVehiculo, salida_id)
        if not salida or salida.id_ingreso != ingreso_id:
            raise NotFoundException("Salida asociada al ingreso", salida_id)
    elif salida_id is not None:
        raise BusinessRuleException("No se debe enviar una salida para una foto de ingreso")
    
    # Validar archivo
    if file.content_type not in ALLOWED_MIME_TYPES:
        raise BusinessRuleException(
            f"Tipo de archivo no permitido. Permitidos: {', '.join(ALLOWED_MIME_TYPES)}"
        )
    
    # Leer archivo y validar tamaño
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise BusinessRuleException(f"Archivo muy grande. Máximo: {MAX_FILE_SIZE // (1024*1024)}MB")
    
    if len(content) == 0:
        raise BusinessRuleException("Archivo vacío")
    
    # Calcular hash SHA-256
    file_hash = hashlib.sha256(content).hexdigest()
    
    # Verificar duplicado por hash
    stmt = select(FotoIngresoVehiculo).where(FotoIngresoVehiculo.hash_sha256 == file_hash)
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException("Ya existe una foto idéntica (mismo hash SHA-256)")
    
    # Generar nombre de archivo único
    import uuid
    ext = file.filename.split(".")[-1].lower() if "." in file.filename else "jpg"
    filename = f"{uuid.uuid4().hex}.{ext}"
    file_path = STORAGE_PATH / filename

    if settings.storage_type.lower() == "supabase":
        stored_path = await upload_supabase_object(filename, content, file.content_type)
    else:
        with open(file_path, "wb") as f:
            f.write(content)
        stored_path = str(file_path)
    
    # Crear registro en BD
    foto = FotoIngresoVehiculo(
        id_ingreso=ingreso_id,
        id_salida=salida.id_salida if salida else None,
        evento=evento,
        ruta_archivo=stored_path,
        tipo_mime=file.content_type,
        tamano_bytes=len(content),
        hash_sha256=file_hash,
        registrada_por=registrada_por or current_user.nombre_completo,
    )
    
    try:
        session.add(foto)
        await session.flush()
        await session.commit()
    except Exception:
        await session.rollback()
        if is_supabase_path(stored_path):
            try:
                await delete_supabase_object(stored_path)
            except Exception:
                logger.exception("No se pudo limpiar la foto huérfana de Supabase Storage")
        elif file_path.exists():
            file_path.unlink()
        raise
    
    # Recargar con relaciones
    await session.refresh(foto, ["ingreso"])
    await session.refresh(foto.ingreso, ["vehiculo", "chofer"])
    
    log_audit(logger, "CREATE", "foto_vehiculo", foto.id_foto, current_user.id_chofer,
              {
                  "ingreso_id": ingreso_id,
                  "salida_id": salida.id_salida if salida else None,
                  "evento": evento,
                  "vehiculo_placa": ingreso.vehiculo.placa if ingreso.vehiculo else "N/A",
                  "archivo": filename,
                  "tamano_bytes": len(content),
                  "hash": file_hash[:16] + "...",
              })
    
    return foto


@router.get(
    "/{foto_id}",
    response_model=FotoIngresoRead,
    summary="Obtener metadata de foto",
    dependencies=[Depends(require_permissions("foto:read"))]
)
async def get_foto(
    foto_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(FotoIngresoVehiculo).options(
        selectinload(FotoIngresoVehiculo.ingreso).selectinload(IngresoVehiculo.vehiculo),
        selectinload(FotoIngresoVehiculo.ingreso).selectinload(IngresoVehiculo.chofer),
    ).where(FotoIngresoVehiculo.id_foto == foto_id)
    
    result = await session.execute(stmt)
    foto = result.scalar_one_or_none()
    
    if not foto:
        raise NotFoundException("Foto", foto_id)
    
    return foto


@router.get(
    "/{foto_id}/download",
    summary="Descargar archivo de foto",
    dependencies=[Depends(require_permissions("foto:read"))]
)
async def download_foto(
    foto_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(FotoIngresoVehiculo).where(FotoIngresoVehiculo.id_foto == foto_id)
    result = await session.execute(stmt)
    foto = result.scalar_one_or_none()
    
    if not foto:
        raise NotFoundException("Foto", foto_id)
    
    if is_supabase_path(foto.ruta_archivo):
        content = await download_supabase_object(foto.ruta_archivo)
        return Response(
            content=content,
            media_type=foto.tipo_mime,
            headers={"Content-Disposition": f'attachment; filename="foto_{foto.evento.lower()}_{foto.id_ingreso}_{foto.id_foto}"'},
        )

    file_path = Path(foto.ruta_archivo)
    if not file_path.exists():
        raise NotFoundException("Archivo físico", foto.ruta_archivo)
    
    return FileResponse(
        path=file_path,
        media_type=foto.tipo_mime,
        filename=f"foto_{foto.evento.lower()}_{foto.id_ingreso}_{foto.id_foto}{file_path.suffix}"
    )


@router.delete(
    "/{foto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar foto",
    description="Elimina el registro y el archivo físico",
    dependencies=[Depends(require_permissions("foto:delete"))]
)
async def delete_foto(
    foto_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(FotoIngresoVehiculo).where(FotoIngresoVehiculo.id_foto == foto_id)
    result = await session.execute(stmt)
    foto = result.scalar_one_or_none()
    
    if not foto:
        raise NotFoundException("Foto", foto_id)
    
    stored_path = foto.ruta_archivo
    file_path = Path(stored_path) if not is_supabase_path(stored_path) else None
    ingreso_id = foto.id_ingreso
    await session.delete(foto)
    await session.commit()

    if is_supabase_path(stored_path):
        try:
            await delete_supabase_object(stored_path)
        except Exception:
            logger.exception("No se pudo eliminar la foto de Supabase Storage", extra={"foto_id": foto_id})
    elif file_path and file_path.exists():
        file_path.unlink()
    
    log_audit(logger, "DELETE", "foto_ingreso", foto_id, current_user.id_chofer,
              {"ingreso_id": ingreso_id, "archivo_eliminado": stored_path})


@router.get(
    "/ingreso/{ingreso_id}/galeria",
    response_model=list[FotoIngresoRead],
    summary="Galería de fotos de un ingreso",
    dependencies=[Depends(require_permissions("foto:read"))]
)
async def get_galeria_ingreso(
    ingreso_id: int,
    evento: Optional[str] = Query(None, description="Filtrar por INGRESO o SALIDA"),
    session: AsyncSession = Depends(get_async_session)
):
    """Obtiene todas las fotos de un ingreso ordenadas por fecha"""
    stmt = select(FotoIngresoVehiculo).where(
        FotoIngresoVehiculo.id_ingreso == ingreso_id
    ).order_by(FotoIngresoVehiculo.tomada_en)
    if evento:
        stmt = stmt.where(FotoIngresoVehiculo.evento == evento.strip().upper())
    
    result = await session.execute(stmt)
    return result.scalars().all()
