"""
Endpoints de Autenticación y Autorización
"""
import asyncio
import hashlib
import secrets
import smtplib
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import or_, select
from pydantic import BaseModel, Field, field_validator

from database import get_async_session, get_async_session_factory
from models.personas_vehiculos import Chofer
from models.usuarios import UsuarioSistema, TokenRecuperacion
from core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    verify_password,
    get_password_hash,
    verify_token_type,
)
from core.dependencies import (
    get_current_user,
    get_current_token_data,
    require_permissions,
    Permissions,
)
from core.exceptions import AuthenticationException, ConflictException
from core.logging_config import log_audit, get_logger
from core.rate_limit import SlidingWindowLimiter, client_ip
from config import settings

router = APIRouter()
logger = get_logger(__name__)

# Límites por IP para frenar fuerza bruta y abuso del registro.
login_ip_limiter = SlidingWindowLimiter(limit=30, window_seconds=300)
login_user_limiter = SlidingWindowLimiter(limit=10, window_seconds=300)
register_limiter = SlidingWindowLimiter(limit=5, window_seconds=3600)
forgot_password_limiter = SlidingWindowLimiter(limit=3, window_seconds=900)
reset_password_limiter = SlidingWindowLimiter(limit=5, window_seconds=900)


# ============================================================
# SCHEMAS
# ============================================================

class LoginRequest(BaseModel):
    """Credenciales de login"""
    username: str = Field(..., description="Brevete del chofer o username")
    password: str = Field(..., min_length=1, description="Contraseña")


class TokenResponse(BaseModel):
    """Respuesta con tokens JWT"""
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # segundos
    user: "UserInfo"


class UserInfo(BaseModel):
    """Información básica del usuario"""
    id: int
    username: str
    nombre_completo: str
    roles: list[str]
    permissions: list[str]
    email: str | None = None
    activo: bool = True


class RefreshTokenRequest(BaseModel):
    """Request para renovar access token"""
    refresh_token: str


class ChangePasswordRequest(BaseModel):
    """Request para cambiar contraseña"""
    current_password: str
    new_password: str = Field(..., min_length=8)


class RegisterRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=5, max_length=255)
    nombre_completo: str = Field(..., min_length=2, max_length=160)
    password: str = Field(..., min_length=8, max_length=100)
    # El registro público siempre crea cuentas de vigilancia. El rol enviado
    # por el cliente se ignora deliberadamente.

    @field_validator("username", mode="before")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        normalized = value.strip().lower()
        if "@" not in normalized or "." not in normalized.rsplit("@", 1)[-1]:
            raise ValueError("Ingrese un correo electrónico válido")
        return normalized

    @field_validator("nombre_completo", mode="before")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        return " ".join(value.split())


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)

    @field_validator("email", mode="before")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class ResetPasswordRequest(BaseModel):
    token: str = Field(..., min_length=20, max_length=200)
    new_password: str = Field(..., min_length=8, max_length=100)


class CreateUserRequest(BaseModel):
    """Request para crear usuario (admin)"""
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=100)
    nombre_completo: str = Field(..., min_length=2, max_length=160)
    rol: Literal["operador", "vigilancia"] = "vigilancia"


class UpdateUserRequest(BaseModel):
    activo: bool | None = None
    rol: Literal["operador", "vigilancia"] | None = None


# ============================================================
# HELPERS
# ============================================================

def get_user_roles_and_permissions(chofer: Chofer) -> tuple[list[str], list[str]]:
    """Keep the seeded primary administrator separate from regular driver accounts."""
    roles = ["superadmin"] if chofer.brevete.strip().upper() == "ADMIN001" else ["chofer"]
    from core.dependencies import get_user_permissions
    permissions = get_user_permissions(roles)
    
    return roles, permissions


def build_user_info(user: Chofer | UsuarioSistema) -> UserInfo:
    """Construye la respuesta de usuario para cuentas y perfiles de chofer históricos."""
    if isinstance(user, UsuarioSistema):
        roles = [user.rol]
        from core.dependencies import get_user_permissions
        permissions = get_user_permissions(roles)
        return UserInfo(
            id=user.id_usuario,
            username=user.username,
            nombre_completo=user.nombre_completo,
            roles=roles,
            permissions=permissions,
            email=user.email,
            activo=user.activo,
        )

    roles, permissions = get_user_roles_and_permissions(user)
    return UserInfo(
        id=user.id_chofer,
        username=user.brevete,
        nombre_completo=user.nombre_completo,
        roles=roles,
        permissions=permissions,
    )


