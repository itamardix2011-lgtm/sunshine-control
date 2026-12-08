"""
Dependencias de FastAPI: DB session, usuario actual, permisos, roles
"""
from typing import AsyncGenerator, Optional, List
from fastapi import Depends, HTTPException, status, Header, Request
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from database import get_async_session
from models.personas_vehiculos import Chofer
from models.usuarios import UsuarioSistema
from core.security import decode_token, verify_token_type, TokenData
from core.exceptions import (
    AuthenticationException,
    AuthorizationException,
    TokenExpiredException,
    TokenInvalidException,
)
from config import settings


# OAuth2 scheme para Swagger UI
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/v1/auth/login",
    auto_error=False
)


async def get_db_session() -> AsyncGenerator[AsyncSession, None]:
    """Dependency para obtener sesión de BD"""
    from database import AsyncSessionLocal
    if AsyncSessionLocal is None:
        raise RuntimeError("DB no inicializada. Llama init_db() al inicio.")
    async with AsyncSessionLocal() as session:
        yield session


async def get_current_token_data(
    token: Optional[str] = Depends(oauth2_scheme)
) -> TokenData:
    """
    Decodifica y valida token JWT del header Authorization
    
    Raises:
        AuthenticationException: Si no hay token o es inválido/expirado
    """
    if not token:
        raise AuthenticationException("Token de autorización requerido")
    
    try:
        token_data = decode_token(token)
        
        # Verificar que sea access token
        if not verify_token_type(token_data, "access"):
            raise AuthenticationException("Tipo de token inválido")
            
        return token_data
        
    except TokenExpiredException:
        raise AuthenticationException("Token expirado", code="TOKEN_EXPIRED")
    except TokenInvalidException:
        raise AuthenticationException("Token inválido", code="TOKEN_INVALID")


async def get_current_user(
    request: Request,
    token_data: TokenData = Depends(get_current_token_data),
    session: AsyncSession = Depends(get_async_session),
) -> Chofer | UsuarioSistema:
    """
    Obtiene una cuenta del sistema o, por compatibilidad, un chofer histórico.
    """
    if not session:
        raise AuthenticationException("Sesión de base de datos no disponible")
    if token_data.sub.startswith("usuario:"):
        try:
            user_id = int(token_data.sub.split(":", 1)[1])
        except ValueError:
            raise AuthenticationException("Token de usuario inválido")
        result = await session.execute(
            select(UsuarioSistema).where(UsuarioSistema.id_usuario == user_id)
        )
        user = result.scalar_one_or_none()
        if not user or not user.activo:
            raise AuthenticationException("Usuario no encontrado o inactivo")
        return user

    # Mantener sesiones existentes creadas para perfiles de chofer.
    try:
        chofer_id = int(token_data.sub)
        stmt = select(Chofer).where(Chofer.id_chofer == chofer_id)
    except ValueError:
        # Si sub no es int, buscar por brevete
        stmt = select(Chofer).where(Chofer.brevete == token_data.sub)
    
    result = await session.execute(stmt)
    chofer = result.scalar_one_or_none()
    
    if not chofer:
        raise AuthenticationException("Usuario no encontrado en el sistema")
    
    return chofer


async def get_current_active_user(
    current_user: Chofer | UsuarioSistema = Depends(get_current_user)
) -> Chofer | UsuarioSistema:
    """Verifica que el usuario esté activo"""
    if not current_user.activo:
        raise AuthenticationException("Usuario inactivo")
    return current_user


# ============================================================
# PERMISOS Y ROLES
# ============================================================

