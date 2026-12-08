"""
Endpoints de Salidas de Vehículo
"""
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload, joinedload

from database import get_async_session
from models.movimientos_vehiculo import SalidaVehiculo, IngresoVehiculo
from models.personas_vehiculos import Chofer, Vehiculo
from schemas.movimientos_vehiculo import SalidaVehiculoCreate, SalidaVehiculoRead
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, ConflictException, BusinessRuleException
from core.logging_config import log_audit, get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=list[SalidaVehiculoRead],
    summary="Listar salidas de vehículo",
    dependencies=[Depends(require_permissions("salida_vehiculo:read"))]
)
async def list_salidas_vehiculo(
    ingreso_id: Optional[int] = Query(None, description="Filtrar por ingreso"),
    chofer_id: Optional[int] = Query(None, description="Filtrar por chofer"),
    fecha_desde: Optional[datetime] = Query(None, description="Fecha inicio"),
    fecha_hasta: Optional[datetime] = Query(None, description="Fecha fin"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(SalidaVehiculo).options(
        selectinload(SalidaVehiculo.ingreso).selectinload(IngresoVehiculo.vehiculo),
        selectinload(SalidaVehiculo.ingreso).selectinload(IngresoVehiculo.chofer),
        selectinload(SalidaVehiculo.chofer),
    ).order_by(SalidaVehiculo.salido_en.desc())
    
    if ingreso_id:
        stmt = stmt.where(SalidaVehiculo.id_ingreso == ingreso_id)
    if chofer_id:
        stmt = stmt.where(SalidaVehiculo.id_chofer == chofer_id)
    if fecha_desde:
        stmt = stmt.where(SalidaVehiculo.salido_en >= fecha_desde)
    if fecha_hasta:
        stmt = stmt.where(SalidaVehiculo.salido_en <= fecha_hasta)
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post(
    "",
    response_model=SalidaVehiculoRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar salida de vehículo",
    description="""
Registra la salida de un vehículo que está actualmente DENTRO.

Reglas de negocio (validados por triggers en BD):
- El ingreso debe existir y estar en estado DENTRO
- El chofer debe existir
- salido_en debe ser >= ingresado_en del ingreso
- Al registrar, el ingreso pasa automáticamente a estado SALIO
- No se puede cambiar el ingreso vinculado a una salida
""",
    dependencies=[Depends(require_permissions("salida_vehiculo:create"))]
)
async def create_salida_vehiculo(
    data: SalidaVehiculoCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar ingreso existe y está DENTRO
    stmt = select(IngresoVehiculo).where(IngresoVehiculo.id_ingreso == data.id_ingreso)
    result = await session.execute(stmt)
    ingreso = result.scalar_one_or_none()
    
    if not ingreso:
        raise NotFoundException("Ingreso de vehículo", data.id_ingreso)
    
    if ingreso.estado != "DENTRO":
        raise BusinessRuleException(
            f"El ingreso {data.id_ingreso} no está en estado DENTRO (estado actual: {ingreso.estado})"
        )
    
    # Verificar chofer existe
    stmt = select(Chofer).where(Chofer.id_chofer == data.id_chofer)
    result = await session.execute(stmt)
    chofer = result.scalar_one_or_none()
    if not chofer:
        raise NotFoundException("Chofer", data.id_chofer)
    
    # Validar fecha: salida >= ingreso
    if data.salido_en < ingreso.ingresado_en:
        raise BusinessRuleException(
            "La fecha/hora de salida no puede ser anterior a la de ingreso"
        )
    
    # Verificar que no existe ya una salida para este ingreso
    stmt = select(SalidaVehiculo).where(SalidaVehiculo.id_ingreso == data.id_ingreso)
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(f"Ya existe una salida registrada para el ingreso {data.id_ingreso}")
    
    salida = SalidaVehiculo(
        id_ingreso=data.id_ingreso,
        id_chofer=data.id_chofer,
        salido_en=data.salido_en,
        destino=data.destino.strip(),
        observacion=data.observacion.strip() if data.observacion else None,
    )
    
    session.add(salida)
    await session.flush()
    await session.commit()
    
    # Recargar con relaciones
    await session.refresh(salida, ["ingreso", "chofer"])
    await session.refresh(salida.ingreso, ["vehiculo", "chofer"])
    
    log_audit(logger, "CREATE", "salida_vehiculo", salida.id_salida, current_user.id_chofer,
              {
                  "ingreso_id": data.id_ingreso,
                  "vehiculo_placa": ingreso.vehiculo.placa if ingreso.vehiculo else "N/A",
                  "chofer_salida": chofer.nombre_completo,
                  "destino": data.destino,
              })
    
    return salida


@router.get(
    "/{salida_id}",
    response_model=SalidaVehiculoRead,
    summary="Obtener salida por ID",
    dependencies=[Depends(require_permissions("salida_vehiculo:read"))]
)
async def get_salida_vehiculo(
    salida_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(SalidaVehiculo).options(
        selectinload(SalidaVehiculo.ingreso).selectinload(IngresoVehiculo.vehiculo).selectinload(Vehiculo.tipo_vehiculo),
        selectinload(SalidaVehiculo.ingreso).selectinload(IngresoVehiculo.vehiculo).selectinload(Vehiculo.categoria),
        selectinload(SalidaVehiculo.ingreso).selectinload(IngresoVehiculo.chofer),
        selectinload(SalidaVehiculo.chofer),
    ).where(SalidaVehiculo.id_salida == salida_id)
    
    result = await session.execute(stmt)
    salida = result.scalar_one_or_none()
    
    if not salida:
        raise NotFoundException("Salida de vehículo", salida_id)
    
    return salida


@router.put(
    "/{salida_id}",
    response_model=SalidaVehiculoRead,
    summary="Actualizar salida (corrección de datos)",
    description="""
Permite corregir datos de la salida: chofer, fecha/hora, destino, observación.
NO permite cambiar el ingreso vinculado (validación en BD).
""",
    dependencies=[Depends(require_permissions("salida_vehiculo:update"))]
)
async def update_salida_vehiculo(
    salida_id: int,
    id_chofer: Optional[int] = None,
    salido_en: Optional[datetime] = None,
    destino: Optional[str] = None,
    observacion: Optional[str] = None,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(SalidaVehiculo).where(SalidaVehiculo.id_salida == salida_id)
    result = await session.execute(stmt)
    salida = result.scalar_one_or_none()
    
    if not salida:
        raise NotFoundException("Salida de vehículo", salida_id)
    
    # Validar chofer si se cambia
    if id_chofer is not None:
        stmt = select(Chofer).where(Chofer.id_chofer == id_chofer)
        result = await session.execute(stmt)
        chofer = result.scalar_one_or_none()
        if not chofer:
            raise NotFoundException("Chofer", id_chofer)
        salida.id_chofer = id_chofer
    
    # Validar fecha si se cambia
    if salido_en is not None:
        # Recargar ingreso para validar
        await session.refresh(salida, ["ingreso"])
        if salido_en < salida.ingreso.ingresado_en:
            raise BusinessRuleException("La salida no puede ser anterior al ingreso")
        salida.salido_en = salido_en
    
    if destino is not None:
        salida.destino = destino.strip()
    if observacion is not None:
        salida.observacion = observacion.strip() if observacion else None
    
    await session.commit()
    
    log_audit(logger, "UPDATE", "salida_vehiculo", salida_id, current_user.id_chofer,
              {"salida_id": salida_id})
    
    # Recargar
    await session.refresh(salida, ["ingreso", "chofer"])
    await session.refresh(salida.ingreso, ["vehiculo", "chofer"])
    return salida


@router.delete(
    "/{salida_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar salida (revierte ingreso a DENTRO)",
    description="""
Elimina la salida y el trigger en BD revierte automáticamente el ingreso a estado DENTRO.
Útil para corregir errores de registro.
""",
    dependencies=[Depends(require_permissions("salida_vehiculo:delete"))]
)
async def delete_salida_vehiculo(
    salida_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(SalidaVehiculo).where(SalidaVehiculo.id_salida == salida_id)
    result = await session.execute(stmt)
    salida = result.scalar_one_or_none()
    
    if not salida:
        raise NotFoundException("Salida de vehículo", salida_id)
    
    ingreso_id = salida.id_ingreso
    
    await session.delete(salida)
    await session.commit()
    
    log_audit(logger, "DELETE", "salida_vehiculo", salida_id, current_user.id_chofer,
              {"ingreso_id": ingreso_id, "accion": "ingreso_revertido_a_DENTRO"})