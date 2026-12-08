"""
Endpoints de Contenedores
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from database import get_async_session
from models.contenedores import Contenedor
from models.personas_vehiculos import Chofer
from schemas.contenedores import ContenedorCreate, ContenedorRead
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, ConflictException
from core.logging_config import log_audit, get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=list[ContenedorRead],
    summary="Listar contenedores con estado actual",
    dependencies=[Depends(require_permissions("contenedor:read"))]
)
async def list_contenedores(
    q: Optional[str] = Query(None, description="Buscar por placa tracto, carreta o marca"),
    estado: Optional[str] = Query(None, description="Filtrar por estado (DENTRO, FUERA)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    # Subquery para estado actual
    from models.contenedores import IngresoContenedor
    from models.enums import EstadoVisita
    
    subq = select(
        IngresoContenedor.id_contenedor,
        IngresoContenedor.estado,
        func.row_number().over(
            partition_by=IngresoContenedor.id_contenedor,
            order_by=IngresoContenedor.ingresado_en.desc()
        ).label("rn")
    ).subquery()
    
    stmt = select(
        Contenedor,
        subq.c.estado.label("estado_actual")
    ).outerjoin(
        subq, (Contenedor.id_contenedor == subq.c.id_contenedor) & (subq.c.rn == 1)
    )
    
    if q:
        search = f"%{q}%"
        stmt = stmt.where(
            or_(
                Contenedor.placa_tracto.ilike(search),
                Contenedor.placa_carreta.ilike(search),
                Contenedor.marca_contenedor.ilike(search)
            )
        )
    
    if estado:
        if estado == "DENTRO":
            stmt = stmt.where(subq.c.estado == EstadoVisita.DENTRO)
        elif estado == "FUERA":
            stmt = stmt.where(
                or_(subq.c.estado == EstadoVisita.SALIO, subq.c.estado.is_(None))
            )
    
    offset = (page - 1) * page_size
    stmt = stmt.order_by(Contenedor.placa_tracto).offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    rows = result.all()
    
    contenedores = []
    for row in rows:
        contenedor, estado_actual = row
        c_dict = ContenedorRead.model_validate(contenedor).model_dump()
        c_dict["estado_actual"] = estado_actual or "FUERA"
        contenedores.append(ContenedorRead(**c_dict))
    
    return contenedores


@router.post(
    "",
    response_model=ContenedorRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear contenedor",
    dependencies=[Depends(require_permissions("contenedor:create"))]
)
async def create_contenedor(
    data: ContenedorCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar duplicado (tracto + carreta)
    stmt = select(Contenedor).where(
        Contenedor.placa_tracto == data.placa_tracto.strip().upper(),
        Contenedor.placa_carreta == data.placa_carreta.strip().upper()
    )
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(
            f"Ya existe contenedor con tracto '{data.placa_tracto}' y carreta '{data.placa_carreta}'"
        )
    
    contenedor = Contenedor(
        placa_tracto=data.placa_tracto.strip().upper(),
        placa_carreta=data.placa_carreta.strip().upper(),
        marca_contenedor=data.marca_contenedor.strip(),
    )
    
    session.add(contenedor)
    await session.flush()
    await session.commit()
    
    log_audit(logger, "CREATE", "contenedor", contenedor.id_contenedor, current_user.id_chofer,
              {"placa_tracto": contenedor.placa_tracto, "placa_carreta": contenedor.placa_carreta})
    return contenedor


@router.get(
    "/{contenedor_id}",
    response_model=ContenedorRead,
    summary="Obtener contenedor por ID",
    dependencies=[Depends(require_permissions("contenedor:read"))]
)
async def get_contenedor(
    contenedor_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Contenedor).where(Contenedor.id_contenedor == contenedor_id)
    result = await session.execute(stmt)
    contenedor = result.scalar_one_or_none()
    
    if not contenedor:
        raise NotFoundException("Contenedor", contenedor_id)
    
    return contenedor


@router.put(
    "/{contenedor_id}",
    response_model=ContenedorRead,
    summary="Actualizar contenedor",
    dependencies=[Depends(require_permissions("contenedor:update"))]
)
async def update_contenedor(
    contenedor_id: int,
    data: ContenedorCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Contenedor).where(Contenedor.id_contenedor == contenedor_id)
    result = await session.execute(stmt)
    contenedor = result.scalar_one_or_none()
    
    if not contenedor:
        raise NotFoundException("Contenedor", contenedor_id)
    
    # Verificar duplicado si se cambian placas
    new_tracto = data.placa_tracto.strip().upper()
    new_carreta = data.placa_carreta.strip().upper()
    
    if new_tracto != contenedor.placa_tracto or new_carreta != contenedor.placa_carreta:
        stmt = select(Contenedor).where(
            Contenedor.placa_tracto == new_tracto,
            Contenedor.placa_carreta == new_carreta,
            Contenedor.id_contenedor != contenedor_id
        )
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException(
                f"Ya existe contenedor con tracto '{new_tracto}' y carreta '{new_carreta}'"
            )
        contenedor.placa_tracto = new_tracto
        contenedor.placa_carreta = new_carreta
    
    if data.marca_contenedor:
        contenedor.marca_contenedor = data.marca_contenedor.strip()
    
    await session.commit()
    
    log_audit(logger, "UPDATE", "contenedor", contenedor_id, current_user.id_chofer)
    return contenedor


@router.delete(
    "/{contenedor_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar contenedor",
    dependencies=[Depends(require_permissions("contenedor:delete"))]
)
async def delete_contenedor(
    contenedor_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Contenedor).where(Contenedor.id_contenedor == contenedor_id)
    result = await session.execute(stmt)
    contenedor = result.scalar_one_or_none()
    
    if not contenedor:
        raise NotFoundException("Contenedor", contenedor_id)
    
    # Verificar dependencias
    from models.contenedores import IngresoContenedor
    stmt = select(IngresoContenedor).where(IngresoContenedor.id_contenedor == contenedor_id).limit(1)
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException("No se puede eliminar: tiene ingresos asociados")
    
    await session.delete(contenedor)
    await session.commit()
    
    log_audit(logger, "DELETE", "contenedor", contenedor_id, current_user.id_chofer,
              {"placa_tracto": contenedor.placa_tracto, "placa_carreta": contenedor.placa_carreta})


@router.get(
    "/{contenedor_id}/estado",
    summary="Estado actual del contenedor",
    dependencies=[Depends(require_permissions("contenedor:read"))]
)
async def get_contenedor_estado(
    contenedor_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    from models.contenedores import IngresoContenedor
    from models.enums import EstadoVisita
    
    stmt = select(Contenedor).where(Contenedor.id_contenedor == contenedor_id)
    result = await session.execute(stmt)
    contenedor = result.scalar_one_or_none()
    if not contenedor:
        raise NotFoundException("Contenedor", contenedor_id)
    
    # Buscar ingreso abierto
    stmt = select(IngresoContenedor).where(
        IngresoContenedor.id_contenedor == contenedor_id,
        IngresoContenedor.estado == EstadoVisita.DENTRO
    )
    result = await session.execute(stmt)
    ingreso_abierto = result.scalar_one_or_none()
    
    if ingreso_abierto:
        from models.personas_vehiculos import Chofer
        stmt = select(Chofer).where(Chofer.id_chofer == ingreso_abierto.id_chofer)
        result = await session.execute(stmt)
        chofer = result.scalar_one_or_none()
        
        return {
            "contenedor_id": contenedor_id,
            "placa_tracto": contenedor.placa_tracto,
            "placa_carreta": contenedor.placa_carreta,
            "estado": "DENTRO",
            "ingreso": {
                "id_ingreso": ingreso_abierto.id_ingreso,
                "ingresado_en": ingreso_abierto.ingresado_en,
                "chofer": chofer.nombre_completo if chofer else None,
                "chofer_brevete": chofer.brevete if chofer else None,
            }
        }
    else:
        return {
            "contenedor_id": contenedor_id,
            "placa_tracto": contenedor.placa_tracto,
            "placa_carreta": contenedor.placa_carreta,
            "estado": "FUERA",
            "ingreso": None
        }