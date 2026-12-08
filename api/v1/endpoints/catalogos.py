"""
Endpoints de Catálogos (Tipos Vehículo, Categorías, Navieras, Tipos Nave)
"""
from typing import Optional, TypeVar
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy import select
from sqlalchemy.orm import InstrumentedAttribute

from database import get_async_session_factory
from models.catalogos import TipoVehiculo, CategoriaVehiculo, Naviera, TipoNave
from schemas.catalogos import (
    TipoVehiculoCreate, TipoVehiculoRead,
    CategoriaVehiculoCreate, CategoriaVehiculoRead,
    NavieraCreate, NavieraRead,
    TipoNaveCreate, TipoNaveRead,
)
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, ConflictException
from core.logging_config import log_audit, get_logger
from models.personas_vehiculos import Chofer

router = APIRouter()
logger = get_logger(__name__)
ModelT = TypeVar("ModelT")


# ============================================================
# HELPERS
# ============================================================

async def get_or_404(
    session: AsyncSession,
    model: type[ModelT],
    id_field: InstrumentedAttribute[int],
    id_value: int,
    resource_name: str,
) -> ModelT:
    """Obtiene entidad o lanza 404"""
    stmt = select(model).where(id_field == id_value)
    result = await session.execute(stmt)
    entity = result.scalar_one_or_none()
    if not entity:
        raise NotFoundException(resource_name, id_value)
    return entity


# ============================================================
# TIPOS VEHÍCULO
# ============================================================

