"""
Endpoints de Precintos (SUNSHINE, APHIS, SENASA)
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from database import get_async_session
from models.contenedores import Precinto, SalidaContenedor
from models.personas_vehiculos import Chofer
from schemas.contenedores import PrecintoCreate, PrecintoRead
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, ConflictException, BusinessRuleException
from core.logging_config import log_audit, get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=list[PrecintoRead],
    summary="Listar precintos",
    dependencies=[Depends(require_permissions("precinto:read"))]
)
async def list_precintos(
    salida_id: Optional[int] = Query(None, description="Filtrar por salida"),
    tipo: Optional[str] = Query(None, description="Filtrar por tipo (SUNSHINE, APHIS, SENASA)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Precinto).options(
        selectinload(Precinto.salida).selectinload(SalidaContenedor.ingreso).selectinload(
            __import__("models.contenedores", fromlist=["IngresoContenedor"]).IngresoContenedor.contenedor
        ),
    ).order_by(Precinto.id_precinto.desc())
    
    if salida_id:
        stmt = stmt.where(Precinto.id_salida == salida_id)
    if tipo:
        stmt = stmt.where(Precinto.tipo == tipo)
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post(
    "",
    response_model=PrecintoRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar precinto",
    description="""
Registra un precinto para una salida de contenedor.

Tipos permitidos: SUNSHINE, APHIS, SENASA.
Un mismo tipo+codigo no puede repetirse para la misma salida (unique constraint BD).
""",
    dependencies=[Depends(require_permissions("precinto:create"))]
)
async def create_precinto(
    data: PrecintoCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar salida existe
    stmt = select(SalidaContenedor).where(SalidaContenedor.id_salida == data.id_salida)
    result = await session.execute(stmt)
    salida = result.scalar_one_or_none()
    
    if not salida:
        raise NotFoundException("Salida de contenedor", data.id_salida)
    
    # Validar tipo
    valid_tipos = {"SUNSHINE", "APHIS", "SENASA"}
    if data.tipo not in valid_tipos:
        raise BusinessRuleException(f"Tipo inválido. Permitidos: {', '.join(valid_tipos)}")
    
    # Verificar duplicado (tipo + codigo para la misma salida)
    stmt = select(Precinto).where(
        Precinto.id_salida == data.id_salida,
        Precinto.tipo == data.tipo,
        Precinto.codigo == data.codigo.strip()
    )
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(
            f"Ya existe precinto tipo '{data.tipo}' con código '{data.codigo}' para esta salida"
        )
    
    precinto = Precinto(
        id_salida=data.id_salida,
        tipo=data.tipo,
        codigo=data.codigo.strip(),
    )
    
    session.add(precinto)
    await session.flush()
    await session.commit()
    
    log_audit(logger, "CREATE", "precinto", precinto.id_precinto, current_user.id_chofer,
              {
                  "salida_id": data.id_salida,
                  "tipo": data.tipo,
                  "codigo": data.codigo,
              })
    return precinto


@router.get(
    "/{precinto_id}",
    response_model=PrecintoRead,
    summary="Obtener precinto por ID",
    dependencies=[Depends(require_permissions("precinto:read"))]
)
async def get_precinto(
    precinto_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Precinto).options(
        selectinload(Precinto.salida),
    ).where(Precinto.id_precinto == precinto_id)
    
    result = await session.execute(stmt)
    precinto = result.scalar_one_or_none()
    
    if not precinto:
        raise NotFoundException("Precinto", precinto_id)
    
    return precinto


@router.put(
    "/{precinto_id}",
    response_model=PrecintoRead,
    summary="Actualizar código de precinto",
    dependencies=[Depends(require_permissions("precinto:update"))]
)
async def update_precinto(
    precinto_id: int,
    codigo: str,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Precinto).where(Precinto.id_precinto == precinto_id)
    result = await session.execute(stmt)
    precinto = result.scalar_one_or_none()
    
    if not precinto:
        raise NotFoundException("Precinto", precinto_id)
    
    # Verificar duplicado
    stmt = select(Precinto).where(
        Precinto.id_salida == precinto.id_salida,
        Precinto.tipo == precinto.tipo,
        Precinto.codigo == codigo.strip(),
        Precinto.id_precinto != precinto_id
    )
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(
            f"Ya existe precinto tipo '{precinto.tipo}' con código '{codigo}' para esta salida"
        )
    
    precinto.codigo = codigo.strip()
    await session.commit()
    
    log_audit(logger, "UPDATE", "precinto", precinto_id, current_user.id_chofer,
              {"codigo_nuevo": codigo})
    return precinto


@router.delete(
    "/{precinto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar precinto",
    dependencies=[Depends(require_permissions("precinto:delete"))]
)
async def delete_precinto(
    precinto_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Precinto).where(Precinto.id_precinto == precinto_id)
    result = await session.execute(stmt)
    precinto = result.scalar_one_or_none()
    
    if not precinto:
        raise NotFoundException("Precinto", precinto_id)
    
    salida_id = precinto.id_salida
    tipo = precinto.tipo
    codigo = precinto.codigo
    
    await session.delete(precinto)
    await session.commit()
    
    log_audit(logger, "DELETE", "precinto", precinto_id, current_user.id_chofer,
              {"salida_id": salida_id, "tipo": tipo, "codigo": codigo})


@router.get(
    "/salida/{salida_id}/resumen",
    summary="Resumen de precintos por tipo para una salida",
    dependencies=[Depends(require_permissions("precinto:read"))]
)
async def get_precintos_resumen(
    salida_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    """Obtiene precintos agrupados por tipo para una salida"""
    stmt = select(Precinto).where(Precinto.id_salida == salida_id)
    result = await session.execute(stmt)
    precintos = result.scalars().all()
    
    resumen = {}
    for p in precintos:
        if p.tipo not in resumen:
            resumen[p.tipo] = []
        resumen[p.tipo].append({"id": p.id_precinto, "codigo": p.codigo})
    
    return {
        "salida_id": salida_id,
        "precintos_por_tipo": resumen,
        "total": len(precintos),
    }