class Permissions:
    """Definición de permisos del sistema"""
    
    # Vehículos
    VEHICULO_CREATE = "vehiculo:create"
    VEHICULO_READ = "vehiculo:read"
    VEHICULO_UPDATE = "vehiculo:update"
    VEHICULO_DELETE = "vehiculo:delete"
    
    # Ingresos/Salidas Vehículo
    INGRESO_VEHICULO_CREATE = "ingreso_vehiculo:create"
    INGRESO_VEHICULO_READ = "ingreso_vehiculo:read"
    INGRESO_VEHICULO_UPDATE = "ingreso_vehiculo:update"
    INGRESO_VEHICULO_DELETE = "ingreso_vehiculo:delete"
    SALIDA_VEHICULO_CREATE = "salida_vehiculo:create"
    SALIDA_VEHICULO_READ = "salida_vehiculo:read"
    SALIDA_VEHICULO_UPDATE = "salida_vehiculo:update"
    SALIDA_VEHICULO_DELETE = "salida_vehiculo:delete"
    
    # Fotos
    FOTO_CREATE = "foto:create"
    FOTO_READ = "foto:read"
    FOTO_DELETE = "foto:delete"
    
    # Contenedores
    CONTENEDOR_CREATE = "contenedor:create"
    CONTENEDOR_READ = "contenedor:read"
    CONTENEDOR_UPDATE = "contenedor:update"
    CONTENEDOR_DELETE = "contenedor:delete"
    
    # Ingresos/Salidas Contenedor
    INGRESO_CONTENEDOR_CREATE = "ingreso_contenedor:create"
    INGRESO_CONTENEDOR_READ = "ingreso_contenedor:read"
    INGRESO_CONTENEDOR_UPDATE = "ingreso_contenedor:update"
    INGRESO_CONTENEDOR_DELETE = "ingreso_contenedor:delete"
    SALIDA_CONTENEDOR_CREATE = "salida_contenedor:create"
    SALIDA_CONTENEDOR_READ = "salida_contenedor:read"
    SALIDA_CONTENEDOR_UPDATE = "salida_contenedor:update"
    SALIDA_CONTENEDOR_DELETE = "salida_contenedor:delete"
    
    # Precintos y Guías
    PRECINTO_CREATE = "precinto:create"
    PRECINTO_READ = "precinto:read"
    PRECINTO_UPDATE = "precinto:update"
    PRECINTO_DELETE = "precinto:delete"
    GUIA_CREATE = "guia:create"
    GUIA_READ = "guia:read"
    GUIA_UPDATE = "guia:update"
    GUIA_DELETE = "guia:delete"
    
    # Choferes
    CHOFER_CREATE = "chofer:create"
    CHOFER_READ = "chofer:read"
    CHOFER_UPDATE = "chofer:update"
    CHOFER_DELETE = "chofer:delete"
    
    # Catálogos
    CATALOGO_READ = "catalogo:read"
    CATALOGO_MANAGE = "catalogo:manage"
    
    # Reportes
    REPORTE_READ = "reporte:read"
    REPORTE_EXPORT = "reporte:export"
    
    # Administración
    USER_MANAGE = "user:manage"
    ROLE_MANAGE = "role:manage"
    AUDIT_READ = "audit:read"
    AUDIT_DELETE = "audit:delete"
    CONFIG_MANAGE = "config:manage"
    
    # Patio
    PATIO_READ = "patio:read"
    PATIO_WRITE = "patio:write"
    PATIO_UPDATE = "patio:update"

    # Control de visitantes y autorizaciones
    VISITA_READ = "visita:read"
    VISITA_CREATE = "visita:create"
    VISITA_UPDATE = "visita:update"
    VISITA_DELETE = "visita:delete"
    VISITANTE_READ = "visitante:read"
    VISITANTE_CREATE = "visitante:create"
    VISITANTE_UPDATE = "visitante:update"
    VISITANTE_DELETE = "visitante:delete"
    AUTORIZACION_READ = "autorizacion:read"
    AUTORIZACION_CREATE = "autorizacion:create"
    AUTORIZACION_UPDATE = "autorizacion:update"
    AUTORIZACION_DELETE = "autorizacion:delete"


