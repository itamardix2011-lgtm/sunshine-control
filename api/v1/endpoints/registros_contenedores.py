"""Registro operativo de contenedores, compatible con el formato de LogiContainer."""
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import BusinessRuleException, ConflictException, NotFoundException
from core.logging_config import get_logger, log_audit
from database import get_async_session
from models.contenedores import Contenedor
from models.contenedor_carga import ContenedorCarga
from models.personas_vehiculos import Chofer
from models.registro_contenedor import RegistroContenedor
from schemas.registros_contenedor import (
    RegistroContenedorCreate,
    RegistroContenedorPage,
    RegistroContenedorRead,
)

router = APIRouter()
logger = get_logger(__name__)


def apply_filters(stmt, q: Optional[str], estado: Optional[str]):
    if q:
        needle = f"%{q.strip()}%"
        stmt = stmt.where(or_(
            RegistroContenedor.placa_tracto.ilike(needle),
            RegistroContenedor.codigo_contenedor.ilike(needle),
            RegistroContenedor.placa_carreta.ilike(needle),
            RegistroContenedor.conductor.ilike(needle),
            RegistroContenedor.empresa_transportista.ilike(needle),
            RegistroContenedor.contenido.ilike(needle),
            RegistroContenedor.destino.ilike(needle),
            RegistroContenedor.guia_transportista.ilike(needle),
            RegistroContenedor.guia_sunshine.ilike(needle),
            RegistroContenedor.precinto_sunshine.ilike(needle),
            RegistroContenedor.precinto_senasa.ilike(needle),
            RegistroContenedor.precinto_aphis.ilike(needle),
        ))
    if estado:
        stmt = stmt.where(RegistroContenedor.estado == estado)
    return stmt


async def link_vehicle(session: AsyncSession, data: RegistroContenedorCreate) -> Optional[int]:
    tracto = data.placa_tracto
    carreta = data.placa_carreta
    if not tracto or not carreta:
        return None
    result = await session.execute(select(Contenedor).where(
        Contenedor.placa_tracto == tracto,
        Contenedor.placa_carreta == carreta,
    ))
    existing = result.scalar_one_or_none()
    if existing:
        if data.marca and data.marca != existing.marca_contenedor:
            existing.marca_contenedor = data.marca
        return existing.id_contenedor
    if not data.marca:
        return None
    vehicle = Contenedor(
        placa_tracto=tracto,
        placa_carreta=carreta,
        marca_contenedor=data.marca,
    )
    session.add(vehicle)
    await session.flush()
    return vehicle.id_contenedor


async def payload_for_save(
    session: AsyncSession,
    data: RegistroContenedorCreate,
) -> dict:
    values = data.model_dump()
    if values["id_chofer"]:
        result = await session.execute(select(Chofer).where(Chofer.id_chofer == values["id_chofer"]))
        driver = result.scalar_one_or_none()
        if not driver:
            raise NotFoundException("Chofer", values["id_chofer"])
        values["conductor"] = values["conductor"] or driver.nombre_completo
        values["brevete"] = values["brevete"] or driver.brevete

    catalog_item = await session.scalar(select(ContenedorCarga).where(
        ContenedorCarga.codigo == values["codigo_contenedor"]
    ))
    if not catalog_item:
        raise NotFoundException("Contenedor", values["codigo_contenedor"])

    departure_fields = (
        "placa_carreta", "marca", "empresa_transportista", "guia_transportista",
        "guia_sunshine", "nave", "precinto_sunshine", "precinto_senasa",
        "precinto_aphis", "contenido", "destino",
    )
    if values["hora_salida"] is None:
        if values["estado"] == "DESPACHADO":
            raise BusinessRuleException(
                "Indica la hora de salida para marcar el contenedor como despachado"
            )
        for field in departure_fields:
            values[field] = None
        if values["estado"] != "RETENIDO":
            values["estado"] = "PATIO"
    else:
        values["estado"] = "DESPACHADO"
    return values


async def ensure_no_open_container(session: AsyncSession, codigo: str, exclude_id: Optional[int] = None) -> None:
    stmt = select(RegistroContenedor.id_registro).where(
        RegistroContenedor.codigo_contenedor == codigo,
        RegistroContenedor.hora_salida.is_(None),
        RegistroContenedor.estado.in_(("PATIO", "RETENIDO")),
    )
    if exclude_id is not None:
        stmt = stmt.where(RegistroContenedor.id_registro != exclude_id)
    if await session.scalar(stmt):
        raise ConflictException(f"El contenedor {codigo} ya tiene un ingreso abierto en patio")


