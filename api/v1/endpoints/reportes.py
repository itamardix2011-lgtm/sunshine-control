"""
Endpoints de Reportes y Consultas Operativas
"""
from typing import Optional
from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import String, select, func, and_, or_, case, literal, union_all
from sqlalchemy.orm import selectinload

from database import get_async_session
from models.movimientos_vehiculo import IngresoVehiculo, SalidaVehiculo
from models.contenedores import IngresoContenedor, SalidaContenedor, Contenedor
from models.personas_vehiculos import Vehiculo, Chofer
from models.catalogos import TipoVehiculo, CategoriaVehiculo
from models.registro_contenedor import RegistroContenedor
from core.dependencies import get_current_active_user, require_permissions
from core.logging_config import get_logger

router = APIRouter()
logger = get_logger(__name__)
LIMA = ZoneInfo("America/Lima")


@router.get(
    "/dashboard",
    summary="Dashboard operativo - Resumen general",
    dependencies=[Depends(require_permissions("reporte:read"))]
)
async def get_dashboard(
    session: AsyncSession = Depends(get_async_session)
):
    """Resumen ejecutivo para dashboard principal"""
    from models.enums import EstadoVisita

    # Lima is the operational timezone; keeping the date window consistent also
    # avoids counting events against the database server's local timezone.
    ahora = datetime.now(LIMA)
    hoy_inicio = ahora.replace(hour=0, minute=0, second=0, microsecond=0)
    hoy_fin = hoy_inicio + timedelta(days=1)

    # Return every dashboard KPI in one database round trip instead of nine
    # sequential requests to the hosted database.
    stmt = select(
        select(func.count(IngresoVehiculo.id_ingreso))
        .where(IngresoVehiculo.estado == EstadoVisita.DENTRO)
        .scalar_subquery().label("vehiculos_dentro"),
        select(func.count(IngresoContenedor.id_ingreso))
        .where(IngresoContenedor.estado == EstadoVisita.DENTRO)
        .scalar_subquery().label("contenedores_dentro"),
        select(func.count(IngresoVehiculo.id_ingreso))
        .where(IngresoVehiculo.ingresado_en >= hoy_inicio, IngresoVehiculo.ingresado_en < hoy_fin)
        .scalar_subquery().label("ingresos_vehiculo_hoy"),
        select(func.count(IngresoContenedor.id_ingreso))
        .where(IngresoContenedor.ingresado_en >= hoy_inicio, IngresoContenedor.ingresado_en < hoy_fin)
        .scalar_subquery().label("ingresos_contenedor_hoy"),
        select(func.count(SalidaVehiculo.id_salida))
        .where(SalidaVehiculo.salido_en >= hoy_inicio, SalidaVehiculo.salido_en < hoy_fin)
        .scalar_subquery().label("salidas_vehiculo_hoy"),
        select(func.count(SalidaContenedor.id_salida))
        .where(SalidaContenedor.salido_en >= hoy_inicio, SalidaContenedor.salido_en < hoy_fin)
        .scalar_subquery().label("salidas_contenedor_hoy"),
        select(func.count(Vehiculo.id_vehiculo)).scalar_subquery().label("total_vehiculos"),
        select(func.count(Contenedor.id_contenedor)).scalar_subquery().label("total_contenedores"),
        select(func.count(Chofer.id_chofer)).scalar_subquery().label("total_choferes"),
    )
    result = (await session.execute(stmt)).mappings().one()
    vehiculos_dentro = result["vehiculos_dentro"] or 0
    contenedores_dentro = result["contenedores_dentro"] or 0
    ingresos_vehiculo_hoy = result["ingresos_vehiculo_hoy"] or 0
    ingresos_contenedor_hoy = result["ingresos_contenedor_hoy"] or 0
    salidas_vehiculo_hoy = result["salidas_vehiculo_hoy"] or 0
    salidas_contenedor_hoy = result["salidas_contenedor_hoy"] or 0
    total_vehiculos = result["total_vehiculos"] or 0
    total_contenedores = result["total_contenedores"] or 0
    total_choferes = result["total_choferes"] or 0
    
    # Estructura plana compatible con frontend DashboardStats
    return {
        "total_vehiculos": total_vehiculos,
        "total_contenedores": total_contenedores,
        "total_choferes": total_choferes,
        "vehiculos_dentro": vehiculos_dentro,
        "contenedores_dentro": contenedores_dentro,
        "contenedores_fuera": max(total_contenedores - contenedores_dentro, 0),
        "ingresos_hoy": ingresos_vehiculo_hoy + ingresos_contenedor_hoy,
        "salidas_hoy": salidas_vehiculo_hoy + salidas_contenedor_hoy,
        "ingresos_contenedor_hoy": ingresos_contenedor_hoy,
        "salidas_contenedor_hoy": salidas_contenedor_hoy,
    }