def build_account_token_data(user: UsuarioSistema) -> dict:
    from core.dependencies import get_user_permissions
    roles = [user.rol]
    return {
        "sub": f"usuario:{user.id_usuario}",
        "username": user.username,
        "roles": roles,
        "permissions": get_user_permissions(roles),
    }


def build_token_response(user: Chofer | UsuarioSistema) -> TokenResponse:
    user_info = build_user_info(user)
    token_data = (
        build_account_token_data(user)
        if isinstance(user, UsuarioSistema)
        else {
            "sub": str(user.id_chofer),
            "username": user.brevete,
            "roles": user_info.roles,
            "permissions": user_info.permissions,
        }
    )
    return TokenResponse(
        access_token=create_access_token(token_data),
        refresh_token=create_refresh_token(token_data),
        expires_in=settings.access_token_expire_minutes * 60,
        user=user_info,
    )


def _send_password_reset_email(email: str, name: str, token: str) -> None:
    message = EmailMessage()
    message["Subject"] = "Restablecer contraseña - SUNSHINE CONTROL"
    message["From"] = settings.smtp_from
    message["To"] = email
    reset_url = f"{settings.frontend_base_url.rstrip('/')}/login?reset_token={token}"
    message.set_content(
        f"Hola {name},\n\n"
        f"Use este enlace para cambiar su contraseña (válido por 30 minutos):\n{reset_url}\n\n"
        "Si no solicitó este cambio, ignore este mensaje."
    )
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as smtp:
        if settings.smtp_use_tls:
            smtp.starttls()
        if settings.smtp_user:
            smtp.login(settings.smtp_user, settings.smtp_password or "")
        smtp.send_message(message)


# ============================================================
# ENDPOINTS
# ============================================================

@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Iniciar sesión",
    description="Autentica una cuenta de usuario o un chofer histórico"
)
async def login(
    credentials: LoginRequest,
    request: Request,
    session_factory = Depends(get_async_session_factory)
):
    ip = client_ip(request)
    login_ip_limiter.check(ip)
    login_user_limiter.check(f"{ip}:{credentials.username.strip().lower()}")

    username = credentials.username.strip()
    async with session_factory() as session:
        result = await session.execute(
            select(UsuarioSistema).where(
                or_(
                    UsuarioSistema.username == username.lower(),
                    UsuarioSistema.email == username.lower(),
                )
            )
        )
        account = result.scalar_one_or_none()
        if account:
            if not account.activo or not verify_password(credentials.password, account.password_hash):
                raise AuthenticationException("Credenciales inválidas")
            return build_token_response(account)

        result = await session.execute(
            select(Chofer).where(Chofer.brevete == username.upper())
        )
        chofer = result.scalar_one_or_none()
        if not chofer or not chofer.activo or not chofer.password_hash or not verify_password(credentials.password, chofer.password_hash):
            raise AuthenticationException("Credenciales inválidas")
        return build_token_response(chofer)


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar cuenta de usuario"
)
async def register(
    payload: RegisterRequest,
    request: Request,
    session_factory = Depends(get_async_session_factory)
):
    if not settings.public_registration_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="El registro público está deshabilitado. Contacte al administrador.",
        )
    register_limiter.check(client_ip(request))

    async with session_factory() as session:
        result = await session.execute(
            select(UsuarioSistema).where(
                or_(
                    UsuarioSistema.username == payload.username,
                    UsuarioSistema.email == payload.email,
                )
            )
        )
        if result.scalar_one_or_none():
            raise ConflictException("El usuario o correo ya está registrado")

        account = UsuarioSistema(
            username=payload.username,
            email=payload.email,
            nombre_completo=payload.nombre_completo,
            password_hash=get_password_hash(payload.password),
            rol="vigilancia",
            activo=True,
        )
        session.add(account)
        try:
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        await session.refresh(account)
        return build_token_response(account)


