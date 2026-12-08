"""
Utilidades para auditoría automática en endpoints
"""
from typing import Optional, Any
from datetime import datetime
from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import insert

from models.auditoria import AuditoriaLog
from models.personas_vehiculos import Chofer
from core.logging_config import get_logger

logger = get_logger(__name__)


class AuditLogger:
    """
    Helper para registrar auditoría de forma consistente en endpoints.
    
    Uso:
        audit = AuditLogger(session, current_user, request)
        await audit.log_create("vehiculo", vehiculo.id, {"placa": "ABC-123", ...})
        await audit.log_update("chofer", chofer_id, old_data, new_data)
        await audit.log_delete("contenedor", contenedor_id, deleted_data)
    """
    
    def __init__(
        self,
        session: AsyncSession,
        current_user: Optional[Chofer] = None,
        request: Optional[Request] = None
    ):
        self.session = session
        self.current_user = current_user
        self.request = request
    
    def _get_client_info(self) -> dict:
        """Extrae info del cliente del request"""
        if not self.request:
            return {"ip": None, "user_agent": None}
        
        # IP real considerando proxies
        forwarded = self.request.headers.get("X-Forwarded-For")
        ip = forwarded.split(",")[0].strip() if forwarded else self.request.client.host
        
        return {
            "ip": ip,
            "user_agent": self.request.headers.get("User-Agent"),
        }
    
    async def log(
        self,
        accion: str,
        recurso_tipo: str,
        recurso_id: Optional[str | int] = None,
        descripcion: Optional[str] = None,
        datos_anteriores: Optional[dict] = None,
        datos_nuevos: Optional[dict] = None,
        metadata_extra: Optional[dict] = None,
        exito: bool = True,
        codigo_error: Optional[str] = None,
        mensaje_error: Optional[str] = None
    ) -> AuditoriaLog:
        """
        Registra una entrada de auditoría.
        
        Args:
            accion: CREATE, READ, UPDATE, DELETE, LOGIN, LOGOUT, EXPORT, etc.
            recurso_tipo: Nombre del recurso (chofer, vehiculo, ingreso_vehiculo, etc.)
            recurso_id: ID del recurso afectado
            descripcion: Descripción legible
            datos_anteriores: Dict con valores antes del cambio
            datos_nuevos: Dict con valores después del cambio
            metadata_extra: Contexto adicional (endpoint, request_id, etc.)
            exito: Si la operación fue exitosa
            codigo_error: Código de error si falló
            mensaje_error: Mensaje de error detallado
        """
        import json
        
        client_info = self._get_client_info()
        
        # Serializar dicts a JSON
        datos_ant = json.dumps(datos_anteriores, ensure_ascii=False) if datos_anteriores else None
        datos_nuev = json.dumps(datos_nuevos, ensure_ascii=False) if datos_nuevos else None
        meta = json.dumps(metadata_extra, ensure_ascii=False) if metadata_extra else None
        
        audit_log = AuditoriaLog(
            id_chofer=self.current_user.id_chofer if self.current_user else None,
            usuario_ip=client_info["ip"],
            user_agent=client_info["user_agent"],
            accion=accion.upper(),
            recurso_tipo=recurso_tipo,
            recurso_id=str(recurso_id) if recurso_id is not None else None,
            descripcion=descripcion,
            datos_anteriores=datos_ant,
            datos_nuevos=datos_nuev,
            metadata_extra=meta,
            exito=exito,
            codigo_error=codigo_error,
            mensaje_error=mensaje_error,
            creado_en=datetime.now(),
        )
        
        self.session.add(audit_log)
        await self.session.flush()
        
        return audit_log
    
    # Métodos de conveniencia
    
    async def log_create(
        self,
        recurso_tipo: str,
        recurso_id: str | int,
        datos: dict,
        descripcion: Optional[str] = None,
        **kwargs
    ) -> AuditoriaLog:
        """Registra creación de recurso"""
        return await self.log(
            accion="CREATE",
            recurso_tipo=recurso_tipo,
            recurso_id=recurso_id,
            descripcion=descripcion or f"{recurso_tipo} creado",
            datos_nuevos=datos,
            **kwargs
        )
    
    async def log_read(
        self,
        recurso_tipo: str,
        recurso_id: str | int,
        descripcion: Optional[str] = None,
        **kwargs
    ) -> AuditoriaLog:
        """Registra lectura de recurso (opcional, para auditoría completa)"""
        return await self.log(
            accion="READ",
            recurso_tipo=recurso_tipo,
            recurso_id=recurso_id,
            descripcion=descripcion or f"{recurso_tipo} consultado",
            **kwargs
        )
    
    async def log_update(
        self,
        recurso_tipo: str,
        recurso_id: str | int,
        datos_anteriores: dict,
        datos_nuevos: dict,
        descripcion: Optional[str] = None,
        **kwargs
    ) -> AuditoriaLog:
        """Registra actualización de recurso"""
        return await self.log(
            accion="UPDATE",
            recurso_tipo=recurso_tipo,
            recurso_id=recurso_id,
            descripcion=descripcion or f"{recurso_tipo} actualizado",
            datos_anteriores=datos_anteriores,
            datos_nuevos=datos_nuevos,
            **kwargs
        )
    
    async def log_delete(
        self,
        recurso_tipo: str,
        recurso_id: str | int,
        datos_eliminados: dict,
        descripcion: Optional[str] = None,
        **kwargs
    ) -> AuditoriaLog:
        """Registra eliminación de recurso"""
        return await self.log(
            accion="DELETE",
            recurso_tipo=recurso_tipo,
            recurso_id=recurso_id,
            descripcion=descripcion or f"{recurso_tipo} eliminado",
            datos_anteriores=datos_eliminados,
            **kwargs
        )
    
    async def log_login(
        self,
        username: str,
        exito: bool = True,
        codigo_error: Optional[str] = None,
        mensaje_error: Optional[str] = None
    ) -> AuditoriaLog:
        """Registra intento de login"""
        return await self.log(
            accion="LOGIN",
            recurso_tipo="chofer",
            recurso_id=username,
            descripcion=f"Login {'exitoso' if exito else 'fallido'} para {username}",
            exito=exito,
            codigo_error=codigo_error,
            mensaje_error=mensaje_error,
        )
    
    async def log_logout(
        self,
        username: str
    ) -> AuditoriaLog:
        """Registra logout"""
        return await self.log(
            accion="LOGOUT",
            recurso_tipo="chofer",
            recurso_id=username,
            descripcion=f"Logout de {username}",
        )
    
    async def log_export(
        self,
        recurso_tipo: str,
        filtros: dict,
        total_registros: int
    ) -> AuditoriaLog:
        """Registra exportación de datos"""
        return await self.log(
            accion="EXPORT",
            recurso_tipo=recurso_tipo,
            descripcion=f"Exportación de {recurso_tipo}: {total_registros} registros",
            metadata_extra={"filtros": filtros, "total_registros": total_registros},
        )
    
    async def log_error(
        self,
        accion: str,
        recurso_tipo: str,
        recurso_id: Optional[str | int],
        error: Exception,
        codigo_error: str = "INTERNAL_ERROR"
    ) -> AuditoriaLog:
        """Registra error en operación"""
        return await self.log(
            accion=accion.upper(),
            recurso_tipo=recurso_tipo,
            recurso_id=recurso_id,
            descripcion=f"Error en {accion} {recurso_tipo}: {str(error)}",
            exito=False,
            codigo_error=codigo_error,
            mensaje_error=str(error),
        )


def get_audit_logger(
    session: AsyncSession,
    current_user: Optional[Chofer] = None,
    request: Optional[Request] = None
) -> AuditLogger:
    """Factory para crear AuditLogger (útil como dependency)"""
    return AuditLogger(session, current_user, request)