@router.get(
    "/ultimo/{codigo_contenedor}",
    response_model=RegistroContenedorRead,
    summary="Obtener último movimiento de un contenedor",
    dependencies=[Depends(require_permissions("contenedor:read"))],
)
async def get_ultimo_movimiento(
    codigo_contenedor: str,
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(
        select(RegistroContenedor).where(
            RegistroContenedor.codigo_contenedor == codigo_contenedor.upper()
        ).order_by(
            RegistroContenedor.fecha.desc(), RegistroContenedor.id_registro.desc()
        ).limit(1)
    )
    registro = result.scalar_one_or_none()
    if not registro:
        raise NotFoundException("Movimiento", codigo_contenedor)
    return registro


@router.get(
    "/chofer/{chofer_id}/ultimo",
    response_model=RegistroContenedorRead,
    summary="Obtener último movimiento del chofer para autocompletar su unidad",
    dependencies=[Depends(require_permissions("contenedor:read"))],
)
async def get_ultimo_movimiento_chofer(
    chofer_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(
        select(RegistroContenedor).where(
            RegistroContenedor.id_chofer == chofer_id
        ).order_by(
            RegistroContenedor.fecha.desc(), RegistroContenedor.id_registro.desc()
        ).limit(1)
    )
    registro = result.scalar_one_or_none()
    if not registro:
        raise NotFoundException("Movimiento del chofer", chofer_id)
    return registro


@router.get(
    "",
    response_model=RegistroContenedorPage,
    summary="Listar movimientos de contenedores",
    dependencies=[Depends(require_permissions("contenedor:read"))],
)
async def list_registros(
    q: Optional[str] = Query(None, max_length=120),
    estado: Optional[str] = Query(None, pattern="^(PATIO|DESPACHADO|RETENIDO)$"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    session: AsyncSession = Depends(get_async_session),
):
    base = apply_filters(select(RegistroContenedor), q, None)
    filtered = apply_filters(select(RegistroContenedor), q, estado)
    total = await session.scalar(select(func.count()).select_from(filtered.subquery())) or 0
    page_query = filtered.order_by(
        RegistroContenedor.fecha.desc(), RegistroContenedor.id_registro.desc()
    ).offset((page - 1) * page_size).limit(page_size)
    result = await session.execute(page_query)
    items = result.scalars().all()

    counts = {}
    for state in ("PATIO", "DESPACHADO", "RETENIDO"):
        counts[state] = await session.scalar(
            select(func.count()).select_from(
                base.where(RegistroContenedor.estado == state).subquery()
            )
        ) or 0
    return RegistroContenedorPage(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        en_patio=counts["PATIO"],
        despachados=counts["DESPACHADO"],
        retenidos=counts["RETENIDO"],
    )


@router.get(
    "/{registro_id}",
    response_model=RegistroContenedorRead,
    summary="Obtener un movimiento de contenedor por id",
    dependencies=[Depends(require_permissions("contenedor:read"))],
)
async def get_registro(
    registro_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    registro = await session.get(RegistroContenedor, registro_id)
    if not registro:
        raise NotFoundException("Registro de contenedor", registro_id)
    return registro


@router.get(
    "/{registro_id}",
    response_model=RegistroContenedorRead,
    summary="Obtener movimiento de contenedor por ID",
    dependencies=[Depends(require_permissions("contenedor:read"))],
)
async def get_registro(
    registro_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(select(RegistroContenedor).where(
        RegistroContenedor.id_registro == registro_id
    ))
    registro = result.scalar_one_or_none()
    if not registro:
        raise NotFoundException("Registro de contenedor", registro_id)
    return registro


@router.post(
    "",
    response_model=RegistroContenedorRead,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar movimiento de contenedor",
    dependencies=[Depends(require_permissions("contenedor:create"))],
)
async def create_registro(
    data: RegistroContenedorCreate,
    current_user=Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    if not data.hora_ingreso:
        raise BusinessRuleException("Indica la hora de ingreso del contenedor")
    if not data.id_chofer:
        raise BusinessRuleException("Selecciona el chofer responsable del ingreso")
    if not data.placa_tracto:
        raise BusinessRuleException("Indica la placa del tracto que ingresa")
    if data.hora_salida:
        raise BusinessRuleException("Primero registra el ingreso; la salida se registra desde el movimiento abierto")
    await ensure_no_open_container(session, data.codigo_contenedor)
    values = await payload_for_save(session, data)
    values["estado"] = "PATIO"
    values["hora_salida"] = None
    values["id_contenedor"] = await link_vehicle(session, data)
    registro = RegistroContenedor(**values)
    session.add(registro)
    await session.commit()
    await session.refresh(registro)
    actor = getattr(current_user, "username", getattr(current_user, "brevete", "sistema"))
    log_audit(logger, "CREATE", "registro_contenedor", registro.id_registro, actor,
              {"estado": registro.estado, "placa_tracto": registro.placa_tracto})
    return registro


@router.put(
    "/{registro_id}",
    response_model=RegistroContenedorRead,
    summary="Actualizar movimiento de contenedor",
    dependencies=[Depends(require_permissions("contenedor:update"))],
)
async def update_registro(
    registro_id: int,
    data: RegistroContenedorCreate,
    current_user=Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(select(RegistroContenedor).where(
        RegistroContenedor.id_registro == registro_id
    ))
    registro = result.scalar_one_or_none()
    if not registro:
        raise NotFoundException("Registro de contenedor", registro_id)
    if data.hora_salida and (not data.id_chofer or not data.placa_tracto):
        raise BusinessRuleException("Para registrar la salida se requieren el chofer y la placa del tracto")
    if data.hora_salida and not registro.hora_salida and not data.hora_ingreso:
        raise BusinessRuleException("El movimiento debe conservar una hora de ingreso")
    await ensure_no_open_container(session, data.codigo_contenedor, exclude_id=registro_id)
    values = await payload_for_save(session, data)
    values["id_contenedor"] = await link_vehicle(session, data)
    for key, value in values.items():
        setattr(registro, key, value)
    await session.commit()
    await session.refresh(registro)
    actor = getattr(current_user, "username", getattr(current_user, "brevete", "sistema"))
    log_audit(logger, "UPDATE", "registro_contenedor", registro_id, actor,
              {"estado": registro.estado})
    return registro


@router.delete(
    "/{registro_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar registro de contenedor",
    dependencies=[Depends(require_permissions("contenedor:delete"))],
)
async def delete_registro(
    registro_id: int,
    current_user=Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(select(RegistroContenedor).where(
        RegistroContenedor.id_registro == registro_id
    ))
    registro = result.scalar_one_or_none()
    if not registro:
        raise NotFoundException("Registro de contenedor", registro_id)
    actor = getattr(current_user, "username", getattr(current_user, "brevete", "sistema"))
    await session.delete(registro)
    await session.commit()
    log_audit(logger, "DELETE", "registro_contenedor", registro_id, actor)
