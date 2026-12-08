"""CRUD del catálogo de contenedores de carga."""
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import ConflictException, NotFoundException
from core.logging_config import get_logger, log_audit
from database import get_async_session
from models.contenedor_carga import ContenedorCarga
from models.registro_contenedor import RegistroContenedor
from schemas.contenedor_carga import ContenedorCargaCreate, ContenedorCargaRead

router = APIRouter()
logger = get_logger(__name__)


@router.get("", response_model=list[ContenedorCargaRead], summary="Listar códigos de contenedores", dependencies=[Depends(require_permissions("contenedor:read"))])
async def list_contenedores_carga(
    q: Optional[str] = Query(None, max_length=80),
    page_size: int = Query(100, ge=1, le=500),
    session: AsyncSession = Depends(get_async_session),
):
    stmt = select(ContenedorCarga).order_by(ContenedorCarga.codigo).limit(page_size)
    if q:
        stmt = stmt.where(ContenedorCarga.codigo.ilike(f"%{q.strip()}%"))
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post("", response_model=ContenedorCargaRead, status_code=status.HTTP_201_CREATED, summary="Registrar contenedor", dependencies=[Depends(require_permissions("contenedor:create"))])
async def create_contenedor_carga(
    data: ContenedorCargaCreate,
    current_user=Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    existing = await session.scalar(select(ContenedorCarga).where(ContenedorCarga.codigo == data.codigo))
    if existing:
        raise ConflictException(f"El contenedor {data.codigo} ya está registrado")
    item = ContenedorCarga(codigo=data.codigo)
    session.add(item)
    await session.commit()
    await session.refresh(item)
    actor = getattr(current_user, "username", getattr(current_user, "brevete", "sistema"))
    log_audit(logger, "CREATE", "contenedor_carga", item.id_contenedor_carga, actor, {"codigo": item.codigo})
    return item


@router.put("/{contenedor_id}", response_model=ContenedorCargaRead, summary="Actualizar código de contenedor", dependencies=[Depends(require_permissions("contenedor:update"))])
async def update_contenedor_carga(
    contenedor_id: int,
    data: ContenedorCargaCreate,
    current_user=Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    item = await session.get(ContenedorCarga, contenedor_id)
    if not item:
        raise NotFoundException("Contenedor", contenedor_id)
    duplicate = await session.scalar(select(ContenedorCarga).where(
        ContenedorCarga.codigo == data.codigo,
        ContenedorCarga.id_contenedor_carga != contenedor_id,
    ))
    if duplicate:
        raise ConflictException(f"El contenedor {data.codigo} ya está registrado")
    item.codigo = data.codigo
    await session.commit()
    await session.refresh(item)
    actor = getattr(current_user, "username", getattr(current_user, "brevete", "sistema"))
    log_audit(logger, "UPDATE", "contenedor_carga", item.id_contenedor_carga, actor, {"codigo": item.codigo})
    return item


@router.delete("/{contenedor_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Eliminar código de contenedor", dependencies=[Depends(require_permissions("contenedor:delete"))])
async def delete_contenedor_carga(
    contenedor_id: int,
    current_user=Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    item = await session.get(ContenedorCarga, contenedor_id)
    if not item:
        raise NotFoundException("Contenedor", contenedor_id)
    used = await session.scalar(select(RegistroContenedor.id_registro).where(
        RegistroContenedor.codigo_contenedor == item.codigo
    ).limit(1))
    if used:
        raise ConflictException("No se puede eliminar: el contenedor tiene movimientos asociados")
    actor = getattr(current_user, "username", getattr(current_user, "brevete", "sistema"))
    await session.delete(item)
    await session.commit()
    log_audit(logger, "DELETE", "contenedor_carga", contenedor_id, actor)
