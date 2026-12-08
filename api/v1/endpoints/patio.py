"""
Endpoints de Estados de Patio - Tracking operacional en playa
"""
from typing import Optional, List
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, Query, status, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc, case
from sqlalchemy.orm import selectinload, joinedload

from database import get_async_session
from models.patio import (
    EstadoPatioVehiculo, HistorialPatioVehiculo,
    EstadoPatioContenedor, HistorialPatioContenedor,
    EstadoPatio, MotivoRetencion, TipoMovimientoPatio
)
from models.movimientos_vehiculo import IngresoVehiculo
from models.contenedores import IngresoContenedor
from models.registro_contenedor import RegistroContenedor
from models.personas_vehiculos import Chofer, Vehiculo
from schemas.patio import (
    EstadoPatioVehiculoRead, EstadoPatioVehiculoCreate, EstadoPatioVehiculoUpdate,
    HistorialPatioVehiculoRead,
    EstadoPatioContenedorRead, EstadoPatioContenedorCreate, EstadoPatioContenedorUpdate,
    HistorialPatioContenedorRead,
    CambioEstadoRapido, DashboardPatio, MovimientoPatioReciente, FiltroPatio,
    ContenedorPatioMovimiento, CambioEstadoMovimiento,
)
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException, ConflictException, BusinessRuleException
from core.audit_utils import get_audit_logger
from core.logging_config import get_logger, log_audit

router = APIRouter()
logger = get_logger(__name__)


# ============================================================
# HELPERS
# ============================================================

async def get_estado_patio_vehiculo_or_create(
    session: AsyncSession,
    id_ingreso: int,
    current_user: Chofer
) -> EstadoPatioVehiculo:
    """Obtiene o crea estado de patio para un ingreso de vehículo"""
    stmt = select(EstadoPatioVehiculo).where(EstadoPatioVehiculo.id_ingreso == id_ingreso)
    result = await session.execute(stmt)
    estado = result.scalar_one_or_none()
    
    if not estado:
        # Crear estado inicial
        estado = EstadoPatioVehiculo(
            id_ingreso=id_ingreso,
            estado=EstadoPatio.EN_PATIO,
            fecha_estado_actual=datetime.now(),
            fecha_ingreso_patio=datetime.now(),
            registrado_por_id=current_user.id_chofer,
        )
        session.add(estado)
        await session.flush()
        
        # Registrar en historial
        historial = HistorialPatioVehiculo(
            id_estado_patio=estado.id_estado,
            tipo_movimiento=TipoMovimientoPatio.INGRESO,
            estado_anterior=None,
            estado_nuevo=EstadoPatio.EN_PATIO,
            realizado_por_id=current_user.id_chofer,
            motivo="Ingreso a patio",
        )
        session.add(historial)
    
    return estado


async def get_estado_patio_contenedor_or_create(
    session: AsyncSession,
    id_ingreso: int,
    current_user: Chofer
) -> EstadoPatioContenedor:
    """Obtiene o crea estado de patio para un ingreso de contenedor"""
    stmt = select(EstadoPatioContenedor).where(EstadoPatioContenedor.id_ingreso == id_ingreso)
    result = await session.execute(stmt)
    estado = result.scalar_one_or_none()
    
    if not estado:
        estado = EstadoPatioContenedor(
            id_ingreso=id_ingreso,
            estado=EstadoPatio.EN_PATIO,
            fecha_estado_actual=datetime.now(),
            fecha_ingreso_patio=datetime.now(),
            registrado_por_id=current_user.id_chofer,
        )
        session.add(estado)
        await session.flush()
        
        historial = HistorialPatioContenedor(
            id_estado_patio=estado.id_estado,
            tipo_movimiento=TipoMovimientoPatio.INGRESO,
            estado_anterior=None,
            estado_nuevo=EstadoPatio.EN_PATIO,
            realizado_por_id=current_user.id_chofer,
            motivo="Ingreso a patio",
        )
        session.add(historial)
    
    return estado


async def registrar_cambio_estado_vehiculo(
    session: AsyncSession,
    estado_patio: EstadoPatioVehiculo,
    nuevo_estado: EstadoPatio,
    current_user: Chofer,
    tipo_movimiento: TipoMovimientoPatio,
    motivo: Optional[str] = None,
    zona: Optional[str] = None,
    posicion: Optional[str] = None,
    metadata_json: Optional[str] = None
):
    """Registra cambio de estado en historial y actualiza estado actual"""
    estado_anterior = estado_patio.estado
    
    # Actualizar estado actual
    estado_patio.estado = nuevo_estado
    estado_patio.fecha_estado_actual = datetime.now()
    estado_patio.registrado_por_id = current_user.id_chofer
    
    if zona:
        estado_patio.zona = zona
    if posicion:
        estado_patio.posicion = posicion
    
    # Fechas especiales
    if nuevo_estado == EstadoPatio.DESPACHADO and not estado_patio.fecha_despacho:
        estado_patio.fecha_despacho = datetime.now()
    if nuevo_estado == EstadoPatio.EN_PATIO and estado_patio.fecha_salida_patio:
        estado_patio.fecha_salida_patio = None  # Reingreso
    
    # Registrar en historial
    historial = HistorialPatioVehiculo(
        id_estado_patio=estado_patio.id_estado,
        tipo_movimiento=tipo_movimiento,
        estado_anterior=estado_anterior,
        estado_nuevo=nuevo_estado,
        realizado_por_id=current_user.id_chofer,
        motivo=motivo,
        zona=zona,
        posicion=posicion,
        metadata_json=metadata_json,
    )
    session.add(historial)
    
    return estado_patio


