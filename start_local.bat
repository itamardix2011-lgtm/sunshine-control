@echo off
chcp 65001 >nul
echo ============================================================
echo  SUNSHINE CONTROL - Inicio Local (Windows)
echo ============================================================

:: Verificar Docker
echo [1/5] Verificando Docker...
docker --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker no esta instalado o no esta en PATH
    echo Instala Docker Desktop: https://www.docker.com/products/docker-desktop/
    pause
    exit /b 1
)
echo     OK - Docker disponible

:: Verificar Docker Compose
docker compose version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Docker Compose no disponible (requiere Docker Desktop reciente)
    pause
    exit /b 1
)
echo     OK - Docker Compose disponible

:: Copiar .env si no existe
echo [2/5] Configurando variables de entorno...
if not exist .env (
    copy .env.local .env >nul
    echo     Creado .env desde .env.local
) else (
    echo     .env ya existe (usando existente)
)

:: Levantar PostgreSQL
echo [3/5] Levantando PostgreSQL...
docker compose -f docker-compose.local.yml up -d postgres

:: Esperar a que la BD este lista
echo [4/5] Esperando a que la base de datos este lista...
set MAX_WAIT=60
set WAITED=0
:WAIT_LOOP
docker compose -f docker-compose.local.yml exec -T postgres pg_isready -U sunshine_user -d sunshine_db >nul 2>&1
if %errorlevel% equ 0 (
    echo     OK - Base de datos lista
    goto DB_READY
)
if %WAITED% geq %MAX_WAIT% (
    echo ERROR: Timeout esperando base de datos (%MAX_WAIT% segundos)
    echo Revisa logs: docker compose -f docker-compose.local.yml logs postgres
    pause
    exit /b 1
)
timeout /t 2 /nobreak >nul
set /a WAITED+=2
goto WAIT_LOOP

:DB_READY

:: Verificar/Instalar dependencias Python
echo [5/5] Verificando entorno Python...
python -c "import fastapi, sqlalchemy, pydantic" >nul 2>&1
if %errorlevel% neq 0 (
    echo Instalando dependencias...
    pip install -r requirements.txt
    if %errorlevel% neq 0 (
        echo ERROR instalando dependencias
        pause
        exit /b 1
    )
) else (
    echo     Dependencias OK
)

:: Ejecutar seed inicial (opcional)
echo.
echo ============================================================
echo  Todo listo! Opciones:
echo ============================================================
echo  1. Ejecutar seed inicial (crea admin, catalogos, datos prueba)
echo  2. Iniciar API directamente
echo  3. Ver logs de PostgreSQL
echo  4. Abrir pgAdmin (requiere --profile tools)
echo.
set /p OPCION="Selecciona opcion (1-4, default=2): "

if "%OPCION%"=="" set OPCION=2
if "%OPCION%"=="1" (
    echo Ejecutando seed...
    python scripts/seed.py
    echo.
    echo Seed completado. Presiona Enter para iniciar API...
    pause
)
if "%OPCION%"=="3" (
    echo Mostrando logs (Ctrl+C para salir)...
    docker compose -f docker-compose.local.yml logs -f postgres
    goto END
)
if "%OPCION%"=="4" (
    echo Levantando pgAdmin...
    docker compose -f docker-compose.local.yml --profile tools up -d pgadmin
    echo pgAdmin: http://localhost:5050 (admin@sunshine.local / admin123)
    echo.
)

echo.
echo Iniciando API en http://localhost:8000
echo Docs: http://localhost:8000/docs
echo Health: http://localhost:8000/health
echo Prisma: http://localhost:3001/health/ready
echo.
echo Presiona Ctrl+C para detener
echo ============================================================

if not exist node_modules\.bin\prisma.cmd (
    echo Instalando dependencias del servicio Prisma...
    call npm ci
    if %errorlevel% neq 0 (
        echo ERROR instalando dependencias de Prisma
        pause
        exit /b 1
    )
)
start "Sunshine Prisma" /D "%~dp0" cmd /k npm run prisma:serve

python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000

:END