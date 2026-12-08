"""
Endpoints de Salidas de Contenedor
"""
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload, joinedload

from database import get_async_session
from models.contenedores import SalidaContenedor, IngresoContenedor, Precinto, GuiaRemision
from models.catalogos import Naviera, TipoNave
from models.personas_vehiculos import Chofer
from models.contenedores import Contenedor
from schemas.contenedores import SalidaContenedorCreate, SalidaContenedorRead
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, ConflictException, BusinessRuleException
from core.logging_config import log_audit, get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=list[SalidaContenedorRead],
    summary="Listar salidas de contenedor",
    dependencies=[Depends(require_permissions("salida_contenedor:read"))]
)
async def list_salidas_contenedor(
    ingreso_id: Optional[int] = Query(None),
    naviera_id: Optional[int] = Query(None),
    tipo_nave_id: Optional[int] = Query(None),
    fecha_desde: Optional[datetime] = Query(None),
    fecha_hasta: Optional[datetime] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(SalidaContenedor).options(
        selectinload(SalidaContenedor.ingreso).selectinload(IngresoContenedor.contenedor),
        selectinload(SalidaContenedor.ingreso).selectinload(IngresoContenedor.chofer),
        selectinload(SalidaContenedor.naviera),
        selectinload(SalidaContenedor.tipo_nave),
        selectinload(SalidaContenedor.precintos),
        selectinload(SalidaContenedor.guias_remision),
    ).order_by(SalidaContenedor.salido_en.desc())
    
    if ingreso_id:
        stmt = stmt.where(SalidaContenedor.id_ingreso == ingreso_id)
    if naviera_id:
        stmt = stmt.where(SalidaContenedor.id_naviera == naviera_id)
    if tipo_nave_id:
        stmt = stmt.where(SalidaContenedor.id_tipo_nave == tipo_nave_id)
    if fecha_desde:
        stmt = stmt.where(SalidaContenedor.salido_en >= fecha_desde)
    if fecha_hasta:
        stmt = stmt.where(SalidaContenedor.salido_en <= fecha_hasta)
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post(
    "",
    response_model=SalidaContenedorRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar salida de contenedor",
    description="""
Registra la salida de un contenedor que está actualmente DENTRO.

Incluye: tipo de producto, destino, naviera, tipo de nave.
Al registrar, el ingreso pasa automáticamente a estado SALIO (trigger BD).
""",
    dependencies=[Depends(require_permissions("salida_contenedor:create"))]
)
async def create_salida_contenedor(
    data: SalidaContenedorCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar ingreso existe y está DENTRO
    stmt = select(IngresoContenedor).options(
        selectinload(IngresoContenedor.contenedor),
        selectinload(IngresoContenedor.chofer),
    ).where(IngresoContenedor.id_ingreso == data.id_ingreso)
    result = await session.execute(stmt)
    ingreso = result.scalar_one_or_none()
    
    if not ingreso:
        raise NotFoundException("Ingreso de contenedor", data.id_ingreso)
    
    if ingreso.estado != "DENTRO":
        raise BusinessRuleException(
            f"El ingreso {data.id_ingreso} no está en estado DENTRO (estado: {ingreso.estado})"
        )
    
    # Validar fecha
    if data.salido_en < ingreso.ingresado_en:
        raise BusinessRuleException("La salida no puede ser anterior al ingreso")
    
    # Verificar que no existe salida para este ingreso
    stmt = select(SalidaContenedor).where(SalidaContenedor.id_ingreso == data.id_ingreso)
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(f"Ya existe salida para el ingreso {data.id_ingreso}")
    
    # Validar naviera si se proporciona
    if data.id_naviera:
        stmt = select(Naviera).where(Naviera.id_naviera == data.id_naviera)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise NotFoundException("Naviera", data.id_naviera)
    
    # Validar tipo nave si se proporciona
    if data.id_tipo_nave:
        stmt = select(TipoNave).where(TipoNave.id_tipo_nave == data.id_tipo_nave)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise NotFoundException("TipoNave", data.id_tipo_nave)
    
    salida = SalidaContenedor(
        id_ingreso=data.id_ingreso,
        salido_en=data.salido_en,
        tipo_producto=data.tipo_producto.strip(),
        destino=data.destino.strip(),
        observacion=data.observacion.strip() if data.observacion else None,
        id_naviera=data.id_naviera,
        id_tipo_nave=data.id_tipo_nave,
    )
    
    session.add(salida)
    await session.flush()
    await session.commit()
    
    # Recargar con relaciones
    await session.refresh(salida, ["ingreso", "naviera", "tipo_nave", "precintos", "guias_remision"])
    await session.refresh(salida.ingreso, ["contenedor", "chofer"])
    
    log_audit(logger, "CREATE", "salida_contenedor", salida.id_salida, current_user.id_chofer,
              {
                  "ingreso_id": data.id_ingreso,
                  "contenedor": f"{ingreso.contenedor.placa_tracto}/{ingreso.contenedor.placa_carreta}",
                  "tipo_producto": data.tipo_producto,
                  "destino": data.destino,
                  "naviera_id": data.id_naviera,
                  "tipo_nave_id": data.id_tipo_nave,
              })
    return salida


@router.get(
    "/{salida_id}",
    response_model=SalidaContenedorRead,
    summary="Obtener salida por ID con precintos y guías",
    dependencies=[Depends(require_permissions("salida_contenedor:read"))]
)
async def get_salida_contenedor(
    salida_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(SalidaContenedor).options(
        selectinload(SalidaContenedor.ingreso).selectinload(IngresoContenedor.contenedor),
        selectinload(SalidaContenedor.ingreso).selectinload(IngresoContenedor.chofer),
        selectinload(SalidaContenedor.naviera),
        selectinload(SalidaContenedor.tipo_nave),
        selectinload(SalidaContenedor.precintos),
        selectinload(SalidaContenedor.guias_remision),
    ).where(SalidaContenedor.id_salida == salida_id)
    
    result = await session.execute(stmt)
    salida = result.scalar_one_or_none()
    
    if not salida:
        raise NotFoundException("Salida de contenedor", salida_id)
    
    return salida


@router.put(
    "/{salida_id}",
    response_model=SalidaContenedorRead,
    summary="Actualizar salida (corrección datos)",
    description="Permite corregir: tipo_producto, destino, observacion, naviera, tipo_nave. NO permite cambiar ingreso vinculado.",
    dependencies=[Depends(require_permissions("salida_contenedor:update"))]
)
async def update_salida_contenedor(
    salida_id: int,
    tipo_producto: Optional[str] = None,
    destino: Optional[str] = None,
    observacion: Optional[str] = None,
    id_naviera: Optional[int] = None,
    id_tipo_nave: Optional[int] = None,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(SalidaContenedor).where(SalidaContenedor.id_salida == salida_id)
    result = await session.execute(stmt)
    salida = result.scalar_one_or_none()
    
    if not salida:
        raise NotFoundException("Salida de contenedor", salida_id)
    
    if tipo_producto is not None:
        salida.tipo_producto = tipo_producto.strip()
    if destino is not None:
        salida.destino = destino.strip()
    if observacion is not None:
        salida.observacion = observacion.strip() if observacion else None
    if id_naviera is not None:
        if id_naviera > 0:
            stmt = select(Naviera).where(Naviera.id_naviera == id_naviera)
            result = await session.execute(stmt)
            if not result.scalar_one_or_none():
                raise NotFoundException("Naviera", id_naviera)
        salida.id_naviera = id_naviera if id_naviera > 0 else None
    if id_tipo_nave is not None:
        if id_tipo_nave > 0:
            stmt = select(TipoNave).where(TipoNave.id_tipo_nave == id_tipo_nave)
            result = await session.execute(stmt)
            if not result.scalar_one_or_none():
                raise NotFoundException("TipoNave", id_tipo_nave)
        salida.id_tipo_nave = id_tipo_nave if id_tipo_nave > 0 else None
    
    await session.commit()
    
    log_audit(logger, "UPDATE", "salida_contenedor", salida_id, current_user.id_chofer)
    
    await session.refresh(salida, ["ingreso", "naviera", "tipo_nave", "precintos", "guias_remision"])
    await session.refresh(salida.ingreso, ["contenedor", "chofer"])
    return salida


@router.delete(
    "/{salida_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar salida (revierte ingreso a DENTRO)",
    description="Elimina la salida y sus precintos/guías asociados (CASCADE). Revierte ingreso a DENTRO.",
    dependencies=[Depends(require_permissions("salida_contenedor:delete"))]
)
async def delete_salida_contenedor(
    salida_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(SalidaContenedor).where(SalidaContenedor.id_salida == salida_id)
    result = await session.execute(stmt)
    salida = result.scalar_one_or_none()
    
    if not salida:
        raise NotFoundException("Salida de contenedor", salida_id)
    
    ingreso_id = salida.id_ingreso
    
    await session.delete(salida)
    await session.commit()
    
    log_audit(logger, "DELETE", "salida_contenedor", salida_id, current_user.id_chofer,
              {"ingreso_id": ingreso_id, "accion": "ingreso_revertido_a_DENTRO"})