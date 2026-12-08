"""
Endpoints de Ingresos de Contenedor
"""
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from database import get_async_session
from models.contenedores import IngresoContenedor, Contenedor
from models.personas_vehiculos import Chofer
from schemas.contenedores import IngresoContenedorCreate, IngresoContenedorRead
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, ConflictException, BusinessRuleException
from core.logging_config import log_audit, get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=list[IngresoContenedorRead],
    summary="Listar ingresos de contenedor",
    dependencies=[Depends(require_permissions("ingreso_contenedor:read"))]
)
async def list_ingresos_contenedor(
    contenedor_id: Optional[int] = Query(None),
    chofer_id: Optional[int] = Query(None),
    estado: Optional[str] = Query(None, description="DENTRO, SALIO"),
    fecha_desde: Optional[datetime] = Query(None),
    fecha_hasta: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(IngresoContenedor).options(
        selectinload(IngresoContenedor.contenedor),
        selectinload(IngresoContenedor.chofer),
        selectinload(IngresoContenedor.salida),
    ).order_by(IngresoContenedor.ingresado_en.desc())
    
    if contenedor_id:
        stmt = stmt.where(IngresoContenedor.id_contenedor == contenedor_id)
    if chofer_id:
        stmt = stmt.where(IngresoContenedor.id_chofer == chofer_id)
    if estado:
        stmt = stmt.where(IngresoContenedor.estado == estado)
    if fecha_desde:
        stmt = stmt.where(IngresoContenedor.ingresado_en >= fecha_desde)
    if fecha_hasta:
        stmt = stmt.where(IngresoContenedor.ingresado_en <= fecha_hasta)
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post(
    "",
    response_model=IngresoContenedorRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar ingreso de contenedor",
    description="""
Registra un nuevo ingreso de contenedor.

Reglas:
- El contenedor no debe tener otro ingreso en estado DENTRO (índice parcial en BD)
- El chofer debe existir
""",
    dependencies=[Depends(require_permissions("ingreso_contenedor:create"))]
)
async def create_ingreso_contenedor(
    data: IngresoContenedorCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar contenedor
    stmt = select(Contenedor).where(Contenedor.id_contenedor == data.id_contenedor)
    result = await session.execute(stmt)
    contenedor = result.scalar_one_or_none()
    if not contenedor:
        raise NotFoundException("Contenedor", data.id_contenedor)
    
    # Verificar chofer
    stmt = select(Chofer).where(Chofer.id_chofer == data.id_chofer)
    result = await session.execute(stmt)
    chofer = result.scalar_one_or_none()
    if not chofer:
        raise NotFoundException("Chofer", data.id_chofer)
    
    # Verificar que no hay ingreso abierto (BD valida con índice parcial)
    from models.enums import EstadoVisita
    stmt = select(IngresoContenedor).where(
        IngresoContenedor.id_contenedor == data.id_contenedor,
        IngresoContenedor.estado == EstadoVisita.DENTRO
    )
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(
            f"El contenedor {contenedor.placa_tracto}/{contenedor.placa_carreta} ya tiene un ingreso abierto"
        )
    
    ingreso = IngresoContenedor(
        id_contenedor=data.id_contenedor,
        id_chofer=data.id_chofer,
        ingresado_en=data.ingresado_en,
        observacion=data.observacion.strip() if data.observacion else None,
        estado=EstadoVisita.DENTRO,
    )
    
    session.add(ingreso)
    await session.flush()
    await session.commit()
    
    await session.refresh(ingreso, ["contenedor", "chofer"])
    
    log_audit(logger, "CREATE", "ingreso_contenedor", ingreso.id_ingreso, current_user.id_chofer,
              {
                  "contenedor_id": contenedor.id_contenedor,
                  "placa_tracto": contenedor.placa_tracto,
                  "placa_carreta": contenedor.placa_carreta,
                  "chofer_id": chofer.id_chofer,
              })
    return ingreso


@router.get(
    "/{ingreso_id}",
    response_model=IngresoContenedorRead,
    summary="Obtener ingreso por ID",
    dependencies=[Depends(require_permissions("ingreso_contenedor:read"))]
)
async def get_ingreso_contenedor(
    ingreso_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(IngresoContenedor).options(
        selectinload(IngresoContenedor.contenedor),
        selectinload(IngresoContenedor.chofer),
        selectinload(IngresoContenedor.salida),
    ).where(IngresoContenedor.id_ingreso == ingreso_id)
    
    result = await session.execute(stmt)
    ingreso = result.scalar_one_or_none()
    
    if not ingreso:
        raise NotFoundException("Ingreso de contenedor", ingreso_id)
    
    return ingreso


@router.put(
    "/{ingreso_id}",
    response_model=IngresoContenedorRead,
    summary="Actualizar ingreso (solo observación)",
    dependencies=[Depends(require_permissions("ingreso_contenedor:update"))]
)
async def update_ingreso_contenedor(
    ingreso_id: int,
    observacion: Optional[str] = None,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(IngresoContenedor).where(IngresoContenedor.id_ingreso == ingreso_id)
    result = await session.execute(stmt)
    ingreso = result.scalar_one_or_none()
    
    if not ingreso:
        raise NotFoundException("Ingreso de contenedor", ingreso_id)
    
    if ingreso.estado != "DENTRO":
        raise BusinessRuleException("Solo se pueden modificar ingresos en estado DENTRO")
    
    if observacion is not None:
        ingreso.observacion = observacion.strip() if observacion else None
    
    await session.commit()
    
    log_audit(logger, "UPDATE", "ingreso_contenedor", ingreso_id, current_user.id_chofer)
    
    await session.refresh(ingreso, ["contenedor", "chofer"])
    return ingreso


@router.delete(
    "/{ingreso_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar ingreso (solo si DENTRO y sin salida)",
    dependencies=[Depends(require_permissions("ingreso_contenedor:delete"))]
)
async def delete_ingreso_contenedor(
    ingreso_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(IngresoContenedor).where(IngresoContenedor.id_ingreso == ingreso_id)
    result = await session.execute(stmt)
    ingreso = result.scalar_one_or_none()
    
    if not ingreso:
        raise NotFoundException("Ingreso de contenedor", ingreso_id)
    
    if ingreso.estado != "DENTRO":
        raise BusinessRuleException("No se puede eliminar un ingreso que ya tiene salida")
    
    await session.delete(ingreso)
    await session.commit()
    
    log_audit(logger, "DELETE", "ingreso_contenedor", ingreso_id, current_user.id_chofer)


@router.get(
    "/abiertos/lista",
    response_model=list[IngresoContenedorRead],
    summary="Listar ingresos abiertos (estado DENTRO)",
    dependencies=[Depends(require_permissions("ingreso_contenedor:read"))]
)
async def list_ingresos_contenedor_abiertos(
    session: AsyncSession = Depends(get_async_session)
):
    from models.enums import EstadoVisita
    
    stmt = select(IngresoContenedor).options(
        selectinload(IngresoContenedor.contenedor),
        selectinload(IngresoContenedor.chofer),
    ).where(IngresoContenedor.estado == EstadoVisita.DENTRO).order_by(IngresoContenedor.ingresado_en)
    
    result = await session.execute(stmt)
    return result.scalars().all()