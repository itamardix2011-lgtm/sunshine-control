"""
Endpoints de Dashboard para vistas web (SSR)
"""
from typing import Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from database import get_async_session
from models.movimientos_vehiculo import IngresoVehiculo, SalidaVehiculo
from models.contenedores import IngresoContenedor, SalidaContenedor, Contenedor
from models.personas_vehiculos import Vehiculo, Chofer
from models.usuarios import UsuarioSistema
from models.enums import EstadoVisita
from core.security import decode_token, TokenExpiredException, TokenInvalidException
from core.exceptions import AuthenticationException

router = APIRouter()


async def get_current_user_web(request: Request) -> Chofer | UsuarioSistema | None:
    """Obtiene usuario actual desde cookie/token para vistas web"""
    from database import AsyncSessionLocal

    token = request.cookies.get("access_token")
    if not token:
        authorization = request.headers.get("authorization", "")
        if authorization.lower().startswith("bearer "):
            token = authorization.split(" ", 1)[1].strip()
    if not token:
        return None
    
    try:
        token_data = decode_token(token)
        if token_data.type != "access":
            return None
        
        async with AsyncSessionLocal() as session:
            if token_data.sub.startswith("usuario:"):
                try:
                    user_id = int(token_data.sub.split(":", 1)[1])
                except ValueError:
                    return None
                result = await session.execute(
                    select(UsuarioSistema).where(
                        UsuarioSistema.id_usuario == user_id,
                        UsuarioSistema.activo.is_(True),
                    )
                )
                return result.scalar_one_or_none()
            try:
                chofer_id = int(token_data.sub)
                stmt = select(Chofer).where(
                    Chofer.id_chofer == chofer_id,
                    Chofer.activo.is_(True),
                )
            except ValueError:
                stmt = select(Chofer).where(
                    Chofer.brevete == token_data.sub,
                    Chofer.activo.is_(True),
                )
            
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
    except (TokenExpiredException, TokenInvalidException):
        return None


async def require_web_user(request: Request) -> Chofer | UsuarioSistema:
    """Exige una sesión válida para los endpoints del dashboard."""
    user = await get_current_user_web(request)
    if user is None:
        raise AuthenticationException("Sesión requerida")
    return user


@router.get("/stats", tags=["Web Dashboard"])
async def get_dashboard_stats(
    request: Request,
    user = Depends(require_web_user),
    session: AsyncSession = Depends(get_async_session)
):
    """Estadísticas para el dashboard web"""
    # Vehículos DENTRO
    stmt = select(func.count(IngresoVehiculo.id_ingreso)).where(IngresoVehiculo.estado == EstadoVisita.DENTRO)
    result = await session.execute(stmt)
    vehiculos_dentro = result.scalar() or 0
    
    # Contenedores DENTRO
    stmt = select(func.count(IngresoContenedor.id_ingreso)).where(IngresoContenedor.estado == EstadoVisita.DENTRO)
    result = await session.execute(stmt)
    contenedores_dentro = result.scalar() or 0
    
    # Ingresos hoy
    hoy_inicio = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    hoy_fin = hoy_inicio + timedelta(days=1)
    
    stmt = select(func.count(IngresoVehiculo.id_ingreso)).where(
        IngresoVehiculo.ingresado_en >= hoy_inicio,
        IngresoVehiculo.ingresado_en < hoy_fin
    )
    result = await session.execute(stmt)
    ingresos_vehiculo_hoy = result.scalar() or 0
    
    stmt = select(func.count(IngresoContenedor.id_ingreso)).where(
        IngresoContenedor.ingresado_en >= hoy_inicio,
        IngresoContenedor.ingresado_en < hoy_fin
    )
    result = await session.execute(stmt)
    ingresos_contenedor_hoy = result.scalar() or 0
    
    # Salidas hoy
    stmt = select(func.count(SalidaVehiculo.id_salida)).where(
        SalidaVehiculo.salido_en >= hoy_inicio,
        SalidaVehiculo.salido_en < hoy_fin
    )
    result = await session.execute(stmt)
    salidas_vehiculo_hoy = result.scalar() or 0
    
    stmt = select(func.count(SalidaContenedor.id_salida)).where(
        SalidaContenedor.salido_en >= hoy_inicio,
        SalidaContenedor.salido_en < hoy_fin
    )
    result = await session.execute(stmt)
    salidas_contenedor_hoy = result.scalar() or 0
    
    # Total vehículos registrados
    stmt = select(func.count(Vehiculo.id_vehiculo))
    result = await session.execute(stmt)
    total_vehiculos = result.scalar() or 0
    
    # Total contenedores registrados
    stmt = select(func.count(Contenedor.id_contenedor))
    result = await session.execute(stmt)
    total_contenedores = result.scalar() or 0
    
    # Total choferes
    stmt = select(func.count(Chofer.id_chofer))
    result = await session.execute(stmt)
    total_choferes = result.scalar() or 0
    
    return {
        "total_vehiculos": total_vehiculos,
        "total_contenedores": total_contenedores,
        "total_choferes": total_choferes,
        "vehiculos_dentro": vehiculos_dentro,
        "contenedores_dentro": contenedores_dentro,
        "ingresos_hoy": ingresos_vehiculo_hoy + ingresos_contenedor_hoy,
        "salidas_hoy": salidas_vehiculo_hoy + salidas_contenedor_hoy,
    }


