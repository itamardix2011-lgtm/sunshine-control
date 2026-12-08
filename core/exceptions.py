"""
Excepciones personalizadas para SUNSHINE CONTROL
"""


class SunshineException(Exception):
    """Excepción base para todas las excepciones de la aplicación"""
    
    def __init__(
        self,
        detail: str,
        status_code: int = 400,
        code: str | None = None,
        headers: dict | None = None
    ):
        self.detail = detail
        self.status_code = status_code
        self.code = code or self.__class__.__name__
        self.headers = headers
        super().__init__(detail)


class NotFoundException(SunshineException):
    """Recurso no encontrado"""
    
    def __init__(self, resource: str, identifier: str | int):
        super().__init__(
            detail=f"{resource} con identificador '{identifier}' no encontrado",
            status_code=404,
            code="NOT_FOUND"
        )


class ConflictException(SunshineException):
    """Conflicto de recursos (duplicados, estado inválido)"""
    
    def __init__(self, detail: str, code: str = "CONFLICT"):
        super().__init__(
            detail=detail,
            status_code=409,
            code=code
        )


class BusinessRuleException(SunshineException):
    """Violación de reglas de negocio"""
    
    def __init__(self, detail: str, code: str = "BUSINESS_RULE_VIOLATION"):
        super().__init__(
            detail=detail,
            status_code=422,
            code=code
        )


class AuthorizationException(SunshineException):
    """Error de autorización/permisos"""
    
    def __init__(self, detail: str = "No tiene permisos para realizar esta acción", code: str = "FORBIDDEN"):
        super().__init__(
            detail=detail,
            status_code=403,
            code=code
        )


class ValidationException(SunshineException):
    """Error de validación de datos"""
    
    def __init__(self, detail: str, field: str | None = None, code: str = "VALIDATION_ERROR"):
        msg = f"{field}: {detail}" if field else detail
        super().__init__(
            detail=msg,
            status_code=422,
            code=code
        )


class AuthenticationException(SunshineException):
    """Error de autenticación"""
    
    def __init__(self, detail: str = "Credenciales inválidas", code: str = "UNAUTHORIZED"):
        super().__init__(
            detail=detail,
            status_code=401,
            code=code,
            headers={"WWW-Authenticate": "Bearer"}
        )


class TokenExpiredException(AuthenticationException):
    """Token JWT expirado"""
    
    def __init__(self):
        super().__init__(
            detail="Token expirado, por favor inicie sesión nuevamente",
            code="TOKEN_EXPIRED"
        )


class TokenInvalidException(AuthenticationException):
    """Token JWT inválido"""
    
    def __init__(self):
        super().__init__(
            detail="Token inválido o malformado",
            code="TOKEN_INVALID"
        )


class RateLimitException(SunshineException):
    """Límite de tasa excedido"""
    
    def __init__(self, detail: str = "Demasiadas solicitudes, intente más tarde"):
        super().__init__(
            detail=detail,
            status_code=429,
            code="RATE_LIMIT_EXCEEDED"
        )