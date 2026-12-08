"""
Endpoints de Choferes
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload

from database import get_async_session
from models.personas_vehiculos import Chofer
from schemas.personas_vehiculos import ChoferCreate, ChoferRead, ChoferUpdate
from core.dependencies import get_current_active_user, require_permissions, get_optional_user
from core.exceptions import NotFoundException, ConflictException
from core.logging_config import log_audit, get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=list[ChoferRead],
    summary="Listar choferes",
    dependencies=[Depends(require_permissions("chofer:read"))]
)
async def list_choferes(
    q: Optional[str] = Query(None, description="Buscar por brevete, nombres o apellidos"),
    page: int = Query(1, ge=1, description="Página"),
    page_size: int = Query(20, ge=1, le=100, description="Tamaño de página"),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Chofer).order_by(Chofer.apellidos, Chofer.nombres)
    
    if q:
        search = f"%{q}%"
        stmt = stmt.where(
            or_(
                Chofer.brevete.ilike(search),
                Chofer.nombres.ilike(search),
                Chofer.apellidos.ilike(search)
            )
        )
    
    # Paginación
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post(
    "",
    response_model=ChoferRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear chofer",
    dependencies=[Depends(require_permissions("chofer:create"))]
)
async def create_chofer(
    data: ChoferCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar brevete único
    stmt = select(Chofer).where(Chofer.brevete == data.brevete.strip().upper())
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(f"Ya existe chofer con brevete '{data.brevete}'")
    
    chofer = Chofer(
        brevete=data.brevete.strip().upper(),
        nombres=data.nombres.strip(),
        apellidos=data.apellidos.strip(),
        password_hash="",
        activo=True,
    )
    
    session.add(chofer)
    await session.flush()
    await session.commit()
    
    log_audit(logger, "CREATE", "chofer", chofer.id_chofer, current_user.id_chofer,
              {"brevete": chofer.brevete, "nombre_completo": chofer.nombre_completo})
    return chofer


@router.get(
    "/{chofer_id}",
    response_model=ChoferRead,
    summary="Obtener chofer por ID",
    dependencies=[Depends(require_permissions("chofer:read"))]
)
async def get_chofer(
    chofer_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Chofer).where(Chofer.id_chofer == chofer_id)
    result = await session.execute(stmt)
    chofer = result.scalar_one_or_none()
    
    if not chofer:
        raise NotFoundException("Chofer", chofer_id)
    
    return chofer


@router.put(
    "/{chofer_id}",
    response_model=ChoferRead,
    summary="Actualizar chofer",
    dependencies=[Depends(require_permissions("chofer:update"))]
)
async def update_chofer(
    chofer_id: int,
    data: ChoferUpdate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Chofer).where(Chofer.id_chofer == chofer_id)
    result = await session.execute(stmt)
    chofer = result.scalar_one_or_none()
    
    if not chofer:
        raise NotFoundException("Chofer", chofer_id)
    
    # Verificar brevete único si se está cambiando
    if data.brevete and data.brevete.strip().upper() != chofer.brevete:
        stmt = select(Chofer).where(
            Chofer.brevete == data.brevete.strip().upper(),
            Chofer.id_chofer != chofer_id
        )
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException(f"Ya existe chofer con brevete '{data.brevete}'")
        chofer.brevete = data.brevete.strip().upper()
    
    if data.nombres:
        chofer.nombres = data.nombres.strip()
    if data.apellidos:
        chofer.apellidos = data.apellidos.strip()
    if data.activo is not None:
        chofer.activo = data.activo
    
    await session.commit()
    
    log_audit(logger, "UPDATE", "chofer", chofer_id, current_user.id_chofer,
              {"brevete": chofer.brevete, "nombre_completo": chofer.nombre_completo})
    return chofer


@router.delete(
    "/{chofer_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar chofer",
    dependencies=[Depends(require_permissions("chofer:delete"))]
)
async def delete_chofer(
    chofer_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Chofer).where(Chofer.id_chofer == chofer_id)
    result = await session.execute(stmt)
    chofer = result.scalar_one_or_none()
    
    if not chofer:
        raise NotFoundException("Chofer", chofer_id)
    
    # Verificar dependencias
    from models.movimientos_vehiculo import IngresoVehiculo, SalidaVehiculo
    from models.contenedores import IngresoContenedor
    
    for model, name in [
        (IngresoVehiculo, "ingresos de vehículo"),
        (SalidaVehiculo, "salidas de vehículo"),
        (IngresoContenedor, "ingresos de contenedor"),
    ]:
        stmt = select(model).where(model.id_chofer == chofer_id).limit(1)
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException(f"No se puede eliminar: tiene {name} asociados")
    
    await session.delete(chofer)
    await session.commit()
    
    log_audit(logger, "DELETE", "chofer", chofer_id, current_user.id_chofer,
              {"brevete": chofer.brevete, "nombre_completo": chofer.nombre_completo})


@router.get(
    "/{chofer_id}/historial",
    summary="Historial de movimientos del chofer",
    dependencies=[Depends(require_permissions("chofer:read"))]
)
async def get_chofer_historial(
    chofer_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    """Obtiene historial completo de ingresos/salidas de un chofer"""
    # Verificar que existe
    stmt = select(Chofer).where(Chofer.id_chofer == chofer_id)
    result = await session.execute(stmt)
    chofer = result.scalar_one_or_none()
    if not chofer:
        raise NotFoundException("Chofer", chofer_id)
    
    # Ingresos vehículo
    from models.movimientos_vehiculo import IngresoVehiculo, SalidaVehiculo
    from models.contenedores import IngresoContenedor, SalidaContenedor
    
    stmt = select(IngresoVehiculo).where(IngresoVehiculo.id_chofer == chofer_id).order_by(IngresoVehiculo.ingresado_en.desc())
    result = await session.execute(stmt)
    ingresos_vehiculo = result.scalars().all()
    
    # Salidas vehículo
    stmt = select(SalidaVehiculo).where(SalidaVehiculo.id_chofer == chofer_id).order_by(SalidaVehiculo.salido_en.desc())
    result = await session.execute(stmt)
    salidas_vehiculo = result.scalars().all()
    
    # Ingresos contenedor
    stmt = select(IngresoContenedor).where(IngresoContenedor.id_chofer == chofer_id).order_by(IngresoContenedor.ingresado_en.desc())
    result = await session.execute(stmt)
    ingresos_contenedor = result.scalars().all()
    
    # Salidas contenedor (a través de ingreso)
    stmt = select(SalidaContenedor).join(IngresoContenedor).where(IngresoContenedor.id_chofer == chofer_id).order_by(SalidaContenedor.salido_en.desc())
    result = await session.execute(stmt)
    salidas_contenedor = result.scalars().all()
    
    return {
        "chofer": chofer,
        "ingresos_vehiculo": ingresos_vehiculo,
        "salidas_vehiculo": salidas_vehiculo,
        "ingresos_contenedor": ingresos_contenedor,
        "salidas_contenedor": salidas_contenedor,
    }