@router.post("/password/forgot", summary="Solicitar recuperación de contraseña")
async def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    session_factory = Depends(get_async_session_factory)
):
    forgot_password_limiter.check(client_ip(request))

    if not settings.smtp_host or not settings.smtp_from:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="La recuperación por correo no está configurada. Contacte al administrador.",
        )

    async with session_factory() as session:
        result = await session.execute(
            select(UsuarioSistema).where(UsuarioSistema.email == payload.email)
        )
        account = result.scalar_one_or_none()
        if account and account.activo:
            raw_token = secrets.token_urlsafe(32)
            token = TokenRecuperacion(
                id_usuario=account.id_usuario,
                token_hash=hashlib.sha256(raw_token.encode("utf-8")).hexdigest(),
                expira_en=datetime.now(timezone.utc) + timedelta(minutes=30),
            )
            session.add(token)
            await session.commit()
            try:
                await asyncio.to_thread(
                    _send_password_reset_email,
                    account.email,
                    account.nombre_completo,
                    raw_token,
                )
            except (OSError, smtplib.SMTPException):
                logger.exception("No se pudo enviar el correo de recuperación")
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="No se pudo enviar el correo de recuperación. Intente más tarde.",
                )
    return {"message": "Si el correo está registrado, recibirá instrucciones para recuperar su contraseña."}


@router.post("/password/reset", summary="Restablecer contraseña")
async def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    session_factory = Depends(get_async_session_factory)
):
    reset_password_limiter.check(client_ip(request))

    token_hash = hashlib.sha256(payload.token.encode("utf-8")).hexdigest()
    async with session_factory() as session:
        result = await session.execute(
            select(TokenRecuperacion).where(TokenRecuperacion.token_hash == token_hash)
        )
        token = result.scalar_one_or_none()
        now = datetime.now(timezone.utc)
        if not token or token.usado_en or token.expira_en <= now:
            raise AuthenticationException("El enlace de recuperación es inválido o expiró")

        result = await session.execute(
            select(UsuarioSistema).where(UsuarioSistema.id_usuario == token.id_usuario)
        )
        account = result.scalar_one_or_none()
        if not account or not account.activo:
            raise AuthenticationException("El enlace de recuperación es inválido o expiró")

        account.password_hash = get_password_hash(payload.new_password)
        token.usado_en = now
        await session.commit()
    return {"message": "Contraseña actualizada. Ya puede iniciar sesión."}


