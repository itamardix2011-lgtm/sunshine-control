"""
Endpoints de Auditoría - Log de todas las acciones del sistema
"""
from typing import Optional
from datetime import datetime
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_, or_, desc, text
from sqlalchemy.orm import selectinload

from database import get_async_session_factory
from models.auditoria import AuditoriaLog
from models.personas_vehiculos import Chofer
from schemas.auditoria import AuditoriaLogRead, AuditoriaLogFilter, AuditoriaEstadisticas
from core.dependencies import get_current_active_user, require_permissions
from core.exceptions import NotFoundException
from core.logging_config import get_logger

router = APIRouter()
logger = get_logger(__name__)


@router.get(
    "",
    response_model=list[AuditoriaLogRead],
    summary="Listar logs de auditoría con filtros",
    dependencies=[Depends(require_permissions("audit:read"))]
)
async def list_auditoria(
    id_chofer: Optional[int] = Query(None, description="Filtrar por usuario"),
    accion: Optional[str] = Query(None, description="Filtrar por acción (CREATE, UPDATE, etc.)"),
    recurso_tipo: Optional[str] = Query(None, description="Filtrar por tipo de recurso"),
    recurso_id: Optional[str] = Query(None, description="Filtrar por ID de recurso"),
    exito: Optional[bool] = Query(None, description="Filtrar por éxito/fallo"),
    fecha_desde: Optional[datetime] = Query(None, description="Fecha inicio (ISO 8601)"),
    fecha_hasta: Optional[datetime] = Query(None, description="Fecha fin (ISO 8601)"),
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        stmt = select(AuditoriaLog).options(
            selectinload(AuditoriaLog.chofer)
        ).order_by(desc(AuditoriaLog.creado_en))
        
        # Filtros
        if id_chofer:
            stmt = stmt.where(AuditoriaLog.id_chofer == id_chofer)
        if accion:
            stmt = stmt.where(AuditoriaLog.accion == accion.upper())
        if recurso_tipo:
            stmt = stmt.where(AuditoriaLog.recurso_tipo == recurso_tipo)
        if recurso_id:
            stmt = stmt.where(AuditoriaLog.recurso_id == recurso_id)
        if exito is not None:
            stmt = stmt.where(AuditoriaLog.exito == exito)
        if fecha_desde:
            stmt = stmt.where(AuditoriaLog.creado_en >= fecha_desde)
        if fecha_hasta:
            stmt = stmt.where(AuditoriaLog.creado_en <= fecha_hasta)
        
        # Paginación
        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)
        
        result = await session.execute(stmt)
        logs = result.scalars().all()
        
        # Enriquecer con datos de chofer
        enriched = []
        for log in logs:
            log_dict = AuditoriaLogRead.model_validate(log).model_dump()
            if log.chofer:
                log_dict["chofer_brevete"] = log.chofer.brevete
                log_dict["chofer_nombre"] = log.chofer.nombre_completo
            enriched.append(AuditoriaLogRead(**log_dict))
        
        return enriched


@router.get(
    "/estadisticas",
    response_model=AuditoriaEstadisticas,
    summary="Estadísticas de auditoría",
    dependencies=[Depends(require_permissions("audit:read"))]
)
async def get_auditoria_estadisticas(
    fecha_desde: Optional[datetime] = Query(None),
    fecha_hasta: Optional[datetime] = Query(None),
    session_factory = Depends(get_async_session_factory)
):
    """Estadísticas agregadas de auditoría"""
    
    async with session_factory() as session:
        base_conditions = []
        if fecha_desde:
            base_conditions.append(AuditoriaLog.creado_en >= fecha_desde)
        if fecha_hasta:
            base_conditions.append(AuditoriaLog.creado_en <= fecha_hasta)
        
        # Total
        stmt = select(func.count(AuditoriaLog.id_auditoria))
        if base_conditions:
            stmt = stmt.where(and_(*base_conditions))
        result = await session.execute(stmt)
        total = result.scalar() or 0
        
        # Por acción
        stmt = select(AuditoriaLog.accion, func.count(AuditoriaLog.id_auditoria)).group_by(AuditoriaLog.accion)
        if base_conditions:
            stmt = stmt.where(and_(*base_conditions))
        result = await session.execute(stmt)
        por_accion = {row[0]: row[1] for row in result.all()}
        
        # Por recurso
        stmt = select(AuditoriaLog.recurso_tipo, func.count(AuditoriaLog.id_auditoria)).group_by(AuditoriaLog.recurso_tipo)
        if base_conditions:
            stmt = stmt.where(and_(*base_conditions))
        result = await session.execute(stmt)
        por_recurso = {row[0]: row[1] for row in result.all()}
        
        # Por usuario (top 10)
        stmt = select(
            AuditoriaLog.id_chofer,
            Chofer.brevete,
            func.count(AuditoriaLog.id_auditoria)
        ).outerjoin(Chofer, Chofer.id_chofer == AuditoriaLog.id_chofer).group_by(
            AuditoriaLog.id_chofer, Chofer.brevete
        ).order_by(func.count(AuditoriaLog.id_auditoria).desc()).limit(10)
        if base_conditions:
            stmt = stmt.where(and_(*base_conditions))
        result = await session.execute(stmt)
        por_usuario = {row[1] or f"Sistema({row[0]})": row[2] for row in result.all()}
        
        # Exitosos vs fallidos
        stmt = select(AuditoriaLog.exito, func.count(AuditoriaLog.id_auditoria)).group_by(AuditoriaLog.exito)
        if base_conditions:
            stmt = stmt.where(and_(*base_conditions))
        result = await session.execute(stmt)
        exitos = {True: 0, False: 0}
        for row in result.all():
            exitos[row[0]] = row[1]
        
        return AuditoriaEstadisticas(
            total_registros=total,
            por_accion=por_accion,
            por_recurso=por_recurso,
            por_usuario=por_usuario,
            exitosos=exitos[True],
            fallidos=exitos[False],
            periodo={
                "desde": fecha_desde.isoformat() if fecha_desde else None,
                "hasta": fecha_hasta.isoformat() if fecha_hasta else None,
            }
        )