# Mapeo de roles a permisos
ROLE_PERMISSIONS = {
    "superadmin": [
        # Todos los permisos
        *[getattr(Permissions, perm) for perm in dir(Permissions) if not perm.startswith("_") and not callable(getattr(Permissions, perm)) and isinstance(getattr(Permissions, perm), str)]
    ],
    "admin": [
        Permissions.VEHICULO_CREATE, Permissions.VEHICULO_READ,
        Permissions.VEHICULO_UPDATE, Permissions.VEHICULO_DELETE,
        Permissions.INGRESO_VEHICULO_CREATE, Permissions.INGRESO_VEHICULO_READ,
        Permissions.INGRESO_VEHICULO_UPDATE, Permissions.INGRESO_VEHICULO_DELETE,
        Permissions.SALIDA_VEHICULO_CREATE, Permissions.SALIDA_VEHICULO_READ,
        Permissions.SALIDA_VEHICULO_UPDATE, Permissions.SALIDA_VEHICULO_DELETE,
        Permissions.FOTO_CREATE, Permissions.FOTO_READ, Permissions.FOTO_DELETE,
        Permissions.CONTENEDOR_CREATE, Permissions.CONTENEDOR_READ,
        Permissions.CONTENEDOR_UPDATE, Permissions.CONTENEDOR_DELETE,
        Permissions.INGRESO_CONTENEDOR_CREATE, Permissions.INGRESO_CONTENEDOR_READ,
        Permissions.INGRESO_CONTENEDOR_UPDATE, Permissions.INGRESO_CONTENEDOR_DELETE,
        Permissions.SALIDA_CONTENEDOR_CREATE, Permissions.SALIDA_CONTENEDOR_READ,
        Permissions.SALIDA_CONTENEDOR_UPDATE, Permissions.SALIDA_CONTENEDOR_DELETE,
        Permissions.PRECINTO_CREATE, Permissions.PRECINTO_READ,
        Permissions.PRECINTO_UPDATE, Permissions.PRECINTO_DELETE,
        Permissions.GUIA_CREATE, Permissions.GUIA_READ,
        Permissions.GUIA_UPDATE, Permissions.GUIA_DELETE,
        Permissions.CHOFER_CREATE, Permissions.CHOFER_READ,
        Permissions.CHOFER_UPDATE, Permissions.CHOFER_DELETE,
        Permissions.CATALOGO_READ, Permissions.CATALOGO_MANAGE,
        Permissions.REPORTE_READ, Permissions.REPORTE_EXPORT,
        Permissions.USER_MANAGE, Permissions.AUDIT_READ, Permissions.AUDIT_DELETE,
        Permissions.VISITA_READ, Permissions.VISITA_CREATE,
        Permissions.VISITA_UPDATE, Permissions.VISITA_DELETE,
        Permissions.VISITANTE_READ, Permissions.VISITANTE_CREATE,
        Permissions.VISITANTE_UPDATE, Permissions.VISITANTE_DELETE,
        Permissions.AUTORIZACION_READ, Permissions.AUTORIZACION_CREATE,
        Permissions.AUTORIZACION_UPDATE, Permissions.AUTORIZACION_DELETE,
        Permissions.PATIO_READ, Permissions.PATIO_UPDATE,
    ],
    "operador": [
        Permissions.VEHICULO_READ,
        Permissions.INGRESO_VEHICULO_CREATE, Permissions.INGRESO_VEHICULO_READ,
        Permissions.SALIDA_VEHICULO_CREATE, Permissions.SALIDA_VEHICULO_READ,
        Permissions.FOTO_CREATE, Permissions.FOTO_READ,
        Permissions.CONTENEDOR_CREATE, Permissions.CONTENEDOR_READ,
        Permissions.CONTENEDOR_UPDATE,
        Permissions.INGRESO_CONTENEDOR_CREATE, Permissions.INGRESO_CONTENEDOR_READ,
        Permissions.SALIDA_CONTENEDOR_CREATE, Permissions.SALIDA_CONTENEDOR_READ,
        Permissions.PRECINTO_CREATE, Permissions.PRECINTO_READ,
        Permissions.GUIA_CREATE, Permissions.GUIA_READ,
        Permissions.CHOFER_CREATE, Permissions.CHOFER_READ,
        Permissions.CHOFER_UPDATE,
        Permissions.CATALOGO_READ,
        Permissions.REPORTE_READ,
        Permissions.VISITA_READ, Permissions.VISITA_CREATE,
        Permissions.VISITA_UPDATE, Permissions.VISITA_DELETE,
        Permissions.VISITANTE_READ, Permissions.VISITANTE_CREATE,
        Permissions.VISITANTE_UPDATE, Permissions.VISITANTE_DELETE,
        Permissions.AUTORIZACION_READ, Permissions.AUTORIZACION_CREATE,
        Permissions.AUTORIZACION_UPDATE, Permissions.AUTORIZACION_DELETE,
        Permissions.PATIO_READ, Permissions.PATIO_UPDATE,
    ],
    "vigilancia": [
        Permissions.VEHICULO_READ,
        Permissions.INGRESO_VEHICULO_CREATE,
        Permissions.INGRESO_VEHICULO_READ,
        Permissions.SALIDA_VEHICULO_CREATE,
        Permissions.SALIDA_VEHICULO_READ,
        Permissions.FOTO_CREATE,
        Permissions.FOTO_READ,
        Permissions.CONTENEDOR_CREATE,
        Permissions.CONTENEDOR_READ,
        Permissions.CONTENEDOR_UPDATE,
        Permissions.INGRESO_CONTENEDOR_CREATE,
        Permissions.INGRESO_CONTENEDOR_READ,
        Permissions.SALIDA_CONTENEDOR_CREATE,
        Permissions.SALIDA_CONTENEDOR_READ,
        Permissions.PRECINTO_CREATE,
        Permissions.PRECINTO_READ,
        Permissions.GUIA_CREATE,
        Permissions.GUIA_READ,
        Permissions.CHOFER_CREATE,
        Permissions.CHOFER_READ,
        Permissions.CATALOGO_READ,
        Permissions.REPORTE_READ,
        Permissions.VISITA_READ, Permissions.VISITA_CREATE, Permissions.VISITA_UPDATE,
        Permissions.PATIO_READ,
    ],
    "chofer": [
        Permissions.INGRESO_VEHICULO_READ,
        Permissions.SALIDA_VEHICULO_READ,
        Permissions.CHOFER_READ,  # Solo su propio perfil
    ],
}