@router.get(
    "/dashboard/contenedores",
    summary="Dashboard analítico de movimientos de contenedores",
    dependencies=[Depends(require_permissions("reporte:read"))],
)
async def get_dashboard_contenedores(session: AsyncSession = Depends(get_async_session)):
    """KPIs y series agregadas para el dashboard inspirado en LogiContainer."""
    today = datetime.now(LIMA).date()
    summary_stmt = select(
        func.count(RegistroContenedor.id_registro).label("total"),
        func.count(func.distinct(RegistroContenedor.codigo_contenedor)).label("unique"),
        func.count(case((RegistroContenedor.estado == "DESPACHADO", 1))).label("despachados"),
        func.count(case((RegistroContenedor.estado == "PATIO", 1))).label("en_patio"),
        func.count(case((RegistroContenedor.estado == "RETENIDO", 1))).label("retenidos"),
        func.count(case((RegistroContenedor.contenido.ilike("%congel%"), 1))).label("frozen"),
        func.count(case((RegistroContenedor.contenido.ilike("%fresc%"), 1))).label("fresh"),
    )
    summary = (await session.execute(summary_stmt)).mappings().one()
    total = int(summary["total"] or 0)
    unique = int(summary["unique"] or 0)
    despachados = int(summary["despachados"] or 0)
    en_patio = int(summary["en_patio"] or 0)
    retenidos = int(summary["retenidos"] or 0)
    frozen = int(summary["frozen"] or 0)
    fresh = int(summary["fresh"] or 0)

    def month_start(year: int, month: int) -> date:
        return date(year, month, 1)

    start_month_index = today.year * 12 + today.month - 12
    start_year, zero_month = divmod(start_month_index, 12)
    start_month = zero_month + 1
    range_start = month_start(start_year, start_month)
    monthly_rows = (await session.execute(
        select(
            func.extract("year", RegistroContenedor.fecha),
            func.extract("month", RegistroContenedor.fecha),
            func.count(RegistroContenedor.id_registro),
        )
        .where(RegistroContenedor.fecha >= range_start, RegistroContenedor.fecha <= today)
        .group_by(func.extract("year", RegistroContenedor.fecha), func.extract("month", RegistroContenedor.fecha))
    )).all()
    monthly_counts = {(int(year), int(month)): int(count) for year, month, count in monthly_rows}
    month_names = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")
    monthly = []
    for offset in range(12):
        month_index = start_year * 12 + start_month - 1 + offset
        year, zero_based = divmod(month_index, 12)
        month = zero_based + 1
        monthly.append({"label": f"{month_names[zero_based]} {str(year)[-2:]}", "count": monthly_counts.get((year, month), 0)})

    top_columns = (
        ("clientes", RegistroContenedor.empresa_transportista, 10),
        ("productos", RegistroContenedor.contenido, 10),
        ("navieras", RegistroContenedor.nave, 8),
        ("destinos", RegistroContenedor.destino, 8),
    )
    top_subqueries = []
    for group, column, limit in top_columns:
        value = column.cast(String)
        top_subqueries.append(
            select(
                literal(group).label("grupo"),
                value.label("valor"),
                func.count(RegistroContenedor.id_registro).label("cantidad"),
            )
            .where(column.is_not(None), func.trim(value) != "")
            .group_by(column)
            .order_by(func.count(RegistroContenedor.id_registro).desc(), column.asc())
            .limit(limit)
            .subquery()
        )
    top_stmt = union_all(*(select(query) for query in top_subqueries))
    top_rows = (await session.execute(top_stmt)).all()
    tops = {group: [] for group, _, _ in top_columns}
    for group, label, count in top_rows:
        count = int(count)
        tops[group].append({
            "label": str(label),
            "count": count,
            "share": round((count / total * 100), 1) if total else 0,
        })

    recent_rows = (await session.execute(
        select(RegistroContenedor)
        .order_by(RegistroContenedor.fecha.desc(), RegistroContenedor.id_registro.desc())
        .limit(8)
    )).scalars().all()
    recent = [{
        "id": row.id_registro,
        "fecha": row.fecha.isoformat(),
        "placa": row.placa_tracto,
        "contenedor": row.codigo_contenedor,
        "cliente": row.empresa_transportista,
        "producto": row.contenido,
        "destino": row.destino,
        "estado": row.estado,
    } for row in recent_rows]

    return {
        "total": total,
        "contenedores_unicos": unique,
        "tasa_despacho": round((despachados / total * 100), 1) if total else 0,
        "en_patio": en_patio,
        "despachados": despachados,
        "retenidos": retenidos,
        "congelados": frozen,
        "frescos": fresh,
        "mensual": monthly,
        "clientes": tops["clientes"],
        "productos": tops["productos"],
        "navieras": tops["navieras"],
        "destinos": tops["destinos"],
        "recientes": recent,
        "actualizado_en": datetime.now(LIMA).isoformat(),
    }


