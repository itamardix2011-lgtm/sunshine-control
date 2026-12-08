"""
Endpoints de Vehículos
"""
from typing import Optional
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, or_, join
from sqlalchemy.orm import selectinload, joinedload

from database import get_async_session
from models.personas_vehiculos import Chofer, Vehiculo
from models.catalogos import TipoVehiculo, CategoriaVehiculo
from schemas.personas_vehiculos import VehiculoCreate, VehiculoRead, VehiculoUpdate, VehiculoConEstado
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, ConflictException
from core.logging_config import log_audit, get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=list[VehiculoConEstado],
    summary="Listar vehículos con estado actual",
    dependencies=[Depends(require_permissions("vehiculo:read"))]
)
async def list_vehiculos(
    q: Optional[str] = Query(None, description="Buscar por placa, marca, modelo"),
    tipo: Optional[str] = Query(None, description="Filtrar por tipo (CAMIONETA, CAMION)"),
    categoria: Optional[str] = Query(None, description="Filtrar por categoría (PLANTA, INTERNO, EXTERNO)"),
    estado: Optional[str] = Query(None, description="Filtrar por estado (DENTRO, FUERA)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session)
):
    # Subquery para obtener estado actual (DENTRO/FUERA)
    from models.movimientos_vehiculo import IngresoVehiculo
    from models.enums import EstadoVisita
    
    # Subquery: último ingreso por vehículo
    subq = select(
        IngresoVehiculo.id_vehiculo,
        IngresoVehiculo.estado,
        func.row_number().over(
            partition_by=IngresoVehiculo.id_vehiculo,
            order_by=IngresoVehiculo.ingresado_en.desc()
        ).label("rn")
    ).subquery()
    
    # Query principal con join a catálogos y estado
    stmt = select(
        Vehiculo,
        TipoVehiculo.nombre.label("tipo_nombre"),
        CategoriaVehiculo.nombre.label("categoria_nombre"),
        subq.c.estado.label("estado_actual")
    ).join(
        TipoVehiculo, Vehiculo.id_tipo_vehiculo == TipoVehiculo.id_tipo_vehiculo
    ).join(
        CategoriaVehiculo, Vehiculo.id_categoria == CategoriaVehiculo.id_categoria
    ).outerjoin(
        subq, (Vehiculo.id_vehiculo == subq.c.id_vehiculo) & (subq.c.rn == 1)
    )
    
    # Filtros
    if q:
        search = f"%{q}%"
        stmt = stmt.where(
            or_(
                Vehiculo.placa.ilike(search),
                Vehiculo.marca.ilike(search),
                Vehiculo.modelo.ilike(search)
            )
        )
    
    if tipo:
        stmt = stmt.where(TipoVehiculo.nombre == tipo)
    
    if categoria:
        stmt = stmt.where(CategoriaVehiculo.nombre == categoria)
    
    if estado:
        if estado == "DENTRO":
            stmt = stmt.where(subq.c.estado == EstadoVisita.DENTRO)
        elif estado == "FUERA":
            stmt = stmt.where(
                or_(subq.c.estado == EstadoVisita.SALIO, subq.c.estado.is_(None))
            )
    
    # Paginación
    offset = (page - 1) * page_size
    stmt = stmt.order_by(Vehiculo.placa).offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    rows = result.all()
    
    # Construir respuesta
    vehiculos = []
    for row in rows:
        vehiculo, tipo_nombre, categoria_nombre, estado_actual = row
        v_dict = VehiculoConEstado.model_validate(vehiculo).model_dump()
        v_dict["tipo_vehiculo_nombre"] = tipo_nombre
        v_dict["categoria_nombre"] = categoria_nombre
        v_dict["estado_actual"] = estado_actual or "FUERA"
        vehiculos.append(VehiculoConEstado(**v_dict))
    
    return vehiculos


@router.post(
    "",
    response_model=VehiculoRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear vehículo",
    dependencies=[Depends(require_permissions("vehiculo:create"))]
)
async def create_vehiculo(
    data: VehiculoCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    # Verificar placa única
    stmt = select(Vehiculo).where(Vehiculo.placa == data.placa.strip().upper())
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(f"Ya existe vehículo con placa '{data.placa}'")
    
    # Verificar que tipo y categoría existen
    from models.catalogos import TipoVehiculo, CategoriaVehiculo
    
    for model, id_field, name in [
        (TipoVehiculo, data.id_tipo_vehiculo, "Tipo de vehículo"),
        (CategoriaVehiculo, data.id_categoria, "Categoría"),
    ]:
        stmt = select(model).where(model.__table__.c.id == id_field)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise ConflictException(f"{name} no encontrado")
    
    vehiculo = Vehiculo(
        id_tipo_vehiculo=data.id_tipo_vehiculo,
        id_categoria=data.id_categoria,
        placa=data.placa.strip().upper(),
        marca=data.marca.strip(),
        modelo=data.modelo.strip(),
    )
    
    session.add(vehiculo)
    await session.flush()
    await session.commit()
    
    log_audit(logger, "CREATE", "vehiculo", vehiculo.id_vehiculo, current_user.id_chofer,
              {"placa": vehiculo.placa, "tipo_id": vehiculo.id_tipo_vehiculo, "categoria_id": vehiculo.id_categoria})
    return vehiculo


@router.get(
    "/{vehiculo_id}",
    response_model=VehiculoRead,
    summary="Obtener vehículo por ID",
    dependencies=[Depends(require_permissions("vehiculo:read"))]
)
async def get_vehiculo(
    vehiculo_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Vehiculo).options(
        selectinload(Vehiculo.tipo_vehiculo),
        selectinload(Vehiculo.categoria)
    ).where(Vehiculo.id_vehiculo == vehiculo_id)
    result = await session.execute(stmt)
    vehiculo = result.scalar_one_or_none()
    
    if not vehiculo:
        raise NotFoundException("Vehículo", vehiculo_id)
    
    return vehiculo


@router.put(
    "/{vehiculo_id}",
    response_model=VehiculoRead,
    summary="Actualizar vehículo",
    dependencies=[Depends(require_permissions("vehiculo:update"))]
)
async def update_vehiculo(
    vehiculo_id: int,
    data: VehiculoUpdate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Vehiculo).where(Vehiculo.id_vehiculo == vehiculo_id)
    result = await session.execute(stmt)
    vehiculo = result.scalar_one_or_none()
    
    if not vehiculo:
        raise NotFoundException("Vehículo", vehiculo_id)
    
    # Verificar placa única si se cambia
    if data.placa and data.placa.strip().upper() != vehiculo.placa:
        stmt = select(Vehiculo).where(
            Vehiculo.placa == data.placa.strip().upper(),
            Vehiculo.id_vehiculo != vehiculo_id
        )
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException(f"Ya existe vehículo con placa '{data.placa}'")
        vehiculo.placa = data.placa.strip().upper()
    
    if data.id_tipo_vehiculo:
        from models.catalogos import TipoVehiculo
        stmt = select(TipoVehiculo).where(TipoVehiculo.id_tipo_vehiculo == data.id_tipo_vehiculo)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise ConflictException("Tipo de vehículo no encontrado")
        vehiculo.id_tipo_vehiculo = data.id_tipo_vehiculo
    
    if data.id_categoria:
        from models.catalogos import CategoriaVehiculo
        stmt = select(CategoriaVehiculo).where(CategoriaVehiculo.id_categoria == data.id_categoria)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise ConflictException("Categoría no encontrada")
        vehiculo.id_categoria = data.id_categoria
    
    if data.marca:
        vehiculo.marca = data.marca.strip()
    if data.modelo:
        vehiculo.modelo = data.modelo.strip()
    
    await session.commit()
    
    log_audit(logger, "UPDATE", "vehiculo", vehiculo_id, current_user.id_chofer,
              {"placa": vehiculo.placa})
    return vehiculo


@router.delete(
    "/{vehiculo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar vehículo",
    dependencies=[Depends(require_permissions("vehiculo:delete"))]
)
async def delete_vehiculo(
    vehiculo_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(Vehiculo).where(Vehiculo.id_vehiculo == vehiculo_id)
    result = await session.execute(stmt)
    vehiculo = result.scalar_one_or_none()
    
    if not vehiculo:
        raise NotFoundException("Vehículo", vehiculo_id)
    
    # Verificar dependencias
    from models.movimientos_vehiculo import IngresoVehiculo
    stmt = select(IngresoVehiculo).where(IngresoVehiculo.id_vehiculo == vehiculo_id).limit(1)
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException("No se puede eliminar: tiene ingresos asociados")
    
    await session.delete(vehiculo)
    await session.commit()
    
    log_audit(logger, "DELETE", "vehiculo", vehiculo_id, current_user.id_chofer,
              {"placa": vehiculo.placa})


@router.get(
    "/{vehiculo_id}/estado",
    summary="Estado actual del vehículo",
    dependencies=[Depends(require_permissions("vehiculo:read"))]
)
async def get_vehiculo_estado(
    vehiculo_id: int,
    session: AsyncSession = Depends(get_async_session)
):
    """Obtiene estado actual (DENTRO/FUERA) y último ingreso si está DENTRO"""
    from models.movimientos_vehiculo import IngresoVehiculo
    from models.enums import EstadoVisita
    
    stmt = select(Vehiculo).where(Vehiculo.id_vehiculo == vehiculo_id)
    result = await session.execute(stmt)
    vehiculo = result.scalar_one_or_none()
    if not vehiculo:
        raise NotFoundException("Vehículo", vehiculo_id)
    
    # Buscar ingreso abierto
    stmt = select(IngresoVehiculo).where(
        IngresoVehiculo.id_vehiculo == vehiculo_id,
        IngresoVehiculo.estado == EstadoVisita.DENTRO
    )
    result = await session.execute(stmt)
    ingreso_abierto = result.scalar_one_or_none()
    
    if ingreso_abierto:
        # Cargar relaciones
        from models.personas_vehiculos import Chofer
        stmt = select(Chofer).where(Chofer.id_chofer == ingreso_abierto.id_chofer)
        result = await session.execute(stmt)
        chofer = result.scalar_one_or_none()
        
        return {
            "vehiculo_id": vehiculo_id,
            "placa": vehiculo.placa,
            "estado": "DENTRO",
            "ingreso": {
                "id_ingreso": ingreso_abierto.id_ingreso,
                "ingresado_en": ingreso_abierto.ingresado_en,
                "procedencia": ingreso_abierto.procedencia,
                "chofer": chofer.nombre_completo if chofer else None,
                "chofer_brevete": chofer.brevete if chofer else None,
            }
        }
    else:
        return {
            "vehiculo_id": vehiculo_id,
            "placa": vehiculo.placa,
            "estado": "FUERA",
            "ingreso": None
        }