"""
SUNSHINE CONTROL - Aplicación Principal FastAPI
Sistema Integral de Control de Accesos, Transporte, Contenedores, Seguridad y Operaciones Logísticas
para SUNSHINE EXPORT S.A.C.

Arquitectura: Clean Architecture + Domain-Driven Design
"""
# Configurar event loop compatible con drivers asíncronos de PostgreSQL en Windows.
import sys
if sys.platform == "win32":
    import asyncio
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    except Exception:
        pass  # Ya configurado o no disponible

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse, RedirectResponse
from fastapi.exceptions import RequestValidationError
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import IntegrityError, OperationalError
import logging

from config import settings
from database import init_db, close_db
from api.v1.router import api_router
from core.exceptions import (
    SunshineException,
    NotFoundException,
    ConflictException,
    BusinessRuleException,
    AuthorizationException,
)
from core.logging_config import setup_logging
from core.dependencies import get_current_user, get_optional_user
from core.security import decode_token, TokenExpiredException, TokenInvalidException
from models.personas_vehiculos import Chofer
from models.usuarios import UsuarioSistema
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.engine import make_url


# Configurar logging
setup_logging()
logger = logging.getLogger(__name__)

# Templates y archivos estáticos - usar Environment directamente sin cache
from jinja2 import Environment, FileSystemLoader, select_autoescape

# Create Jinja2 environment with no cache and autoescape
jinja_env = Environment(
    loader=FileSystemLoader("app/templates"),
    autoescape=select_autoescape(['html', 'xml']),
    auto_reload=True,
    cache_size=0,  # Disable cache
    enable_async=True,
)

# Función helper para renderizar templates
async def render_template(template_name: str, context: dict) -> str:
    """Renderiza un template de forma asíncrona"""
    template = jinja_env.get_template(template_name)
    render_context = context.copy()
    request = render_context.get("request")
    if request is not None:
        render_context["url_for"] = request.url_for
    return await template.render_async(**render_context)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestión del ciclo de vida de la aplicación"""
    # Startup
    logger.info("[START] Iniciando SUNSHINE CONTROL v%s", settings.app_version)
    logger.info("Environment: %s", settings.environment)

    try:
        db_url = make_url(settings.database_url_async)
        logger.info(
            "[DB] Destino: %s@%s:%s/%s (ssl=%s)",
            db_url.username,
            db_url.host,
            db_url.port,
            db_url.database,
            settings.database_ssl,
        )
    except Exception:
        logger.warning("[DB] No se pudo interpretar DATABASE_URL")

    try:
        await init_db()
        logger.info("[OK] Motor de base de datos inicializado")
    except Exception as e:
        logger.error("[ERROR] Error conectando a BD: %s", e)
        raise
    
    yield
    
    # Shutdown
    logger.info("[STOP] Cerrando SUNSHINE CONTROL")
    await close_db()


app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
# SUNSHINE CONTROL - API Documentation

Sistema Integral de Control de Accesos, Transporte, Contenedores, Seguridad y Operaciones Logísticas
para **SUNSHINE EXPORT S.A.C.**

## Módulos Principales

### 🔐 Autenticación y Autorización
- Login/Logout con JWT
- Roles y permisos granulares
- Refresh tokens

### 🚗 Control de Vehículos
- Registro de camionetas y camiones
- Categorías: PLANTA, INTERNO, EXTERNO
- Ingresos/Salidas con trazabilidad completa
- Fotos de condición (solo PLANTA)

### 📦 Control de Contenedores
- Tracto + Carreta
- Ingresos/Salidas con naviera y tipo de nave
- Precintos: SUNSHINE, APHIS, SENASA
- Guías de remisión

### 👥 Gestión de Personas
- Choferes con brevete
- Visitantes y personal

### 📊 Reportes y Auditoría
- Estado actual de vehículos/contenedores
- Historial de movimientos
- Logs de auditoría

## Autenticación
Usa el endpoint `/api/v1/auth/login` para obtener token JWT.
Incluye en header: `Authorization: Bearer <token>`
    """,
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
    openapi_url="/openapi.json" if settings.debug else None,
)