@router.get(
    "/vehiculos/estado",
    summary="Estado actual de todos los vehículos",
    dependencies=[Depends(require_permissions("reporte:read"))]
)
async def get_estado_vehiculos(
    categoria: Optional[str] = Query(None, description="PLANTA, INTERNO, EXTERNO"),
    tipo: Optional[str] = Query(None, description="CAMIONETA, CAMION"),
    session: AsyncSession = Depends(get_async_session)
):
    """Vista derivada: estado actual (DENTRO/FUERA) de cada vehículo"""
    from models.enums import EstadoVisita
    
    # Subquery último ingreso por vehículo
    subq = select(
        IngresoVehiculo.id_vehiculo,
        IngresoVehiculo.estado,
        IngresoVehiculo.ingresado_en,
        IngresoVehiculo.id_chofer,
        func.row_number().over(
            partition_by=IngresoVehiculo.id_vehiculo,
            order_by=IngresoVehiculo.ingresado_en.desc()
        ).label("rn")
    ).subquery()
    
    stmt = select(
        Vehiculo,
        TipoVehiculo.nombre.label("tipo_nombre"),
        CategoriaVehiculo.nombre.label("categoria_nombre"),
        subq.c.estado,
        subq.c.ingresado_en,
        subq.c.id_chofer,
    ).join(
        TipoVehiculo, Vehiculo.id_tipo_vehiculo == TipoVehiculo.id_tipo_vehiculo
    ).join(
        CategoriaVehiculo, Vehiculo.id_categoria == CategoriaVehiculo.id_categoria
    ).outerjoin(
        subq, (Vehiculo.id_vehiculo == subq.c.id_vehiculo) & (subq.c.rn == 1)
    )
    
    if categoria:
        stmt = stmt.where(CategoriaVehiculo.nombre == categoria)
    if tipo:
        stmt = stmt.where(TipoVehiculo.nombre == tipo)
    
    stmt = stmt.order_by(Vehiculo.placa)
    
    result = await session.execute(stmt)
    rows = result.all()
    
    data = []
    for row in rows:
        vehiculo, tipo_nombre, categoria_nombre, estado, ingresado_en, chofer_id = row
        data.append({
            "id_vehiculo": vehiculo.id_vehiculo,
            "placa": vehiculo.placa,
            "marca": vehiculo.marca,
            "modelo": vehiculo.modelo,
            "tipo": tipo_nombre,
            "categoria": categoria_nombre,
            "estado": estado or "FUERA",
            "ultimo_ingreso": ingresado_en,
            "chofer_id": chofer_id,
        })
    
    return {"total": len(data), "vehiculos": data}