def get_user_permissions(roles: List[str]) -> List[str]:
    """Obtiene todos los permisos para una lista de roles"""
    permissions = set()
    for role in roles:
        for perm_value in ROLE_PERMISSIONS.get(role, []):
            # perm_value ya es el string del permiso (ej: "chofer:read")
            permissions.add(perm_value)
    return list(permissions)


def require_roles(*required_roles: str):
    """
    Dependency que requiere uno de los roles especificados
    
    Usage:
        @router.get("/admin-only")
        async def admin_only(user: Chofer = Depends(require_roles("admin", "superadmin"))):
            ...
    """
    async def role_checker(
        token_data: TokenData = Depends(get_current_token_data)
    ) -> TokenData:
        user_roles = token_data.roles
        if not any(role in user_roles for role in required_roles):
            raise AuthorizationException(
                f"Se requiere uno de los roles: {', '.join(required_roles)}"
            )
        return token_data
    
    return role_checker


def require_permissions(*required_permissions: str):
    """
    Dependency que requiere TODOS los permisos especificados
    
    Usage:
        @router.post("/vehiculos")
        async def create_vehiculo(
            user: Chofer = Depends(require_permissions(Permissions.VEHICULO_CREATE))
        ):
            ...
    """
    async def permission_checker(
        token_data: TokenData = Depends(get_current_token_data)
    ) -> TokenData:
        user_permissions = set(token_data.permissions)
        required = set(required_permissions)
        
        if not required.issubset(user_permissions):
            missing = required - user_permissions
            raise AuthorizationException(
                f"Permisos requeridos: {', '.join(missing)}"
            )
        return token_data
    
    return permission_checker


def require_any_permission(*required_permissions: str):
    """
    Dependency que requiere AL MENOS UNO de los permisos especificados
    """
    async def permission_checker(
        token_data: TokenData = Depends(get_current_token_data)
    ) -> TokenData:
        user_permissions = set(token_data.permissions)
        required = set(required_permissions)
        
        if not user_permissions.intersection(required):
            raise AuthorizationException(
                f"Se requiere al menos uno de: {', '.join(required_permissions)}"
            )
        return token_data
    
    return permission_checker


# Dependency opcional: usuario actual si hay token, None si no
async def get_optional_user(
    request: Request,
    token: Optional[str] = Depends(oauth2_scheme),
    session: AsyncSession = Depends(get_async_session),
) -> Optional[Chofer | UsuarioSistema]:
    """Obtiene usuario si hay token válido, None en caso contrario"""
    if not token:
        return None

    try:
        token_data = decode_token(token)
        if not verify_token_type(token_data, "access"):
            return None
        
        if token_data.sub.startswith("usuario:"):
            try:
                user_id = int(token_data.sub.split(":", 1)[1])
            except ValueError:
                return None
            stmt = select(UsuarioSistema).where(UsuarioSistema.id_usuario == user_id)
            result = await session.execute(stmt)
            user = result.scalar_one_or_none()
            return user if user and user.activo else None

        try:
            chofer_id = int(token_data.sub)
            stmt = select(Chofer).where(Chofer.id_chofer == chofer_id)
        except ValueError:
            stmt = select(Chofer).where(Chofer.brevete == token_data.sub)
        
        result = await session.execute(stmt)
        return result.scalar_one_or_none()
        
    except (TokenExpiredException, TokenInvalidException):
        return None
