"""
Endpoint de Unidades de Transporte (Tracto + Carreta)
Basado en el modelo Contenedor que ya existe
"""
from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, or_
from sqlalchemy.ext.asyncio import AsyncSession

from database import get_async_session
from models.contenedores import Contenedor
from core.dependencies import require_permissions

router = APIRouter(prefix="/unidades-transporte", tags=["🚛 Unidades de Transporte"])


class UnidadTransporteRead:
    """Esquema de respuesta para unidad de transporte"""
    def __init__(self, contenedor: Contenedor):
        self.id_unidad = contenedor.id_contenedor
        self.placa_tracto = contenedor.placa_tracto
        self.placa_carreta = contenedor.placa_carreta
        self.marca = contenedor.marca_contenedor
        self.empresa_transportista = "TRANSPORTES SAKURA EIRL"  # Valor por defecto, se puede expandir
        self.estado = "DISPONIBLE"  # Se puede calcular basado en ingresos activos
        self.ultimo_ingreso = None
        self.configuracion = f"{contenedor.placa_tracto} / {contenedor.placa_carreta}"


@router.get(
    "",
    response_model=List[dict],
    summary="Listar unidades de transporte",
    dependencies=[Depends(require_permissions("contenedor:read"))]
)
async def list_unidades_transporte(
    q: Optional[str] = Query(None, max_length=80, description="Buscar por placa tracto, placa carreta, marca"),
    page_size: int = Query(100, ge=1, le=500),
    session: AsyncSession = Depends(get_async_session),
):
    stmt = select(Contenedor).order_by(Contenedor.placa_tracto).limit(page_size)
    
    if q:
        search = f"%{q.strip().upper()}%"
        stmt = stmt.where(
            or_(
                Contenedor.placa_tracto.ilike(search),
                Contenedor.placa_carreta.ilike(search),
                Contenedor.marca_contenedor.ilike(search),
            )
        )
    
    result = await session.execute(stmt)
    contenedores = result.scalars().all()
    
    # Formatear respuesta para el frontend
    return [
        {
            "id_unidad": c.id_contenedor,
            "placa_tracto": c.placa_tracto,
            "placa_carreta": c.placa_carreta,
            "marca": c.marca_contenedor,
            "empresa_transportista": "TRANSPORTES SAKURA EIRL",
            "estado": "DISPONIBLE",
            "ultimo_ingreso": None,
            "configuracion": f"{c.placa_tracto} / {c.placa_carreta}"
        }
        for c in contenedores
    ]


@router.get(
    "/{unidad_id}",
    response_model=dict,
    summary="Obtener unidad de transporte por ID",
    dependencies=[Depends(require_permissions("contenedor:read"))]
)
async def get_unidad_transporte(
    unidad_id: int,
    session: AsyncSession = Depends(get_async_session),
):
    result = await session.execute(select(Contenedor).where(Contenedor.id_contenedor == unidad_id))
    contenedor = result.scalar_one_or_none()
    
    if not contenedor:
        from core.exceptions import NotFoundException
        raise NotFoundException("Unidad de transporte", unidad_id)
    
    return {
        "id_unidad": contenedor.id_contenedor,
        "placa_tracto": contenedor.placa_tracto,
        "placa_carreta": contenedor.placa_carreta,
        "marca": contenedor.marca_contenedor,
        "empresa_transportista": "TRANSPORTES SAKURA EIRL",
        "estado": "DISPONIBLE",
        "ultimo_ingreso": None,
        "configuracion": f"{contenedor.placa_tracto} / {contenedor.placa_carreta}"
    }