@router.get(
    "/contenedores/estado",
    summary="Estado actual de todos los contenedores",
    dependencies=[Depends(require_permissions("reporte:read"))]
)
async def get_estado_contenedores(
    session: AsyncSession = Depends(get_async_session)
):
    """Vista derivada: estado actual (DENTRO/FUERA) de cada contenedor"""
    from models.enums import EstadoVisita
    
    subq = select(
        IngresoContenedor.id_contenedor,
        IngresoContenedor.estado,
        IngresoContenedor.ingresado_en,
        IngresoContenedor.id_chofer,
        func.row_number().over(
            partition_by=IngresoContenedor.id_contenedor,
            order_by=IngresoContenedor.ingresado_en.desc()
        ).label("rn")
    ).subquery()
    
    stmt = select(
        Contenedor,
        subq.c.estado,
        subq.c.ingresado_en,
        subq.c.id_chofer,
    ).outerjoin(
        subq, (Contenedor.id_contenedor == subq.c.id_contenedor) & (subq.c.rn == 1)
    ).order_by(Contenedor.placa_tracto)
    
    result = await session.execute(stmt)
    rows = result.all()
    
    data = []
    for row in rows:
        contenedor, estado, ingresado_en, chofer_id = row
        data.append({
            "id_contenedor": contenedor.id_contenedor,
            "placa_tracto": contenedor.placa_tracto,
            "placa_carreta": contenedor.placa_carreta,
            "marca": contenedor.marca_contenedor,
            "estado": estado or "FUERA",
            "ultimo_ingreso": ingresado_en,
            "chofer_id": chofer_id,
        })
    
    return {"total": len(data), "contenedores": data}


@router.get(
    "/movimientos/vehiculos",
    summary="Historial de movimientos de vehículos",
    dependencies=[Depends(require_permissions("reporte:read"))]
)
async def get_movimientos_vehiculos(
    fecha_desde: Optional[datetime] = Query(None),
    fecha_hasta: Optional[datetime] = Query(None),
    vehiculo_id: Optional[int] = Query(None),
    chofer_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_async_session)
):
    """Historial completo ingresos/salidas de vehículos"""
    # Ingresos
    stmt_ing = select(IngresoVehiculo).options(
        selectinload(IngresoVehiculo.vehiculo),
        selectinload(IngresoVehiculo.chofer),
        selectinload(IngresoVehiculo.salida),
    )
    
    # Salidas
    stmt_sal = select(SalidaVehiculo).options(
        selectinload(SalidaVehiculo.ingreso).selectinload(__import__("models.movimientos_vehiculo", fromlist=["IngresoVehiculo"]).IngresoVehiculo.vehiculo),
        selectinload(SalidaVehiculo.ingreso).selectinload(__import__("models.movimientos_vehiculo", fromlist=["IngresoVehiculo"]).IngresoVehiculo.chofer),
        selectinload(SalidaVehiculo.chofer),
    )
    
    for stmt, model in [(stmt_ing, IngresoVehiculo), (stmt_sal, SalidaVehiculo)]:
        if fecha_desde:
            stmt = stmt.where(model.ingresado_en >= fecha_desde if hasattr(model, 'ingresado_en') else model.salido_en >= fecha_desde)
        if fecha_hasta:
            stmt = stmt.where(model.ingresado_en <= fecha_hasta if hasattr(model, 'ingresado_en') else model.salido_en <= fecha_hasta)
        if vehiculo_id:
            if hasattr(model, 'id_vehiculo'):
                stmt = stmt.where(model.id_vehiculo == vehiculo_id)
            else:
                stmt = stmt.join(IngresoVehiculo).where(IngresoVehiculo.id_vehiculo == vehiculo_id)
        if chofer_id:
            stmt = stmt.where(model.id_chofer == chofer_id)
    
    stmt_ing = stmt_ing.order_by(IngresoVehiculo.ingresado_en.desc())
    stmt_sal = stmt_sal.order_by(SalidaVehiculo.salido_en.desc())
    
    offset = (page - 1) * page_size
    stmt_ing = stmt_ing.offset(offset).limit(page_size)
    stmt_sal = stmt_sal.offset(offset).limit(page_size)
    
    result_ing = await session.execute(stmt_ing)
    result_sal = await session.execute(stmt_sal)
    
    return {
        "ingresos": result_ing.scalars().all(),
        "salidas": result_sal.scalars().all(),
    }


