"""
Endpoints de Guías de Remisión
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from database import get_async_session
from models.contenedores import GuiaRemision, SalidaContenedor
from models.personas_vehiculos import Chofer
from schemas.contenedores import GuiaRemisionCreate, GuiaRemisionRead
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, ConflictException
from core.logging_config import log_audit, get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=list[GuiaRemisionRead],
    summary="Listar guías de remisión",
    dependencies=[Depends(require_permissions("guia:read"))]
)
async def list_guias_remision(
    salida_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(GuiaRemision).options(
        selectinload(GuiaRemision.salida).selectinload(SalidaContenedor.ingreso).selectinload(
            __import__("models.contenedores", fromlist=["IngresoContenedor"]).IngresoContenedor.contenedor
        ),
    ).order_by(GuiaRemision.id_guia.desc())
    
    if salida_id:
        stmt = stmt.where(GuiaRemision.id_salida == salida_id)
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post(
    "",
    response_model=GuiaRemisionRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar guía de remisión",
    description="""
Registra una guía de remisión para una salida de contenedor.

El número de guía debe ser único en todo el sistema (unique constraint BD).
""",
    dependencies=[Depends(require_permissions("guia:create"))]
)
async def create_guia_remision(
    data: GuiaRemisionCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar salida existe
    stmt = select(SalidaContenedor).where(SalidaContenedor.id_salida == data.id_salida)
    result = await session.execute(stmt)
    salida = result.scalar_one_or_none()
    
    if not salida:
        raise NotFoundException("Salida de contenedor", data.id_salida)
    
    # Verificar número único (BD valida, pero mejor mensaje)
    stmt = select(GuiaRemision).where(GuiaRemision.numero == data.numero.strip())
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(f"Ya existe guía de remisión con número '{data.numero}'")
    
    guia = GuiaRemision(
        id_salida=data.id_salida,
        numero=data.numero.strip(),
    )
    
    session.add(guia)
    await session.flush()
    await session.commit()
    
    log_audit(logger, "CREATE", "guia_remision", guia.id_guia, current_user.id_chofer,
              {"salida_id": data.id_salida, "numero": data.numero})
    return guia


@router.get(
    "/{guia_id}",
    response_model=GuiaRemisionRead,
    summary="Obtener guía por ID",
    dependencies=[Depends(require_permissions("guia:read"))]
)
async def get_guia_remision(
    guia_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(GuiaRemision).options(
        selectinload(GuiaRemision.salida),
    ).where(GuiaRemision.id_guia == guia_id)
    
    result = await session.execute(stmt)
    guia = result.scalar_one_or_none()
    
    if not guia:
        raise NotFoundException("Guía de remisión", guia_id)
    
    return guia


@router.put(
    "/{guia_id}",
    response_model=GuiaRemisionRead,
    summary="Actualizar número de guía",
    dependencies=[Depends(require_permissions("guia:update"))]
)
async def update_guia_remision(
    guia_id: int,
    numero: str,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(GuiaRemision).where(GuiaRemision.id_guia == guia_id)
    result = await session.execute(stmt)
    guia = result.scalar_one_or_none()
    
    if not guia:
        raise NotFoundException("Guía de remisión", guia_id)
    
    # Verificar duplicado
    stmt = select(GuiaRemision).where(
        GuiaRemision.numero == numero.strip(),
        GuiaRemision.id_guia != guia_id
    )
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(f"Ya existe guía con número '{numero}'")
    
    guia.numero = numero.strip()
    await session.commit()
    
    log_audit(logger, "UPDATE", "guia_remision", guia_id, current_user.id_chofer,
              {"numero_nuevo": numero})
    return guia


@router.delete(
    "/{guia_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar guía de remisión",
    dependencies=[Depends(require_permissions("guia:delete"))]
)
async def delete_guia_remision(
    guia_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(GuiaRemision).where(GuiaRemision.id_guia == guia_id)
    result = await session.execute(stmt)
    guia = result.scalar_one_or_none()
    
    if not guia:
        raise NotFoundException("Guía de remisión", guia_id)
    
    salida_id = guia.id_salida
    numero = guia.numero
    
    await session.delete(guia)
    await session.commit()
    
    log_audit(logger, "DELETE", "guia_remision", guia_id, current_user.id_chofer,
              {"salida_id": salida_id, "numero": numero})