@router.get(
    "/tipos-vehiculo",
    response_model=list[TipoVehiculoRead],
    summary="Listar tipos de vehículo",
    dependencies=[Depends(require_permissions("catalogo:read"))]
)
async def list_tipos_vehiculo(
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        stmt = select(TipoVehiculo).order_by(TipoVehiculo.nombre)
        result = await session.execute(stmt)
        return result.scalars().all()


@router.post(
    "/tipos-vehiculo",
    response_model=TipoVehiculoRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear tipo de vehículo",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def create_tipo_vehiculo(
    data: TipoVehiculoCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        # Verificar duplicado
        stmt = select(TipoVehiculo).where(TipoVehiculo.nombre == data.nombre)
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException(f"Ya existe tipo de vehículo '{data.nombre.value}'")
        
        tipo = TipoVehiculo(nombre=data.nombre)
        session.add(tipo)
        await session.flush()
        await session.commit()
        
        log_audit(logger, "CREATE", "tipo_vehiculo", tipo.id_tipo_vehiculo, current_user.id_chofer,
                  {"nombre": tipo.nombre.value})
        return tipo


@router.get(
    "/tipos-vehiculo/{tipo_id}",
    response_model=TipoVehiculoRead,
    summary="Obtener tipo de vehículo",
    dependencies=[Depends(require_permissions("catalogo:read"))]
)
async def get_tipo_vehiculo(
    tipo_id: int,
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        return await get_or_404(session, TipoVehiculo, TipoVehiculo.id_tipo_vehiculo, tipo_id, "TipoVehiculo")


@router.put(
    "/tipos-vehiculo/{tipo_id}",
    response_model=TipoVehiculoRead,
    summary="Actualizar tipo de vehículo",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def update_tipo_vehiculo(
    tipo_id: int,
    data: TipoVehiculoCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        tipo = await get_or_404(session, TipoVehiculo, TipoVehiculo.id_tipo_vehiculo, tipo_id, "TipoVehiculo")
        
        # Verificar duplicado (excluyendo el actual)
        stmt = select(TipoVehiculo).where(
            TipoVehiculo.nombre == data.nombre,
            TipoVehiculo.id_tipo_vehiculo != tipo_id
        )
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException(f"Ya existe tipo de vehículo '{data.nombre.value}'")
        
        tipo.nombre = data.nombre
        await session.commit()
    
    log_audit(logger, "UPDATE", "tipo_vehiculo", tipo_id, current_user.id_chofer,
              {"nombre_nuevo": data.nombre.value})
    return tipo


@router.delete(
    "/tipos-vehiculo/{tipo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar tipo de vehículo",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def delete_tipo_vehiculo(
    tipo_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        tipo = await get_or_404(session, TipoVehiculo, TipoVehiculo.id_tipo_vehiculo, tipo_id, "TipoVehiculo")
        
        # Verificar si hay vehículos usando este tipo
        from models.personas_vehiculos import Vehiculo
        stmt = select(Vehiculo).where(Vehiculo.id_tipo_vehiculo == tipo_id).limit(1)
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException("No se puede eliminar: hay vehículos usando este tipo")
        
        await session.delete(tipo)
        await session.commit()
        
        log_audit(logger, "DELETE", "tipo_vehiculo", tipo_id, current_user.id_chofer)


# ============================================================
# CATEGORÍAS VEHÍCULO
# ============================================================

@router.get(
    "/categorias-vehiculo",
    response_model=list[CategoriaVehiculoRead],
    summary="Listar categorías de vehículo",
    dependencies=[Depends(require_permissions("catalogo:read"))]
)
async def list_categorias_vehiculo(
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        stmt = select(CategoriaVehiculo).order_by(CategoriaVehiculo.nombre)
        result = await session.execute(stmt)
        return result.scalars().all()


@router.post(
    "/categorias-vehiculo",
    response_model=CategoriaVehiculoRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear categoría de vehículo",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def create_categoria_vehiculo(
    data: CategoriaVehiculoCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        stmt = select(CategoriaVehiculo).where(CategoriaVehiculo.nombre == data.nombre)
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException(f"Ya existe categoría '{data.nombre.value}'")
        
        categoria = CategoriaVehiculo(nombre=data.nombre)
        session.add(categoria)
        await session.flush()
        await session.commit()
        
        log_audit(logger, "CREATE", "categoria_vehiculo", categoria.id_categoria, current_user.id_chofer,
                  {"nombre": categoria.nombre.value})
        return categoria


@router.get(
    "/categorias-vehiculo/{cat_id}",
    response_model=CategoriaVehiculoRead,
    summary="Obtener categoría de vehículo",
    dependencies=[Depends(require_permissions("catalogo:read"))]
)
async def get_categoria_vehiculo(
    cat_id: int,
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        return await get_or_404(session, CategoriaVehiculo, CategoriaVehiculo.id_categoria, cat_id, "CategoriaVehiculo")


@router.put(
    "/categorias-vehiculo/{cat_id}",
    response_model=CategoriaVehiculoRead,
    summary="Actualizar categoría de vehículo",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def update_categoria_vehiculo(
    cat_id: int,
    data: CategoriaVehiculoCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        categoria = await get_or_404(session, CategoriaVehiculo, CategoriaVehiculo.id_categoria, cat_id, "CategoriaVehiculo")
    
    stmt = select(CategoriaVehiculo).where(
        CategoriaVehiculo.nombre == data.nombre,
        CategoriaVehiculo.id_categoria != cat_id
    )
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException(f"Ya existe categoría '{data.nombre.value}'")
    
    categoria.nombre = data.nombre
    await session.commit()
    
    log_audit(logger, "UPDATE", "categoria_vehiculo", cat_id, current_user.id_chofer,
              {"nombre_nuevo": data.nombre.value})
    return categoria


@router.delete(
    "/categorias-vehiculo/{cat_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar categoría de vehículo",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def delete_categoria_vehiculo(
    cat_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        categoria = await get_or_404(session, CategoriaVehiculo, CategoriaVehiculo.id_categoria, cat_id, "CategoriaVehiculo")
    
    from models.personas_vehiculos import Vehiculo
    stmt = select(Vehiculo).where(Vehiculo.id_categoria == cat_id).limit(1)
    result = await session.execute(stmt)
    if result.scalar_one_or_none():
        raise ConflictException("No se puede eliminar: hay vehículos usando esta categoría")
    
    await session.delete(categoria)
    await session.commit()
    
    log_audit(logger, "DELETE", "categoria_vehiculo", cat_id, current_user.id_chofer)


# ============================================================
# NAVIERAS
# ============================================================

@router.get(
    "/navieras",
    response_model=list[NavieraRead],
    summary="Listar navieras",
    dependencies=[Depends(require_permissions("catalogo:read"))]
)
async def list_navieras(
    q: Optional[str] = Query(None, description="Buscar por nombre"),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        stmt = select(Naviera).order_by(Naviera.nombre)
        if q:
            stmt = stmt.where(Naviera.nombre.ilike(f"%{q}%"))
        result = await session.execute(stmt)
        return result.scalars().all()


@router.post(
    "/navieras",
    response_model=NavieraRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear naviera",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def create_naviera(
    data: NavieraCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        stmt = select(Naviera).where(Naviera.nombre == data.nombre.strip())
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException(f"Ya existe naviera '{data.nombre}'")
        
        naviera = Naviera(nombre=data.nombre.strip())
        session.add(naviera)
        await session.flush()
        await session.commit()
        
        log_audit(logger, "CREATE", "naviera", naviera.id_naviera, current_user.id_chofer,
                  {"nombre": naviera.nombre})
        return naviera


@router.get(
    "/navieras/{naviera_id}",
    response_model=NavieraRead,
    summary="Obtener naviera",
    dependencies=[Depends(require_permissions("catalogo:read"))]
)
async def get_naviera(
    naviera_id: int,
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        return await get_or_404(session, Naviera, Naviera.id_naviera, naviera_id, "Naviera")


@router.put(
    "/navieras/{naviera_id}",
    response_model=NavieraRead,
    summary="Actualizar naviera",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def update_naviera(
    naviera_id: int,
    data: NavieraCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        naviera = await get_or_404(session, Naviera, Naviera.id_naviera, naviera_id, "Naviera")
        
        stmt = select(Naviera).where(
            Naviera.nombre == data.nombre.strip(),
            Naviera.id_naviera != naviera_id
        )
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException(f"Ya existe naviera '{data.nombre}'")
        
        naviera.nombre = data.nombre.strip()
        await session.commit()
        
        log_audit(logger, "UPDATE", "naviera", naviera_id, current_user.id_chofer,
                  {"nombre_nuevo": data.nombre.strip()})
        return naviera


@router.delete(
    "/navieras/{naviera_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar naviera",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def delete_naviera(
    naviera_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        naviera = await get_or_404(session, Naviera, Naviera.id_naviera, naviera_id, "Naviera")
        
        from models.contenedores import SalidaContenedor
        stmt = select(SalidaContenedor).where(SalidaContenedor.id_naviera == naviera_id).limit(1)
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException("No se puede eliminar: hay salidas usando esta naviera")
        
        await session.delete(naviera)
        await session.commit()
        
        log_audit(logger, "DELETE", "naviera", naviera_id, current_user.id_chofer)


# ============================================================
# TIPOS NAVE
# ============================================================

@router.get(
    "/tipos-nave",
    response_model=list[TipoNaveRead],
    summary="Listar tipos de nave",
    dependencies=[Depends(require_permissions("catalogo:read"))]
)
async def list_tipos_nave(
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        stmt = select(TipoNave).order_by(TipoNave.nombre)
        result = await session.execute(stmt)
        return result.scalars().all()


@router.post(
    "/tipos-nave",
    response_model=TipoNaveRead,
    status_code=status.HTTP_201_CREATED,
    summary="Crear tipo de nave",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def create_tipo_nave(
    data: TipoNaveCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        stmt = select(TipoNave).where(TipoNave.nombre == data.nombre)
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException(f"Ya existe tipo de nave '{data.nombre.value}'")
        
        tipo = TipoNave(nombre=data.nombre)
        session.add(tipo)
        await session.flush()
        await session.commit()
        
        log_audit(logger, "CREATE", "tipo_nave", tipo.id_tipo_nave, current_user.id_chofer,
                  {"nombre": tipo.nombre.value})
        return tipo


@router.get(
    "/tipos-nave/{tipo_id}",
    response_model=TipoNaveRead,
    summary="Obtener tipo de nave",
    dependencies=[Depends(require_permissions("catalogo:read"))]
)
async def get_tipo_nave(
    tipo_id: int,
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        return await get_or_404(session, TipoNave, TipoNave.id_tipo_nave, tipo_id, "TipoNave")


@router.put(
    "/tipos-nave/{tipo_id}",
    response_model=TipoNaveRead,
    summary="Actualizar tipo de nave",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def update_tipo_nave(
    tipo_id: int,
    data: TipoNaveCreate,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        tipo = await get_or_404(session, TipoNave, TipoNave.id_tipo_nave, tipo_id, "TipoNave")
        
        stmt = select(TipoNave).where(
            TipoNave.nombre == data.nombre,
            TipoNave.id_tipo_nave != tipo_id
        )
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException(f"Ya existe tipo de nave '{data.nombre.value}'")
        
        tipo.nombre = data.nombre
        await session.commit()
        
        log_audit(logger, "UPDATE", "tipo_nave", tipo_id, current_user.id_chofer,
                  {"nombre_nuevo": data.nombre.value})
        return tipo


@router.delete(
    "/tipos-nave/{tipo_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar tipo de nave",
    dependencies=[Depends(require_permissions("catalogo:manage"))]
)
async def delete_tipo_nave(
    tipo_id: int,
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        tipo = await get_or_404(session, TipoNave, TipoNave.id_tipo_nave, tipo_id, "TipoNave")
        
        from models.contenedores import SalidaContenedor
        stmt = select(SalidaContenedor).where(SalidaContenedor.id_tipo_nave == tipo_id).limit(1)
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException("No se puede eliminar: hay salidas usando este tipo de nave")
        
        await session.delete(tipo)
        await session.commit()
        
        log_audit(logger, "DELETE", "tipo_nave", tipo_id, current_user.id_chofer)