@router.get(
    "/movimientos/contenedores",
    summary="Historial de movimientos de contenedores",
    dependencies=[Depends(require_permissions("reporte:read"))]
)
async def get_movimientos_contenedores(
    fecha_desde: Optional[datetime] = Query(None),
    fecha_hasta: Optional[datetime] = Query(None),
    contenedor_id: Optional[int] = Query(None),
    chofer_id: Optional[int] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    session: AsyncSession = Depends(get_async_session)
):
    from models.contenedores import IngresoContenedor, SalidaContenedor
    
    stmt_ing = select(IngresoContenedor).options(
        selectinload(IngresoContenedor.contenedor),
        selectinload(IngresoContenedor.chofer),
        selectinload(IngresoContenedor.salida),
    )
    stmt_sal = select(SalidaContenedor).options(
        selectinload(SalidaContenedor.ingreso).selectinload(__import__("models.contenedores", fromlist=["IngresoContenedor"]).IngresoContenedor.contenedor),
        selectinload(SalidaContenedor.ingreso).selectinload(__import__("models.contenedores", fromlist=["IngresoContenedor"]).IngresoContenedor.chofer),
        selectinload(SalidaContenedor.naviera),
        selectinload(SalidaContenedor.tipo_nave),
        selectinload(SalidaContenedor.precintos),
        selectinload(SalidaContenedor.guias_remision),
    )
    
    for stmt, model in [(stmt_ing, IngresoContenedor), (stmt_sal, SalidaContenedor)]:
        if fecha_desde:
            stmt = stmt.where(model.ingresado_en >= fecha_desde if hasattr(model, 'ingresado_en') else model.salido_en >= fecha_desde)
        if fecha_hasta:
            stmt = stmt.where(model.ingresado_en <= fecha_hasta if hasattr(model, 'ingresado_en') else model.salido_en <= fecha_hasta)
        if contenedor_id:
            if hasattr(model, 'id_contenedor'):
                stmt = stmt.where(model.id_contenedor == contenedor_id)
            else:
                stmt = stmt.join(IngresoContenedor).where(IngresoContenedor.id_contenedor == contenedor_id)
        if chofer_id:
            stmt = stmt.where(model.id_chofer == chofer_id)
    
    stmt_ing = stmt_ing.order_by(IngresoContenedor.ingresado_en.desc())
    stmt_sal = stmt_sal.order_by(SalidaContenedor.salido_en.desc())
    
    offset = (page - 1) * page_size
    stmt_ing = stmt_ing.offset(offset).limit(page_size)
    stmt_sal = stmt_sal.offset(offset).limit(page_size)
    
    result_ing = await session.execute(stmt_ing)
    result_sal = await session.execute(stmt_sal)
    
    return {
        "ingresos": result_ing.scalars().all(),
        "salidas": result_sal.scalars().all(),
    }