async def registrar_cambio_estado_contenedor(
    session: AsyncSession,
    estado_patio: EstadoPatioContenedor,
    nuevo_estado: EstadoPatio,
    current_user: Chofer,
    tipo_movimiento: TipoMovimientoPatio,
    motivo: Optional[str] = None,
    zona: Optional[str] = None,
    posicion: Optional[str] = None,
    temperatura_actual: Optional[float] = None,
    precintos_verificados: Optional[bool] = None,
    precintos_intactos: Optional[bool] = None,
    metadata_json: Optional[str] = None
):
    """Registra cambio de estado para contenedor"""
    estado_anterior = estado_patio.estado
    
    estado_patio.estado = nuevo_estado
    estado_patio.fecha_estado_actual = datetime.now()
    estado_patio.registrado_por_id = current_user.id_chofer
    
    if zona:
        estado_patio.zona = zona
    if posicion:
        estado_patio.posicion = posicion
    if temperatura_actual is not None:
        estado_patio.temperatura_actual = temperatura_actual
    if precintos_verificados is not None:
        estado_patio.precintos_verificados = precintos_verificados
    if precintos_intactos is not None:
        estado_patio.precintos_intactos = precintos_intactos
    
    if nuevo_estado == EstadoPatio.DESPACHADO and not estado_patio.fecha_despacho:
        estado_patio.fecha_despacho = datetime.now()
    
    historial = HistorialPatioContenedor(
        id_estado_patio=estado_patio.id_estado,
        tipo_movimiento=tipo_movimiento,
        estado_anterior=estado_anterior,
        estado_nuevo=nuevo_estado,
        realizado_por_id=current_user.id_chofer,
        motivo=motivo,
        zona=zona,
        posicion=posicion,
        metadata_json=metadata_json,
    )
    session.add(historial)
    
    return estado_patio


# ============================================================
# DASHBOARD PATIO
# ============================================================

