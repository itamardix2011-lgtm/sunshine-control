"""
Endpoints de Ingresos de Vehículo
"""
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_
from sqlalchemy.orm import selectinload, joinedload

from database import get_async_session
from models.movimientos_vehiculo import IngresoVehiculo
from models.personas_vehiculos import Vehiculo, Chofer
from schemas.movimientos_vehiculo import IngresoVehiculoCreate, IngresoVehiculoRead
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, ConflictException, BusinessRuleException
from core.logging_config import log_audit, get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=list[IngresoVehiculoRead],
    summary="Listar ingresos de vehículo",
    dependencies=[Depends(require_permissions("ingreso_vehiculo:read"))]
)
async def list_ingresos_vehiculo(
    vehiculo_id: Optional[int] = Query(None, description="Filtrar por vehículo"),
    chofer_id: Optional[int] = Query(None, description="Filtrar por chofer"),
    estado: Optional[str] = Query(None, description="Filtrar por estado (DENTRO, SALIO)"),
    fecha_desde: Optional[datetime] = Query(None, description="Fecha inicio (ISO 8601)"),
    fecha_hasta: Optional[datetime] = Query(None, description="Fecha fin (ISO 8601)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(IngresoVehiculo).options(
        selectinload(IngresoVehiculo.vehiculo),
        selectinload(IngresoVehiculo.chofer),
        selectinload(IngresoVehiculo.salida),
    ).order_by(IngresoVehiculo.ingresado_en.desc())
    
    if vehiculo_id:
        stmt = stmt.where(IngresoVehiculo.id_vehiculo == vehiculo_id)
    if chofer_id:
        stmt = stmt.where(IngresoVehiculo.id_chofer == chofer_id)
    if estado:
        stmt = stmt.where(IngresoVehiculo.estado == estado)
    if fecha_desde:
        stmt = stmt.where(IngresoVehiculo.ingresado_en >= fecha_desde)
    if fecha_hasta:
        stmt = stmt.where(IngresoVehiculo.ingresado_en <= fecha_hasta)
    
    # Paginación
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    return result.scalars().all()


@router.post(
    "",
    response_model=IngresoVehiculoRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar ingreso de vehículo",
    description="""
Registra un nuevo ingreso de vehículo. 

Reglas de negocio:
- El vehículo no debe tener otro ingreso en estado DENTRO (índice parcial en BD)
- El chofer debe existir
- Si el vehículo es categoría PLANTA, se requiere observacion_condicion para poder subir fotos luego
""",
    dependencies=[Depends(require_permissions("ingreso_vehiculo:create"))]
)
async def create_ingreso_vehiculo(
    data: IngresoVehiculoCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar vehículo existe
    stmt = select(Vehiculo).where(Vehiculo.id_vehiculo == data.id_vehiculo)
    result = await session.execute(stmt)
    vehiculo = result.scalar_one_or_none()
    if not vehiculo:
        raise NotFoundException("Vehículo", data.id_vehiculo)
    
    # Verificar chofer existe
    stmt = select(Chofer).where(Chofer.id_chofer == data.id_chofer)
    result = await session.execute(stmt)
    chofer = result.scalar_one_or_none()
    if not chofer:
        raise NotFoundException("Chofer", data.id_chofer)
    
    # Verificar que no hay ingreso abierto para este vehículo (BD lo valida con índice parcial)
    from models.movimientos_vehiculo import IngresoVehiculo as IngresoModel
    from models.enums import EstadoVisita
    
    stmt = select(IngresoModel).where(
        IngresoModel.id_vehiculo == data.id_vehiculo,
        IngresoModel.estado == EstadoVisita.DENTRO
    )
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(
            f"El vehículo {vehiculo.placa} ya tiene un ingreso abierto (estado DENTRO)"
        )
    
    # Validar observación para PLANTA (necesaria para fotos)
    if vehiculo.categoria.nombre.value == "PLANTA" and not data.observacion_condicion:
        # Advertencia pero no error - la BD validará al subir fotos
        logger.warning(
            "Ingreso PLANTA sin observación de condición - no se podrán subir fotos",
            extra={"vehiculo_id": vehiculo.id_vehiculo, "placa": vehiculo.placa}
        )
    
    ingreso = IngresoVehiculo(
        id_vehiculo=data.id_vehiculo,
        id_chofer=data.id_chofer,
        ingresado_en=data.ingresado_en,
        procedencia=data.procedencia.strip(),
        observacion_condicion=data.observacion_condicion.strip() if data.observacion_condicion else None,
        estado=EstadoVisita.DENTRO,
    )
    
    session.add(ingreso)
    await session.flush()
    await session.commit()
    
    # Recargar con relaciones
    await session.refresh(ingreso, ["vehiculo", "chofer"])
    
    log_audit(logger, "CREATE", "ingreso_vehiculo", ingreso.id_ingreso, current_user.id_chofer,
              {
                  "vehiculo_id": vehiculo.id_vehiculo,
                  "placa": vehiculo.placa,
                  "chofer_id": chofer.id_chofer,
                  "procedencia": data.procedencia,
              })
    
    return ingreso


@router.get(
    "/{ingreso_id}",
    response_model=IngresoVehiculoRead,
    summary="Obtener ingreso por ID",
    dependencies=[Depends(require_permissions("ingreso_vehiculo:read"))]
)
async def get_ingreso_vehiculo(
    ingreso_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(IngresoVehiculo).options(
        selectinload(IngresoVehiculo.vehiculo).selectinload(Vehiculo.tipo_vehiculo),
        selectinload(IngresoVehiculo.vehiculo).selectinload(Vehiculo.categoria),
        selectinload(IngresoVehiculo.chofer),
        selectinload(IngresoVehiculo.salida),
        selectinload(IngresoVehiculo.fotos),
    ).where(IngresoVehiculo.id_ingreso == ingreso_id)
    
    result = await session.execute(stmt)
    ingreso = result.scalar_one_or_none()
    
    if not ingreso:
        raise NotFoundException("Ingreso de vehículo", ingreso_id)
    
    return ingreso


@router.put(
    "/{ingreso_id}",
    response_model=IngresoVehiculoRead,
    summary="Actualizar ingreso (solo observación y procedencia)",
    description="""
Actualiza campos editables del ingreso.
No se puede cambiar: vehículo, chofer, fecha de ingreso, estado.
La observación_condicion no se puede borrar si hay fotos asociadas (validación en BD).
""",
    dependencies=[Depends(require_permissions("ingreso_vehiculo:update"))]
)
async def update_ingreso_vehiculo(
    ingreso_id: int,
    procedencia: Optional[str] = None,
    observacion_condicion: Optional[str] = None,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(IngresoVehiculo).where(IngresoVehiculo.id_ingreso == ingreso_id)
    result = await session.execute(stmt)
    ingreso = result.scalar_one_or_none()
    
    if not ingreso:
        raise NotFoundException("Ingreso de vehículo", ingreso_id)
    
    # Solo permitir actualizar si está DENTRO
    if ingreso.estado != "DENTRO":
        raise BusinessRuleException("Solo se pueden modificar ingresos en estado DENTRO")
    
    changes = {}
    if procedencia is not None:
        ingreso.procedencia = procedencia.strip()
        changes["procedencia"] = procedencia.strip()
    if observacion_condicion is not None:
        ingreso.observacion_condicion = observacion_condicion.strip() if observacion_condicion else None
        changes["observacion_condicion"] = observacion_condicion
    
    await session.commit()
    
    log_audit(logger, "UPDATE", "ingreso_vehiculo", ingreso_id, current_user.id_chofer, changes)
    
    # Recargar
    await session.refresh(ingreso, ["vehiculo", "chofer"])
    return ingreso


@router.delete(
    "/{ingreso_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar ingreso (solo si está DENTRO y sin salida)",
    dependencies=[Depends(require_permissions("ingreso_vehiculo:delete"))]
)
async def delete_ingreso_vehiculo(
    ingreso_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(IngresoVehiculo).where(IngresoVehiculo.id_ingreso == ingreso_id)
    result = await session.execute(stmt)
    ingreso = result.scalar_one_or_none()
    
    if not ingreso:
        raise NotFoundException("Ingreso de vehículo", ingreso_id)
    
    # Solo eliminar si está DENTRO (no tiene salida)
    if ingreso.estado != "DENTRO":
        raise BusinessRuleException("No se puede eliminar un ingreso que ya tiene salida registrada")
    
    # Verificar que no tiene fotos
    from models.movimientos_vehiculo import FotoIngresoVehiculo
    stmt = select(FotoIngresoVehiculo).where(FotoIngresoVehiculo.id_ingreso == ingreso_id).limit(1)
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise BusinessRuleException("No se puede eliminar: el ingreso tiene fotos asociadas")
    
    vehiculo_placa = ingreso.vehiculo.placa if ingreso.vehiculo else "N/A"
    
    await session.delete(ingreso)
    await session.commit()
    
    log_audit(logger, "DELETE", "ingreso_vehiculo", ingreso_id, current_user.id_chofer,
              {"vehiculo_placa": vehiculo_placa})


@router.get(
    "/abiertos/lista",
    response_model=list[IngresoVehiculoRead],
    summary="Listar ingresos abiertos (estado DENTRO)",
    dependencies=[Depends(require_permissions("ingreso_vehiculo:read"))]
)
async def list_ingresos_abiertos(
    session: AsyncSession = Depends(get_async_session)
):
    """Obtiene todos los vehículos actualmente dentro de la planta"""
    from models.enums import EstadoVisita
    
    stmt = select(IngresoVehiculo).options(
        selectinload(IngresoVehiculo.vehiculo).selectinload(Vehiculo.tipo_vehiculo),
        selectinload(IngresoVehiculo.vehiculo).selectinload(Vehiculo.categoria),
        selectinload(IngresoVehiculo.chofer),
    ).where(IngresoVehiculo.estado == EstadoVisita.DENTRO).order_by(IngresoVehiculo.ingresado_en)
    
    result = await session.execute(stmt)
    return result.scalars().all()