@router.get("/movimientos", tags=["Web Dashboard"])
async def get_dashboard_movimientos(
    request: Request,
    user = Depends(require_web_user),
    session: AsyncSession = Depends(get_async_session),
    limit: int = 10
):
    """Movimientos recientes para el dashboard web"""
    # Obtener ingresos recientes de vehículos
    stmt_ing_v = select(IngresoVehiculo).order_by(IngresoVehiculo.ingresado_en.desc()).limit(limit)
    result_ing_v = await session.execute(stmt_ing_v)
    ingresos_vehiculos = result_ing_v.scalars().all()
    
    # Obtener ingresos recientes de contenedores
    stmt_ing_c = select(IngresoContenedor).order_by(IngresoContenedor.ingresado_en.desc()).limit(limit)
    result_ing_c = await session.execute(stmt_ing_c)
    ingresos_contenedores = result_ing_c.scalars().all()
    
    # Obtener salidas recientes de vehículos
    stmt_sal_v = select(SalidaVehiculo).order_by(SalidaVehiculo.salido_en.desc()).limit(limit)
    result_sal_v = await session.execute(stmt_sal_v)
    salidas_vehiculos = result_sal_v.scalars().all()
    
    # Obtener salidas recientes de contenedores
    stmt_sal_c = select(SalidaContenedor).order_by(SalidaContenedor.salido_en.desc()).limit(limit)
    result_sal_c = await session.execute(stmt_sal_c)
    salidas_contenedores = result_sal_c.scalars().all()
    
    # Combinar y ordenar por fecha
    movimientos = []
    
    for ing in ingresos_vehiculos:
        movimientos.append({
            "tipo": "Ingreso Vehículo",
            "detalle": f"{ing.vehiculo.placa if ing.vehiculo else 'N/A'} · {ing.vehiculo.marca if ing.vehiculo else ''} {ing.vehiculo.modelo if ing.vehiculo else ''}".strip(),
            "icon": "truck",
            "icon_bg": "bg-blue-100",
            "icon_color": "text-blue-600",
            "badge_class": "bg-green-100 text-green-800",
            "badge_icon": "check-circle",
            "estado": ing.estado,
            "fecha": ing.ingresado_en.strftime("%d/%m/%Y %H:%M") if ing.ingresado_en else "",
            "timestamp": ing.ingresado_en.timestamp() if ing.ingresado_en else 0,
        })
    
    for ing in ingresos_contenedores:
        movimientos.append({
            "tipo": "Ingreso Contenedor",
            "detalle": f"{ing.contenedor.placa_tracto if ing.contenedor else 'N/A'} / {ing.contenedor.placa_carreta if ing.contenedor else ''} · {ing.contenedor.marca_contenedor if ing.contenedor else ''}".strip(),
            "icon": "container",
            "icon_bg": "bg-green-100",
            "icon_color": "text-green-600",
            "badge_class": "bg-green-100 text-green-800",
            "badge_icon": "check-circle",
            "estado": ing.estado,
            "fecha": ing.ingresado_en.strftime("%d/%m/%Y %H:%M") if ing.ingresado_en else "",
            "timestamp": ing.ingresado_en.timestamp() if ing.ingresado_en else 0,
        })
    
    for sal in salidas_vehiculos:
        movimientos.append({
            "tipo": "Salida Vehículo",
            "detalle": f"{sal.ingreso.vehiculo.placa if sal.ingreso and sal.ingreso.vehiculo else 'N/A'} · {sal.ingreso.vehiculo.marca if sal.ingreso and sal.ingreso.vehiculo else ''} {sal.ingreso.vehiculo.modelo if sal.ingreso and sal.ingreso.vehiculo else ''}".strip(),
            "icon": "truck",
            "icon_bg": "bg-red-100",
            "icon_color": "text-red-600",
            "badge_class": "bg-blue-100 text-blue-800",
            "badge_icon": "x-circle",
            "estado": "SALIÓ",
            "fecha": sal.salido_en.strftime("%d/%m/%Y %H:%M") if sal.salido_en else "",
            "timestamp": sal.salido_en.timestamp() if sal.salido_en else 0,
        })
    
    for sal in salidas_contenedores:
        movimientos.append({
            "tipo": "Salida Contenedor",
            "detalle": f"{sal.ingreso.contenedor.placa_tracto if sal.ingreso and sal.ingreso.contenedor else 'N/A'} / {sal.ingreso.contenedor.placa_carreta if sal.ingreso and sal.ingreso.contenedor else ''} · {sal.naviera.nombre if sal.naviera else ''}".strip(),
            "icon": "container",
            "icon_bg": "bg-red-100",
            "icon_color": "text-red-600",
            "badge_class": "bg-blue-100 text-blue-800",
            "badge_icon": "x-circle",
            "estado": "SALIÓ",
            "fecha": sal.salido_en.strftime("%d/%m/%Y %H:%M") if sal.salido_en else "",
            "timestamp": sal.salido_en.timestamp() if sal.salido_en else 0,
        })
    
    # Ordenar por timestamp descendente
    movimientos.sort(key=lambda x: x["timestamp"], reverse=True)
    
    return {"movimientos": movimientos[:limit]}


@router.get("/movimientos/partial", tags=["Web Dashboard"])
async def get_dashboard_movimientos_partial(
    request: Request,
    user = Depends(require_web_user),
    session: AsyncSession = Depends(get_async_session),
    limit: int = 10
):
    """Partial HTML para movimientos recientes"""
    data = await get_dashboard_movimientos(request, user, session, limit)
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")
    return templates.TemplateResponse(
        request=request,
        name="dashboard/_movimientos.html",
        context={"movimientos": data["movimientos"]},
    )


@router.get("/stats/partial", tags=["Web Dashboard"])
async def get_dashboard_stats_partial(
    request: Request,
    user = Depends(require_web_user),
    session: AsyncSession = Depends(get_async_session)
):
    """Partial HTML para stats"""
    stats = await get_dashboard_stats(request, user, session)
    from fastapi.templating import Jinja2Templates
    templates = Jinja2Templates(directory="app/templates")
    return templates.TemplateResponse(
        request=request,
        name="dashboard/_stats.html",
        context={"stats": stats},
    )