@router.get(
    "/dashboard",
    response_model=DashboardPatio,
    summary="Dashboard de patio - Vista general operacional",
    dependencies=[Depends(require_permissions("patio:read"))]
)
async def get_patio_dashboard(
    session: AsyncSession = Depends(get_async_session)
):
    """Resumen ejecutivo para monitor de patio/playa"""
    
    # Contar vehículos por estado
    stmt = select(
        EstadoPatioVehiculo.estado,
        func.count(EstadoPatioVehiculo.id_estado)
    ).group_by(EstadoPatioVehiculo.estado)
    result = await session.execute(stmt)
    vehiculos_por_estado = {row[0].value: row[1] for row in result.all()}
    
    # Contar contenedores por estado
    stmt = select(
        EstadoPatioContenedor.estado,
        func.count(EstadoPatioContenedor.id_estado)
    ).group_by(EstadoPatioContenedor.estado)
    result = await session.execute(stmt)
    contenedores_por_estado = {row[0].value: row[1] for row in result.all()}
    
    # Totales
    total_vehiculos = sum(vehiculos_por_estado.values())
    total_contenedores = sum(contenedores_por_estado.values())
    
    # Alertas: retenidos sin motivo
    stmt = select(func.count(EstadoPatioVehiculo.id_estado)).where(
        EstadoPatioVehiculo.estado == EstadoPatio.RETENIDO,
        EstadoPatioVehiculo.motivo_retencion.is_(None)
    )
    result = await session.execute(stmt)
    vehiculos_retenidos_sin_motivo = result.scalar() or 0
    
    stmt = select(func.count(EstadoPatioContenedor.id_estado)).where(
        EstadoPatioContenedor.estado == EstadoPatio.RETENIDO,
        EstadoPatioContenedor.motivo_retencion.is_(None)
    )
    result = await session.execute(stmt)
    contenedores_retenidos_sin_motivo = result.scalar() or 0
    
    # Alertas: observación > 24h
    hace_24h = datetime.now() - timedelta(hours=24)
    stmt = select(func.count(EstadoPatioVehiculo.id_estado)).where(
        EstadoPatioVehiculo.estado == EstadoPatio.EN_OBSERVACION,
        EstadoPatioVehiculo.fecha_estado_actual < hace_24h
    )
    result = await session.execute(stmt)
    vehiculos_obs_24h = result.scalar() or 0
    
    stmt = select(func.count(EstadoPatioContenedor.id_estado)).where(
        EstadoPatioContenedor.estado == EstadoPatio.EN_OBSERVACION,
        EstadoPatioContenedor.fecha_estado_actual < hace_24h
    )
    result = await session.execute(stmt)
    contenedores_obs_24h = result.scalar() or 0
    
    # Reefers sin temperatura registrada
    stmt = select(func.count(EstadoPatioContenedor.id_estado)).where(
        EstadoPatioContenedor.temperatura_actual.is_(None),
        EstadoPatioContenedor.temperatura_registro.isnot(None)
    )
    result = await session.execute(stmt)
    reefers_sin_temp = result.scalar() or 0
    
    # Últimos movimientos (últimas 2h)
    hace_2h = datetime.now() - timedelta(hours=2)
    
    movimientos = []
    
    # Vehículos
    stmt = select(HistorialPatioVehiculo).options(
        selectinload(HistorialPatioVehiculo.estado_patio).selectinload(EstadoPatioVehiculo.ingreso).selectinload(IngresoVehiculo.vehiculo),
        selectinload(HistorialPatioVehiculo.realizado_por)
    ).where(HistorialPatioVehiculo.realizado_en >= hace_2h).order_by(desc(HistorialPatioVehiculo.realizado_en)).limit(10)
    result = await session.execute(stmt)
    for h in result.scalars().all():
        ingreso = h.estado_patio.ingreso
        vehiculo = ingreso.vehiculo if ingreso else None
        movimientos.append(MovimientoPatioReciente(
            tipo="vehiculo",
            placa_identificador=vehiculo.placa if vehiculo else f"Ingreso #{ingreso.id_ingreso if ingreso else 'N/A'}",
            estado_anterior=h.estado_anterior,
            estado_nuevo=h.estado_nuevo,
            realizado_por=h.realizado_por.nombre_completo if h.realizado_por else "Sistema",
            realizado_en=h.realizado_en,
            zona=h.zona,
        ))
    
    # Contenedores
    from models.contenedores import IngresoContenedor
    stmt = select(HistorialPatioContenedor).options(
        selectinload(HistorialPatioContenedor.estado_patio).selectinload(EstadoPatioContenedor.ingreso).selectinload(IngresoContenedor.contenedor),
        selectinload(HistorialPatioContenedor.realizado_por)
    ).where(HistorialPatioContenedor.realizado_en >= hace_2h).order_by(desc(HistorialPatioContenedor.realizado_en)).limit(10)
    result = await session.execute(stmt)
    for h in result.scalars().all():
        ingreso = h.estado_patio.ingreso
        contenedor = ingreso.contenedor if ingreso else None
        if contenedor:
            id_str = f"{contenedor.placa_tracto}/{contenedor.placa_carreta}"
        else:
            id_str = f"Ingreso #{ingreso.id_ingreso if ingreso else 'N/A'}"
        movimientos.append(MovimientoPatioReciente(
            tipo="contenedor",
            placa_identificador=id_str,
            estado_anterior=h.estado_anterior,
            estado_nuevo=h.estado_nuevo,
            realizado_por=h.realizado_por.nombre_completo if h.realizado_por else "Sistema",
            realizado_en=h.realizado_en,
            zona=h.zona,
        ))
    
    # Ordenar por fecha desc
    movimientos.sort(key=lambda x: x.realizado_en, reverse=True)
    movimientos = movimientos[:15]
    
    return DashboardPatio(
        total_en_patio=vehiculos_por_estado.get("EN_PATIO", 0) + contenedores_por_estado.get("EN_PATIO", 0),
        total_en_observacion=vehiculos_por_estado.get("EN_OBSERVACION", 0) + contenedores_por_estado.get("EN_OBSERVACION", 0),
        total_retenidos=vehiculos_por_estado.get("RETENIDO", 0) + contenedores_por_estado.get("RETENIDO", 0),
        total_en_carga=vehiculos_por_estado.get("EN_CARGA", 0) + contenedores_por_estado.get("EN_CARGA", 0),
        total_despachados=vehiculos_por_estado.get("DESPACHADO", 0) + contenedores_por_estado.get("DESPACHADO", 0),
        total_en_transito=vehiculos_por_estado.get("EN_TRANSITO", 0) + contenedores_por_estado.get("EN_TRANSITO", 0),
        vehiculos_por_estado=vehiculos_por_estado,
        contenedores_por_estado=contenedores_por_estado,
        retenidos_sin_motivo=vehiculos_retenidos_sin_motivo + contenedores_retenidos_sin_motivo,
        observacion_mas_24h=vehiculos_obs_24h + contenedores_obs_24h,
        reefers_sin_temperatura=reefers_sin_temp,
        ultimos_movimientos=movimientos,
    )


# ============================================================
# CAMBIO RÁPIDO DE ESTADO (App móvil / Portería)
# ============================================================