@router.get(
    "/permanencia/vehiculos",
    summary="Tiempo de permanencia de vehículos",
    dependencies=[Depends(require_permissions("reporte:read"))]
)
async def get_permanencia_vehiculos(
    fecha_desde: Optional[datetime] = Query(None, description="Fecha inicio para ingresos"),
    fecha_hasta: Optional[datetime] = Query(None, description="Fecha fin para ingresos"),
    session: AsyncSession = Depends(get_async_session)
):
    """Calcula tiempo de permanencia (salida - ingreso) para vehículos que ya salieron"""
    from sqlalchemy import text
    
    # Query con CTE para calcular permanencia
    query = """
    SELECT 
        v.placa,
        v.marca,
        v.modelo,
        tv.nombre as tipo_vehiculo,
        cv.nombre as categoria,
        i.ingresado_en,
        s.salido_en,
        EXTRACT(EPOCH FROM (s.salido_en - i.ingresado_en))/3600 as horas_permanencia,
        i.procedencia,
        s.destino,
        ch.brevete as chofer_ingreso,
        ch2.brevete as chofer_salida
    FROM ingresos_vehiculo i
    JOIN salidas_vehiculo s ON s.id_ingreso = i.id_ingreso
    JOIN vehiculos v ON v.id_vehiculo = i.id_vehiculo
    JOIN tipos_vehiculo tv ON tv.id_tipo_vehiculo = v.id_tipo_vehiculo
    JOIN categorias_vehiculo cv ON cv.id_categoria = v.id_categoria
    JOIN choferes ch ON ch.id_chofer = i.id_chofer
    JOIN choferes ch2 ON ch2.id_chofer = s.id_chofer
    WHERE i.estado = 'SALIO'
    """
    
    params = {}
    if fecha_desde:
        query += " AND i.ingresado_en >= :fecha_desde"
        params["fecha_desde"] = fecha_desde
    if fecha_hasta:
        query += " AND i.ingresado_en <= :fecha_hasta"
        params["fecha_hasta"] = fecha_hasta
    
    query += " ORDER BY i.ingresado_en DESC LIMIT 1000"
    
    result = await session.execute(text(query), params)
    rows = result.mappings().all()
    
    data = []
    for row in rows:
        data.append(dict(row))
    
    # Estadísticas
    if data:
        horas = [d["horas_permanencia"] for d in data]
        stats = {
            "promedio_horas": sum(horas) / len(horas),
            "min_horas": min(horas),
            "max_horas": max(horas),
            "total_registros": len(data),
        }
    else:
        stats = {"promedio_horas": 0, "min_horas": 0, "max_horas": 0, "total_registros": 0}
    
    return {"estadisticas": stats, "detalle": data}


@router.get(
    "/permanencia/contenedores",
    summary="Tiempo de permanencia de contenedores",
    dependencies=[Depends(require_permissions("reporte:read"))]
)
async def get_permanencia_contenedores(
    fecha_desde: Optional[datetime] = Query(None),
    fecha_hasta: Optional[datetime] = Query(None),
    session: AsyncSession = Depends(get_async_session)
):
    from sqlalchemy import text
    
    query = """
    SELECT 
        c.placa_tracto,
        c.placa_carreta,
        c.marca_contenedor,
        i.ingresado_en,
        s.salido_en,
        EXTRACT(EPOCH FROM (s.salido_en - i.ingresado_en))/3600 as horas_permanencia,
        s.tipo_producto,
        s.destino,
        n.nombre as naviera,
        tn.nombre as tipo_nave,
        ch.brevete as chofer_ingreso
    FROM ingresos_contenedor i
    JOIN salidas_contenedor s ON s.id_ingreso = i.id_ingreso
    JOIN contenedores c ON c.id_contenedor = i.id_contenedor
    LEFT JOIN navieras n ON n.id_naviera = s.id_naviera
    LEFT JOIN tipos_nave tn ON tn.id_tipo_nave = s.id_tipo_nave
    JOIN choferes ch ON ch.id_chofer = i.id_chofer
    WHERE i.estado = 'SALIO'
    """
    
    params = {}
    if fecha_desde:
        query += " AND i.ingresado_en >= :fecha_desde"
        params["fecha_desde"] = fecha_desde
    if fecha_hasta:
        query += " AND i.ingresado_en <= :fecha_hasta"
        params["fecha_hasta"] = fecha_hasta
    
    query += " ORDER BY i.ingresado_en DESC LIMIT 1000"
    
    result = await session.execute(text(query), params)
    rows = result.mappings().all()
    
    data = [dict(row) for row in rows]
    
    if data:
        horas = [d["horas_permanencia"] for d in data]
        stats = {
            "promedio_horas": sum(horas) / len(horas),
            "min_horas": min(horas),
            "max_horas": max(horas),
            "total_registros": len(data),
        }
    else:
        stats = {"promedio_horas": 0, "min_horas": 0, "max_horas": 0, "total_registros": 0}
    
    return {"estadisticas": stats, "detalle": data}