@router.get(
    "/recurso/{recurso_tipo}/{recurso_id}",
    response_model=list[AuditoriaLogRead],
    summary="Historial completo de un recurso",
    description="Obtiene todo el historial de auditoría para un recurso específico",
    dependencies=[Depends(require_permissions("audit:read"))]
)
async def get_historial_recurso(
    recurso_tipo: str,
    recurso_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        stmt = select(AuditoriaLog).options(
            selectinload(AuditoriaLog.chofer)
        ).where(
            AuditoriaLog.recurso_tipo == recurso_tipo,
            AuditoriaLog.recurso_id == recurso_id
        ).order_by(desc(AuditoriaLog.creado_en))
        
        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)
        
        result = await session.execute(stmt)
        logs = result.scalars().all()
        
        enriched = []
        for log in logs:
            log_dict = AuditoriaLogRead.model_validate(log).model_dump()
            if log.chofer:
                log_dict["chofer_brevete"] = log.chofer.brevete
                log_dict["chofer_nombre"] = log.chofer.nombre_completo
            enriched.append(AuditoriaLogRead(**log_dict))
        
        return enriched


@router.get(
    "/usuario/{chofer_id}",
    response_model=list[AuditoriaLogRead],
    summary="Actividad de un usuario",
    dependencies=[Depends(require_permissions("audit:read"))]
)
async def get_actividad_usuario(
    chofer_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        # Verificar que el chofer existe
        stmt = select(Chofer).where(Chofer.id_chofer == chofer_id)
        result = await session.execute(stmt)
        if not result.scalar_one_or_none():
            raise NotFoundException("Chofer", chofer_id)
        
        stmt = select(AuditoriaLog).options(
            selectinload(AuditoriaLog.chofer)
        ).where(AuditoriaLog.id_chofer == chofer_id).order_by(desc(AuditoriaLog.creado_en))
        
        offset = (page - 1) * page_size
        stmt = stmt.offset(offset).limit(page_size)
        
        result = await session.execute(stmt)
        logs = result.scalars().all()
        
        enriched = []
        for log in logs:
            log_dict = AuditoriaLogRead.model_validate(log).model_dump()
            if log.chofer:
                log_dict["chofer_brevete"] = log.chofer.brevete
                log_dict["chofer_nombre"] = log.chofer.nombre_completo
            enriched.append(AuditoriaLogRead(**log_dict))
        
        return enriched


@router.delete(
    "/limpiar",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Limpiar logs antiguos (Solo SuperAdmin)",
    description="Elimina logs de auditoría anteriores a una fecha. Requiere confirmación.",
    dependencies=[Depends(require_permissions("audit:delete"))]
)
async def limpiar_auditoria_antigua(
    confirmar: bool = Query(False, description="Confirmar eliminación"),
    dias: int = Query(365, ge=30, description="Eliminar logs más antiguos que X días"),
    current_user: Chofer = Depends(get_current_active_user),
    session_factory = Depends(get_async_session_factory)
):
    if not confirmar:
        raise NotFoundException("Operación", "Debe confirmar con ?confirmar=true")
    
    from datetime import timedelta
    fecha_limite = datetime.now() - timedelta(days=dias)
    
    async with session_factory() as session:
        # Contar cuántos se van a eliminar
        stmt = select(func.count(AuditoriaLog.id_auditoria)).where(AuditoriaLog.creado_en < fecha_limite)
        result = await session.execute(stmt)
        count = result.scalar() or 0
        
        if count == 0:
            return {"message": "No hay logs para eliminar", "eliminados": 0}
        
        # Eliminar
        stmt = select(AuditoriaLog).where(AuditoriaLog.creado_en < fecha_limite)
        result = await session.execute(stmt)
        logs = result.scalars().all()
        
        for log in logs:
            await session.delete(log)
        
        await session.commit()
        
        logger.warning(
            "Auditoría limpiada",
            extra={
                "eliminados": count,
                "fecha_limite": fecha_limite.isoformat(),
                "ejecutado_por": current_user.brevete,
            }
        )
        
        return {"message": f"Eliminados {count} logs anteriores a {fecha_limite.date()}", "eliminados": count}