@router.post(
    "/cambio-estado-rapido",
    summary="Cambio rápido de estado - Para app móvil/portería",
    description="""
    Endpoint único para cambiar estado desde app móvil:
    - Escanea QR/placa → selecciona nuevo estado → confirma
    - Valida transiciones permitidas
    - Registra en historial automáticamente
    """,
    dependencies=[Depends(require_permissions("patio:update"))]
)
async def cambio_estado_rapido(
    data: CambioEstadoRapido,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    if data.tipo == "vehiculo":
        # Verificar ingreso existe y está DENTRO
        stmt = select(IngresoVehiculo).where(
            IngresoVehiculo.id_ingreso == data.id_ingreso,
            IngresoVehiculo.estado == "DENTRO"
        )
        result = await session.execute(stmt)
        ingreso = result.scalar_one_or_none()
        if not ingreso:
            raise NotFoundException("Ingreso de vehículo", data.id_ingreso)
        
        # Obtener/crear estado patio
        estado_patio = await get_estado_patio_vehiculo_or_create(session, data.id_ingreso, current_user)
        
        # Validar transición
        if not _transicion_valida_vehiculo(estado_patio.estado, data.nuevo_estado):
            raise BusinessRuleException(
                f"Transición no permitida: {estado_patio.estado.value} → {data.nuevo_estado.value}"
            )
        
        # Determinar tipo de movimiento
        tipo_mov = _tipo_movimiento_por_estado(data.nuevo_estado)
        
        # Registrar cambio
        await registrar_cambio_estado_vehiculo(
            session, estado_patio, data.nuevo_estado, current_user,
            tipo_mov, data.motivo, data.zona, data.posicion
        )
        
        await session.commit()
        await session.refresh(estado_patio, ["ingreso", "registrado_por"])
        
        audit = get_audit_logger(session, current_user, None)
        await audit.log_update("estado_patio_vehiculo", estado_patio.id_estado,
            {"estado": estado_patio.estado.value}, {"estado": data.nuevo_estado.value})
        
        return EstadoPatioVehiculoRead.model_validate(estado_patio)
    
    elif data.tipo == "contenedor":
        stmt = select(IngresoContenedor).where(
            IngresoContenedor.id_ingreso == data.id_ingreso,
            IngresoContenedor.estado == "DENTRO"
        )
        result = await session.execute(stmt)
        ingreso = result.scalar_one_or_none()
        if not ingreso:
            raise NotFoundException("Ingreso de contenedor", data.id_ingreso)
        
        estado_patio = await get_estado_patio_contenedor_or_create(session, data.id_ingreso, current_user)
        
        if not _transicion_valida_contenedor(estado_patio.estado, data.nuevo_estado):
            raise BusinessRuleException(
                f"Transición no permitida: {estado_patio.estado.value} → {data.nuevo_estado.value}"
            )
        
        tipo_mov = _tipo_movimiento_por_estado(data.nuevo_estado)
        
        await registrar_cambio_estado_contenedor(
            session, estado_patio, data.nuevo_estado, current_user,
            tipo_mov, data.motivo, data.zona, data.posicion,
            data.temperatura_actual, data.precintos_verificados, data.precintos_intactos
        )
        
        await session.commit()
        await session.refresh(estado_patio, ["ingreso", "registrado_por"])
        
        audit = get_audit_logger(session, current_user, None)
        await audit.log_update("estado_patio_contenedor", estado_patio.id_estado,
            {"estado": estado_patio.estado.value}, {"estado": data.nuevo_estado.value})
        
        return EstadoPatioContenedorRead.model_validate(estado_patio)
    
    else:
        raise BusinessRuleException("Tipo debe ser 'vehiculo' o 'contenedor'")


# ============================================================
# VALIDACIONES DE TRANSICIONES
# ============================================================

def _transicion_valida_vehiculo(estado_actual: EstadoPatio, estado_nuevo: EstadoPatio) -> bool:
    """Valida transiciones permitidas para vehículos"""
    transiciones = {
        EstadoPatio.EN_PATIO: [EstadoPatio.EN_OBSERVACION, EstadoPatio.RETENIDO, EstadoPatio.EN_CARGA, EstadoPatio.DESPACHADO, EstadoPatio.EN_TRANSITO],
        EstadoPatio.EN_OBSERVACION: [EstadoPatio.EN_PATIO, EstadoPatio.RETENIDO, EstadoPatio.DESPACHADO, EstadoPatio.EN_CARGA],
        EstadoPatio.RETENIDO: [EstadoPatio.EN_PATIO, EstadoPatio.EN_OBSERVACION],
        EstadoPatio.EN_CARGA: [EstadoPatio.EN_PATIO, EstadoPatio.DESPACHADO, EstadoPatio.EN_OBSERVACION],
        EstadoPatio.DESPACHADO: [EstadoPatio.EN_TRANSITO, EstadoPatio.EN_PATIO],  # Puede volver si cancela salida
        EstadoPatio.EN_TRANSITO: [EstadoPatio.EN_PATIO, EstadoPatio.DESPACHADO],
    }
    return estado_nuevo in transiciones.get(estado_actual, [])


def _transicion_valida_contenedor(estado_actual: EstadoPatio, estado_nuevo: EstadoPatio) -> bool:
    """Valida transiciones permitidas para contenedores"""
    transiciones = {
        EstadoPatio.EN_PATIO: [EstadoPatio.EN_OBSERVACION, EstadoPatio.RETENIDO, EstadoPatio.DESPACHADO, EstadoPatio.EN_TRANSITO],
        EstadoPatio.EN_OBSERVACION: [EstadoPatio.EN_PATIO, EstadoPatio.RETENIDO, EstadoPatio.DESPACHADO],
        EstadoPatio.RETENIDO: [EstadoPatio.EN_PATIO, EstadoPatio.EN_OBSERVACION],
        EstadoPatio.DESPACHADO: [EstadoPatio.EN_TRANSITO, EstadoPatio.EN_PATIO],
        EstadoPatio.EN_TRANSITO: [EstadoPatio.EN_PATIO, EstadoPatio.DESPACHADO],
    }
    return estado_nuevo in transiciones.get(estado_actual, [])


def _tipo_movimiento_por_estado(estado: EstadoPatio) -> TipoMovimientoPatio:
    """Mapea estado a tipo de movimiento"""
    mapa = {
        EstadoPatio.EN_OBSERVACION: TipoMovimientoPatio.INICIO_INSPECCION,
        EstadoPatio.RETENIDO: TipoMovimientoPatio.RETENCION,
        EstadoPatio.EN_CARGA: TipoMovimientoPatio.INICIO_CARGA,
        EstadoPatio.DESPACHADO: TipoMovimientoPatio.DESPACHO,
        EstadoPatio.EN_TRANSITO: TipoMovimientoPatio.TRASLADO,
        EstadoPatio.EN_PATIO: TipoMovimientoPatio.CAMBIO_ESTADO,
    }
    return mapa.get(estado, TipoMovimientoPatio.CAMBIO_ESTADO)


# ============================================================
# VEHÍCULOS - CRUD ESTADO PATIO
# ============================================================

@router.get(
    "/vehiculos",
    response_model=List[EstadoPatioVehiculoRead],
    summary="Listar estados de patio de vehículos",
    dependencies=[Depends(require_permissions("patio:read"))]
)
async def list_estados_patio_vehiculos(
    estado: Optional[EstadoPatio] = Query(None),
    zona: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(EstadoPatioVehiculo).options(
        selectinload(EstadoPatioVehiculo.ingreso).selectinload(IngresoVehiculo.vehiculo),
        selectinload(EstadoPatioVehiculo.registrado_por)
    ).order_by(desc(EstadoPatioVehiculo.fecha_estado_actual))
    
    if estado:
        stmt = stmt.where(EstadoPatioVehiculo.estado == estado)
    if zona:
        stmt = stmt.where(EstadoPatioVehiculo.zona == zona)
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    estados = result.scalars().all()
    
    # Enriquecer
    enriched = []
    for e in estados:
        e_dict = EstadoPatioVehiculoRead.model_validate(e).model_dump()
        if e.ingreso and e.ingreso.vehiculo:
            e_dict["ingreso_placa"] = e.ingreso.vehiculo.placa
        if e.ingreso and e.ingreso.chofer:
            e_dict["ingreso_chofer"] = e.ingreso.chofer.nombre_completo
        if e.registrado_por:
            e_dict["registrado_por_nombre"] = e.registrado_por.nombre_completo
        enriched.append(EstadoPatioVehiculoRead(**e_dict))
    
    return enriched


@router.get(
    "/vehiculos/{id_estado}",
    response_model=EstadoPatioVehiculoRead,
    summary="Obtener estado patio vehículo",
    dependencies=[Depends(require_permissions("patio:read"))]
)
async def get_estado_patio_vehiculo(
    id_estado: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(EstadoPatioVehiculo).options(
        selectinload(EstadoPatioVehiculo.ingreso).selectinload(IngresoVehiculo.vehiculo),
        selectinload(EstadoPatioVehiculo.registrado_por)
    ).where(EstadoPatioVehiculo.id_estado == id_estado)
    
    result = await session.execute(stmt)
    estado = result.scalar_one_or_none()
    
    if not estado:
        raise NotFoundException("Estado patio vehículo", id_estado)
    
    e_dict = EstadoPatioVehiculoRead.model_validate(estado).model_dump()
    if estado.ingreso and estado.ingreso.vehiculo:
        e_dict["ingreso_placa"] = estado.ingreso.vehiculo.placa
    if estado.ingreso and estado.ingreso.chofer:
        e_dict["ingreso_chofer"] = estado.ingreso.chofer.nombre_completo
    if estado.registrado_por:
        e_dict["registrado_por_nombre"] = estado.registrado_por.nombre_completo
    
    return EstadoPatioVehiculoRead(**e_dict)


@router.get(
    "/vehiculos/ingreso/{id_ingreso}",
    response_model=EstadoPatioVehiculoRead,
    summary="Obtener estado patio por ID de ingreso",
    dependencies=[Depends(require_permissions("patio:read"))]
)
async def get_estado_patio_vehiculo_by_ingreso(
    id_ingreso: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(EstadoPatioVehiculo).options(
        selectinload(EstadoPatioVehiculo.ingreso).selectinload(IngresoVehiculo.vehiculo),
        selectinload(EstadoPatioVehiculo.registrado_por)
    ).where(EstadoPatioVehiculo.id_ingreso == id_ingreso)
    
    result = await session.execute(stmt)
    estado = result.scalar_one_or_none()
    
    if not estado:
        raise NotFoundException("Estado patio para ingreso", id_ingreso)
    
    e_dict = EstadoPatioVehiculoRead.model_validate(estado).model_dump()
    if estado.ingreso and estado.ingreso.vehiculo:
        e_dict["ingreso_placa"] = estado.ingreso.vehiculo.placa
    if estado.ingreso and estado.ingreso.chofer:
        e_dict["ingreso_chofer"] = estado.ingreso.chofer.nombre_completo
    if estado.registrado_por:
        e_dict["registrado_por_nombre"] = estado.registrado_por.nombre_completo
    
    return EstadoPatioVehiculoRead(**e_dict)


@router.put(
    "/vehiculos/{id_estado}",
    response_model=EstadoPatioVehiculoRead,
    summary="Actualizar estado patio vehículo (manual)",
    dependencies=[Depends(require_permissions("patio:update"))]
)
async def update_estado_patio_vehiculo(
    id_estado: int,
    data: EstadoPatioVehiculoUpdate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(EstadoPatioVehiculo).where(EstadoPatioVehiculo.id_estado == id_estado)
    result = await session.execute(stmt)
    estado = result.scalar_one_or_none()
    
    if not estado:
        raise NotFoundException("Estado patio vehículo", id_estado)
    
    # Si cambia estado, validar y registrar en historial
    if data.estado and data.estado != estado.estado:
        if not _transicion_valida_vehiculo(estado.estado, data.estado):
            raise BusinessRuleException(
                f"Transición no permitida: {estado.estado.value} → {data.estado.value}"
            )
        
        tipo_mov = _tipo_movimiento_por_estado(data.estado)
        await registrar_cambio_estado_vehiculo(
            session, estado, data.estado, current_user,
            tipo_mov, data.motivo, data.zona, data.posicion
        )
    else:
        # Actualización simple de campos
        if data.zona:
            estado.zona = data.zona
        if data.posicion:
            estado.posicion = data.posicion
        if data.motivo_retencion:
            estado.motivo_retencion = data.motivo_retencion
        if data.detalle_retencion:
            estado.detalle_retencion = data.detalle_retencion
        if data.observaciones:
            estado.observaciones = data.observaciones
        if data.registrado_por_id:
            estado.registrado_por_id = data.registrado_por_id
    
    await session.commit()
    await session.refresh(estado, ["ingreso", "registrado_por"])
    
    e_dict = EstadoPatioVehiculoRead.model_validate(estado).model_dump()
    if estado.ingreso and estado.ingreso.vehiculo:
        e_dict["ingreso_placa"] = estado.ingreso.vehiculo.placa
    if estado.registrado_por:
        e_dict["registrado_por_nombre"] = estado.registrado_por.nombre_completo
    
    return EstadoPatioVehiculoRead(**e_dict)


@router.get(
    "/vehiculos/{id_estado}/historial",
    response_model=List[HistorialPatioVehiculoRead],
    summary="Historial de cambios de estado",
    dependencies=[Depends(require_permissions("patio:read"))]
)
async def get_historial_patio_vehiculo(
    id_estado: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(HistorialPatioVehiculo).options(
        selectinload(HistorialPatioVehiculo.realizado_por)
    ).where(HistorialPatioVehiculo.id_estado_patio == id_estado).order_by(desc(HistorialPatioVehiculo.realizado_en))
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    historial = result.scalars().all()
    
    enriched = []
    for h in historial:
        h_dict = HistorialPatioVehiculoRead.model_validate(h).model_dump()
        if h.realizado_por:
            h_dict["realizado_por_nombre"] = h.realizado_por.nombre_completo
        enriched.append(HistorialPatioVehiculoRead(**h_dict))
    
    return enriched


# ============================================================
# CONTENEDORES - CRUD ESTADO PATIO
# ============================================================

@router.get(
    "/contenedores",
    response_model=List[EstadoPatioContenedorRead],
    summary="Listar estados de patio de contenedores",
    dependencies=[Depends(require_permissions("patio:read"))]
)
async def list_estados_patio_contenedores(
    estado: Optional[EstadoPatio] = Query(None),
    zona: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(EstadoPatioContenedor).options(
        selectinload(EstadoPatioContenedor.ingreso).selectinload(IngresoContenedor.contenedor),
        selectinload(EstadoPatioContenedor.registrado_por)
    ).order_by(desc(EstadoPatioContenedor.fecha_estado_actual))
    
    if estado:
        stmt = stmt.where(EstadoPatioContenedor.estado == estado)
    if zona:
        stmt = stmt.where(EstadoPatioContenedor.zona == zona)
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    estados = result.scalars().all()
    
    enriched = []
    for e in estados:
        e_dict = EstadoPatioContenedorRead.model_validate(e).model_dump()
        if e.ingreso and e.ingreso.contenedor:
            e_dict["ingreso_tracto"] = e.ingreso.contenedor.placa_tracto
            e_dict["ingreso_carreta"] = e.ingreso.contenedor.placa_carreta
        if e.registrado_por:
            e_dict["registrado_por_nombre"] = e.registrado_por.nombre_completo
        enriched.append(EstadoPatioContenedorRead(**e_dict))
    
    return enriched


@router.get(
    "/contenedores/{id_estado}",
    response_model=EstadoPatioContenedorRead,
    summary="Obtener estado patio contenedor",
    dependencies=[Depends(require_permissions("patio:read"))]
)
async def get_estado_patio_contenedor(
    id_estado: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(EstadoPatioContenedor).options(
        selectinload(EstadoPatioContenedor.ingreso).selectinload(IngresoContenedor.contenedor),
        selectinload(EstadoPatioContenedor.registrado_por)
    ).where(EstadoPatioContenedor.id_estado == id_estado)
    
    result = await session.execute(stmt)
    estado = result.scalar_one_or_none()
    
    if not estado:
        raise NotFoundException("Estado patio contenedor", id_estado)
    
    e_dict = EstadoPatioContenedorRead.model_validate(estado).model_dump()
    if estado.ingreso and estado.ingreso.contenedor:
        e_dict["ingreso_tracto"] = estado.ingreso.contenedor.placa_tracto
        e_dict["ingreso_carreta"] = estado.ingreso.contenedor.placa_carreta
    if estado.registrado_por:
        e_dict["registrado_por_nombre"] = estado.registrado_por.nombre_completo
    
    return EstadoPatioContenedorRead(**e_dict)


@router.get(
    "/contenedores/ingreso/{id_ingreso}",
    response_model=EstadoPatioContenedorRead,
    summary="Obtener estado patio contenedor por ID de ingreso",
    dependencies=[Depends(require_permissions("patio:read"))]
)
async def get_estado_patio_contenedor_by_ingreso(
    id_ingreso: int,
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(EstadoPatioContenedor).options(
        selectinload(EstadoPatioContenedor.ingreso).selectinload(IngresoContenedor.contenedor),
        selectinload(EstadoPatioContenedor.registrado_por)
    ).where(EstadoPatioContenedor.id_ingreso == id_ingreso)
    
    result = await session.execute(stmt)
    estado = result.scalar_one_or_none()
    
    if not estado:
        raise NotFoundException("Estado patio para ingreso contenedor", id_ingreso)
    
    e_dict = EstadoPatioContenedorRead.model_validate(estado).model_dump()
    if estado.ingreso and estado.ingreso.contenedor:
        e_dict["ingreso_tracto"] = estado.ingreso.contenedor.placa_tracto
        e_dict["ingreso_carreta"] = estado.ingreso.contenedor.placa_carreta
    if estado.registrado_por:
        e_dict["registrado_por_nombre"] = estado.registrado_por.nombre_completo
    
    return EstadoPatioContenedorRead(**e_dict)


@router.put(
    "/contenedores/{id_estado}",
    response_model=EstadoPatioContenedorRead,
    summary="Actualizar estado patio contenedor (manual)",
    dependencies=[Depends(require_permissions("patio:update"))]
)
async def update_estado_patio_contenedor(
    id_estado: int,
    data: EstadoPatioContenedorUpdate,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(EstadoPatioContenedor).where(EstadoPatioContenedor.id_estado == id_estado)
    result = await session.execute(stmt)
    estado = result.scalar_one_or_none()
    
    if not estado:
        raise NotFoundException("Estado patio contenedor", id_estado)
    
    if data.estado and data.estado != estado.estado:
        if not _transicion_valida_contenedor(estado.estado, data.estado):
            raise BusinessRuleException(
                f"Transición no permitida: {estado.estado.value} → {data.estado.value}"
            )
        
        tipo_mov = _tipo_movimiento_por_estado(data.estado)
        await registrar_cambio_estado_contenedor(
            session, estado, data.estado, current_user,
            tipo_mov, data.motivo, data.zona, data.posicion,
            data.temperatura_actual, data.precintos_verificados, data.precintos_intactos
        )
    else:
        if data.zona:
            estado.zona = data.zona
        if data.posicion:
            estado.posicion = data.posicion
        if data.motivo_retencion:
            estado.motivo_retencion = data.motivo_retencion
        if data.detalle_retencion:
            estado.detalle_retencion = data.detalle_retencion
        if data.observaciones:
            estado.observaciones = data.observaciones
        if data.precintos_verificados is not None:
            estado.precintos_verificados = data.precintos_verificados
        if data.precintos_intactos is not None:
            estado.precintos_intactos = data.precintos_intactos
        if data.temperatura_actual is not None:
            estado.temperatura_actual = data.temperatura_actual
        if data.registrado_por_id:
            estado.registrado_por_id = data.registrado_por_id
    
    await session.commit()
    await session.refresh(estado, ["ingreso", "registrado_por"])
    
    e_dict = EstadoPatioContenedorRead.model_validate(estado).model_dump()
    if estado.ingreso and estado.ingreso.contenedor:
        e_dict["ingreso_tracto"] = estado.ingreso.contenedor.placa_tracto
        e_dict["ingreso_carreta"] = estado.ingreso.contenedor.placa_carreta
    if estado.registrado_por:
        e_dict["registrado_por_nombre"] = estado.registrado_por.nombre_completo
    
    return EstadoPatioContenedorRead(**e_dict)


@router.get(
    "/contenedores/{id_estado}/historial",
    response_model=List[HistorialPatioContenedorRead],
    summary="Historial de cambios de estado contenedor",
    dependencies=[Depends(require_permissions("patio:read"))]
)
async def get_historial_patio_contenedor(
    id_estado: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(HistorialPatioContenedor).options(
        selectinload(HistorialPatioContenedor.realizado_por)
    ).where(HistorialPatioContenedor.id_estado_patio == id_estado).order_by(desc(HistorialPatioContenedor.realizado_en))
    
    offset = (page - 1) * page_size
    stmt = stmt.offset(offset).limit(page_size)
    
    result = await session.execute(stmt)
    historial = result.scalars().all()
    
    enriched = []
    for h in historial:
        h_dict = HistorialPatioContenedorRead.model_validate(h).model_dump()
        if h.realizado_por:
            h_dict["realizado_por_nombre"] = h.realizado_por.nombre_completo
        enriched.append(HistorialPatioContenedorRead(**h_dict))
    
    return enriched


# ============================================================
# CONTENEDORES - VISTA DESDE MOVIMIENTOS OPERATIVOS
# ============================================================

_MOV_ESTADO_A_PATIO = {
    "PATIO": EstadoPatio.EN_PATIO,
    "RETENIDO": EstadoPatio.RETENIDO,
    "DESPACHADO": EstadoPatio.DESPACHADO,
}


def _movimiento_a_patio(r: RegistroContenedor) -> ContenedorPatioMovimiento:
    hora = r.hora_ingreso or datetime.min.time()
    fecha_ingreso = datetime.combine(r.fecha, hora)
    fecha_salida = datetime.combine(r.fecha, r.hora_salida) if r.hora_salida else None
    return ContenedorPatioMovimiento(
        id_registro=r.id_registro,
        codigo_contenedor=r.codigo_contenedor,
        estado=_MOV_ESTADO_A_PATIO.get(r.estado, EstadoPatio.EN_PATIO),
        estado_registro=r.estado,
        fecha_estado_actual=fecha_salida or fecha_ingreso,
        ingreso_tracto=r.placa_tracto,
        ingreso_carreta=r.placa_carreta,
        ingreso_chofer=r.conductor,
        zona=None,
        posicion=None,
        observacion=r.nota_estado or r.observacion,
    )


@router.get(
    "/contenedores-movimientos",
    response_model=List[ContenedorPatioMovimiento],
    summary="Listar patio de contenedores desde los movimientos operativos",
    dependencies=[Depends(require_permissions("patio:read"))]
)
async def list_contenedores_movimientos(
    estado: Optional[str] = Query(None, pattern="^(PATIO|DESPACHADO|RETENIDO)$"),
    q: Optional[str] = Query(None, max_length=80),
    page: int = Query(1, ge=1),
    page_size: int = Query(200, ge=1, le=500),
    session: AsyncSession = Depends(get_async_session)
):
    stmt = select(RegistroContenedor).order_by(
        desc(RegistroContenedor.fecha), desc(RegistroContenedor.id_registro)
    )
    if estado:
        stmt = stmt.where(RegistroContenedor.estado == estado)
    if q:
        needle = f"%{q.strip()}%"
        stmt = stmt.where(or_(
            RegistroContenedor.codigo_contenedor.ilike(needle),
            RegistroContenedor.placa_tracto.ilike(needle),
            RegistroContenedor.placa_carreta.ilike(needle),
            RegistroContenedor.conductor.ilike(needle),
        ))
    stmt = stmt.offset((page - 1) * page_size).limit(page_size)
    result = await session.execute(stmt)
    return [_movimiento_a_patio(r) for r in result.scalars().all()]


@router.post(
    "/contenedores-movimientos/cambio-estado",
    response_model=ContenedorPatioMovimiento,
    summary="Cambiar estado de un movimiento de contenedor desde patio",
    dependencies=[Depends(require_permissions("patio:update"))]
)
async def cambio_estado_movimiento(
    data: CambioEstadoMovimiento,
    current_user: Chofer = Depends(get_current_active_user),
    session: AsyncSession = Depends(get_async_session)
):
    registro = await session.get(RegistroContenedor, data.id_registro)
    if not registro:
        raise NotFoundException("Movimiento de contenedor", data.id_registro)

    if data.nuevo_estado == "DESPACHADO":
        registro.estado = "DESPACHADO"
        if not registro.hora_salida:
            registro.hora_salida = datetime.now(ZoneInfo("America/Lima")).time().replace(microsecond=0)
    elif data.nuevo_estado == "RETENIDO":
        registro.estado = "RETENIDO"
        registro.hora_salida = None
        if data.motivo:
            registro.nota_estado = data.motivo
    else:
        registro.estado = "PATIO"
        registro.hora_salida = None

    await session.commit()
    await session.refresh(registro)

    log_audit(
        logger, "UPDATE", "registro_contenedor", registro.id_registro,
        getattr(current_user, "username", getattr(current_user, "brevete", "sistema")),
        {"estado": registro.estado, "origen": "patio"},
    )
    return _movimiento_a_patio(registro)


# ============================================================
# ENUMS Y UTILIDADES PARA FRONTEND
# ============================================================

@router.get(
    "/estados-disponibles",
    summary="Estados de patio disponibles con metadata para UI",
    dependencies=[Depends(require_permissions("patio:read"))]
)
async def get_estados_disponibles():
    return {
        "estados": [
            {
                "value": e.value,
                "label": e.value.replace("_", " ").title(),
                "color": _color_estado(e),
                "icon": _icon_estado(e),
                "descripcion": _desc_estado(e),
            }
            for e in EstadoPatio
        ],
        "motivos_retencion": [
            {"value": m.value, "label": m.value.replace("_", " ").title()}
            for m in MotivoRetencion
        ],
        "tipos_movimiento": [
            {"value": t.value, "label": t.value.replace("_", " ").title()}
            for t in TipoMovimientoPatio
        ],
    }


def _color_estado(estado: EstadoPatio) -> str:
    colores = {
        EstadoPatio.EN_PATIO: "#3B82F6",
        EstadoPatio.EN_OBSERVACION: "#F59E0B",
        EstadoPatio.RETENIDO: "#EF4444",
        EstadoPatio.EN_CARGA: "#8B5CF6",
        EstadoPatio.DESPACHADO: "#10B981",
        EstadoPatio.EN_TRANSITO: "#06B6D4",
    }
    return colores.get(estado, "#6B7280")


def _icon_estado(estado: EstadoPatio) -> str:
    iconos = {
        EstadoPatio.EN_PATIO: "parking-circle",
        EstadoPatio.EN_OBSERVACION: "search",
        EstadoPatio.RETENIDO: "lock",
        EstadoPatio.EN_CARGA: "package",
        EstadoPatio.DESPACHADO: "check-circle",
        EstadoPatio.EN_TRANSITO: "truck",
    }
    return iconos.get(estado, "help-circle")


def _desc_estado(estado: EstadoPatio) -> str:
    descs = {
        EstadoPatio.EN_PATIO: "En zona de espera",
        EstadoPatio.EN_OBSERVACION: "Inspección calidad/SENASA/aduana",
        EstadoPatio.RETENIDO: "Bloqueado por docs/peso/sanción",
        EstadoPatio.EN_CARGA: "Cargando/descargando",
        EstadoPatio.DESPACHADO: "Autorizado para salida",
        EstadoPatio.EN_TRANSITO: "Movimiento interno",
    }
    return descs.get(estado, "")