# ============================================================
# STATIC FILES & TEMPLATES
# ============================================================

app.mount("/static", StaticFiles(directory="app/static"), name="static")


# ============================================================
# MIDDLEWARE
# ============================================================

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# WEB ROUTES (Server-side rendered)
# ============================================================

async def get_current_user_web(request: Request) -> Chofer | UsuarioSistema | None:
    """Obtiene usuario actual desde cookie/token para vistas web"""
    from database import AsyncSessionLocal

    token = request.cookies.get("access_token")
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
                stmt = select(Chofer).where(Chofer.id_chofer == chofer_id)
            except ValueError:
                stmt = select(Chofer).where(Chofer.brevete == token_data.sub)
            
            result = await session.execute(stmt)
            return result.scalar_one_or_none()
    except (TokenExpiredException, TokenInvalidException):
        return None


@app.get("/login", response_class=HTMLResponse, tags=["Web"])
async def login_page(request: Request):
    """Página de login"""
    user = await get_current_user_web(request)
    if user:
        return RedirectResponse(url="/dashboard", status_code=302)
    html = await render_template("auth/login.html", {"request": request, "app_version": "2.0.0"})
    return HTMLResponse(content=html)


@app.post("/auth/logout", tags=["Web"])
async def logout_web(request: Request):
    """Logout para vistas web - elimina cookie"""
    response = RedirectResponse(url="/login", status_code=302)
    response.delete_cookie("access_token")
    response.delete_cookie("refresh_token")
    return response


@app.get("/dashboard", response_class=HTMLResponse, tags=["Web"])
async def dashboard_page(request: Request):
    """Dashboard principal"""
    user = await get_current_user_web(request)
    if not user:
        return RedirectResponse(url="/login", status_code=302)
    
    html = await render_template("dashboard/index.html", {"request": request, "user": user, "app_version": "2.0.0"})
    return HTMLResponse(content=html)


# ============================================================
# EXCEPTION HANDLERS
# ============================================================

@app.exception_handler(SunshineException)
async def sunshine_exception_handler(request: Request, exc: SunshineException):
    logger.error("SunshineException: %s", exc)
    # Si es petición web (HTML), renderizar template de error
    if "text/html" in request.headers.get("accept", ""):
        html = await render_template("components/error.html", {"request": request, "error": exc.detail, "status_code": exc.status_code})
        return HTMLResponse(content=html, status_code=exc.status_code)
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.__class__.__name__, "message": exc.detail, "code": exc.code},
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.error("ValidationError: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"error": "ValidationError", "message": "Datos de entrada inválidos", "details": exc.errors()},
    )

@app.exception_handler(IntegrityError)
async def integrity_error_handler(request: Request, exc: IntegrityError):
    logger.error("IntegrityError: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"error": "IntegrityError", "message": "Conflicto de integridad en la base de datos", "code": "INTEGRITY_ERROR"},
    )

@app.exception_handler(OperationalError)
async def operational_error_handler(request: Request, exc: OperationalError):
    logger.error("OperationalError: %s", exc)
    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={"error": "OperationalError", "message": "Error de conexión a la base de datos", "code": "DB_OPERATIONAL_ERROR"},
    )

@app.exception_handler(Exception)
async def generic_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled exception: %s", exc)
    if "text/html" in request.headers.get("accept", ""):
        html = await render_template("components/error.html", {"request": request, "error": "Error interno del servidor", "status_code": 500})
        return HTMLResponse(content=html, status_code=500)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"error": "InternalServerError", "message": "Error interno del servidor", "code": "INTERNAL_ERROR"},
    )


# ============================================================
# API ROUTERS
# ============================================================

app.include_router(api_router, prefix="/api/v1")


# ============================================================
# HEALTH CHECK
# ============================================================

@app.get("/health", tags=["Health"])
async def health_check():
    """Liveness check ligero para el balanceador de Render."""
    return {"status": "ok", "service": "sunshine-control"}


@app.get("/", tags=["Root"])
async def root():
    """Endpoint raíz - redirige a dashboard o login"""
    return RedirectResponse(url="/dashboard", status_code=302)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
