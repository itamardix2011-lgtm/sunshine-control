"""
Seguridad: JWT, hashing de contraseñas, validación de tokens
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import jwt, JWTError
from passlib.context import CryptContext
from pydantic import BaseModel
from config import settings
from core.exceptions import TokenExpiredException, TokenInvalidException


# Password hashing
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class TokenData(BaseModel):
    """Datos decodificados del token JWT"""
    sub: str  # user_id o username
    username: str
    roles: list[str] = []
    permissions: list[str] = []
    exp: int
    iat: int
    type: str = "access"  # access, refresh


def get_password_hash(password: str) -> str:
    """Genera hash seguro de contraseña"""
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifica contraseña contra hash"""
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(
    data: dict,
    expires_delta: Optional[timedelta] = None
) -> str:
    """
    Crea token de acceso JWT
    
    Args:
        data: Datos a incluir en el token (sub, username, roles, permissions)
        expires_delta: Tiempo de expiración personalizado
    """
    to_encode = data.copy()
    
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.access_token_expire_minutes
        )
    
    to_encode.update({
        "exp": int(expire.timestamp()),
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "type": "access",
    })
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    return encoded_jwt


def create_refresh_token(data: dict) -> str:
    """Crea token de refresh (larga duración)"""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(days=30)
    
    to_encode.update({
        "exp": int(expire.timestamp()),
        "iat": int(datetime.now(timezone.utc).timestamp()),
        "type": "refresh",
    })
    
    encoded_jwt = jwt.encode(
        to_encode,
        settings.secret_key,
        algorithm=settings.algorithm
    )
    return encoded_jwt


def decode_token(token: str) -> TokenData:
    """
    Decodifica y valida token JWT
    
    Raises:
        TokenExpiredException: Si el token expiró
        TokenInvalidException: Si el token es inválido
    """
    try:
        payload = jwt.decode(
            token,
            settings.secret_key,
            algorithms=[settings.algorithm]
        )
        
        # Validar tipo de token
        token_type = payload.get("type")
        if token_type not in ("access", "refresh"):
            raise TokenInvalidException()
        
        return TokenData(**payload)
        
    except jwt.ExpiredSignatureError:
        raise TokenExpiredException()
    except JWTError:
        raise TokenInvalidException()


def verify_token_type(token_data: TokenData, expected_type: str) -> bool:
    """Verifica que el token sea del tipo esperado"""
    return token_data.type == expected_type