@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Renovar access token",
    description="Usa refresh token para obtener nuevo access token"
)
async def refresh_token(
    request: RefreshTokenRequest,
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        try:
            token_data = decode_token(request.refresh_token)
            
            if not verify_token_type(token_data, "refresh"):
                raise AuthenticationException("Token inválido: no es refresh token")
            
            if token_data.sub.startswith("usuario:"):
                user_id = int(token_data.sub.split(":", 1)[1])
                result = await session.execute(
                    select(UsuarioSistema).where(UsuarioSistema.id_usuario == user_id)
                )
                user = result.scalar_one_or_none()
            else:
                try:
                    chofer_id = int(token_data.sub)
                    stmt = select(Chofer).where(Chofer.id_chofer == chofer_id)
                except ValueError:
                    stmt = select(Chofer).where(Chofer.brevete == token_data.sub)
                result = await session.execute(stmt)
                user = result.scalar_one_or_none()

            if not user or not user.activo:
                raise AuthenticationException("Usuario no encontrado o inactivo")
            return build_token_response(user)
        except Exception:
            raise AuthenticationException("Refresh token inválido o expirado")


@router.post(
    "/logout",
    summary="Cerrar sesión",
    description="Invalida tokens (cliente debe descartarlos)"
)
async def logout(
    current_user: Chofer | UsuarioSistema = Depends(get_current_user)
):
    actor_id = getattr(current_user, "id_usuario", None) or getattr(current_user, "id_chofer", None) or "unknown"
    log_audit(logger, "LOGOUT", "usuario", actor_id, actor_id)
    return {"message": "Sesión cerrada correctamente"}


@router.get(
    "/me",
    response_model=UserInfo,
    summary="Obtener usuario actual",
    description="Devuelve información del usuario autenticado"
)
async def get_current_user_info(
    current_user: Chofer | UsuarioSistema = Depends(get_current_user)
):
    if not current_user.activo:
        raise AuthenticationException("Usuario inactivo")
    return build_user_info(current_user)


@router.put(
    "/me/password",
    summary="Cambiar contraseña",
    description="Cambia la contraseña del usuario actual"
)
async def change_password(
    request: ChangePasswordRequest,
    current_user: Chofer | UsuarioSistema = Depends(get_current_user),
    session: AsyncSession = Depends(get_async_session),
):
    if not verify_password(request.current_password, current_user.password_hash):
        raise AuthenticationException("Contraseña actual incorrecta")
    current_user.password_hash = get_password_hash(request.new_password)
    await session.commit()
    actor_id = getattr(current_user, "id_usuario", None) or getattr(current_user, "id_chofer", None) or "unknown"
    log_audit(logger, "PASSWORD_CHANGE", "usuario", actor_id, actor_id)
    return {"message": "Contraseña actualizada correctamente"}


# ============================================================
# ADMIN ENDPOINTS (requieren permisos de admin)
# ============================================================

@router.post(
    "/users",
    response_model=UserInfo,
    status_code=status.HTTP_201_CREATED,
    summary="Crear usuario (Admin)",
    description="Crea un nuevo usuario/chofer en el sistema",
    dependencies=[Depends(require_permissions(Permissions.USER_MANAGE))]
)
async def create_user(
    request: CreateUserRequest,
    current_user: Chofer | UsuarioSistema = Depends(get_current_user),
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        stmt = select(UsuarioSistema).where(
            or_(
                UsuarioSistema.username == request.username.strip().lower(),
                UsuarioSistema.email == request.email.strip().lower(),
            )
        )
        result = await session.execute(stmt)
        if result.scalar_one_or_none():
            raise ConflictException("El usuario o correo ya está registrado")

        account = UsuarioSistema(
            username=request.username.strip().lower(),
            email=request.email.strip().lower(),
            nombre_completo=" ".join(request.nombre_completo.split()),
            password_hash=get_password_hash(request.password),
            rol=request.rol,
            activo=True,
        )
        session.add(account)
        await session.flush()
        await session.commit()
        actor_id = getattr(current_user, "id_usuario", None) or getattr(current_user, "id_chofer", None) or "unknown"
        log_audit(logger, "CREATE", "usuario", account.id_usuario, actor_id,
                  {"username": account.username, "rol": account.rol})
        return build_user_info(account)


@router.get(
    "/users",
    response_model=list[UserInfo],
    summary="Listar usuarios (Admin)",
    dependencies=[Depends(require_permissions(Permissions.USER_MANAGE))]
)
async def list_users(
    session_factory = Depends(get_async_session_factory)
):
    async with session_factory() as session:
        stmt = select(UsuarioSistema).order_by(UsuarioSistema.id_usuario)
        result = await session.execute(stmt)
        accounts = result.scalars().all()
        return [build_user_info(account) for account in accounts]


@router.put(
    "/users/{user_id}",
    response_model=UserInfo,
    summary="Actualizar cuenta (Admin)",
    dependencies=[Depends(require_permissions(Permissions.USER_MANAGE))],
)
async def update_user(
    user_id: int,
    request: UpdateUserRequest,
    current_user: Chofer | UsuarioSistema = Depends(get_current_user),
    session_factory=Depends(get_async_session_factory),
):
    async with session_factory() as session:
        account = await session.get(UsuarioSistema, user_id)
        if not account:
            raise HTTPException(status_code=404, detail="Usuario no encontrado")
        if request.activo is False and getattr(current_user, "id_usuario", None) == user_id:
            raise HTTPException(status_code=400, detail="No puedes desactivar tu propia cuenta")
        if request.activo is not None:
            account.activo = request.activo
        if request.rol is not None:
            account.rol = request.rol
        await session.commit()
        await session.refresh(account)
        actor_id = getattr(current_user, "id_usuario", None) or getattr(current_user, "id_chofer", None) or "unknown"
        log_audit(logger, "UPDATE", "usuario", user_id, actor_id,
                  {"username": account.username, "rol": account.rol, "activo": account.activo})
        return build_user_info(account)


# Rebuild para forward references
TokenResponse.model_rebuild()
