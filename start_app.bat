@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul

echo ============================================================
echo  SUNSHINE CONTROL - Inicio de la aplicacion
echo ============================================================

where docker >nul 2>&1 || (echo ERROR: Instala Docker Desktop y vuelve a intentarlo.& exit /b 1)
where python >nul 2>&1 || (echo ERROR: Instala Python 3.11 o superior.& exit /b 1)
python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)" >nul 2>&1 || (echo ERROR: Se requiere Python 3.11 o superior.& exit /b 1)
where node >nul 2>&1 || (echo ERROR: Instala Node.js 18 o superior.& exit /b 1)
where npm >nul 2>&1 || (echo ERROR: npm no esta disponible en PATH.& exit /b 1)

if not exist .env (
  if not exist .env.local (echo ERROR: No se encontro .env.local.& exit /b 1)
  copy .env.local .env >nul
  echo Se creo .env desde la configuracion local.
) else (
  echo Se conserva el archivo .env existente.
)

echo Iniciando PostgreSQL...
docker compose -f docker-compose.local.yml up -d postgres || exit /b 1
set MAX_WAIT=60
set WAITED=0
:WAIT_LOOP
docker compose -f docker-compose.local.yml exec -T postgres pg_isready -U sunshine_user -d sunshine_db >nul 2>&1
if %errorlevel% equ 0 goto DB_READY
if %WAITED% geq %MAX_WAIT% (echo ERROR: PostgreSQL no estuvo listo en %MAX_WAIT% segundos.& exit /b 1)
timeout /t 2 /nobreak >nul
set /a WAITED+=2
goto WAIT_LOOP

:DB_READY
python -c "import fastapi, sqlalchemy, pydantic, asyncpg" >nul 2>&1
if %errorlevel% neq 0 (
  echo Instalando dependencias de Python...
  python -m pip install -r requirements.txt || exit /b 1
)

if not exist sunshine-frontend\node_modules\vite\bin\vite.js (
  echo Instalando dependencias del frontend...
  pushd sunshine-frontend
  call npm ci || (popd & exit /b 1)
  popd
)

if not exist node_modules\.bin\prisma.cmd (
  echo Instalando dependencias del servicio Prisma...
  call npm ci || exit /b 1
)

echo Iniciando servicio Prisma, API y frontend en ventanas separadas...
start "Sunshine Prisma" /D "%~dp0" cmd /k npm run prisma:serve
start "Sunshine API" /D "%~dp0" cmd /k python -m uvicorn main:app --reload --host 127.0.0.1 --port 8000
start "Sunshine Frontend" /D "%~dp0sunshine-frontend" cmd /k npm run dev -- --host 127.0.0.1
echo.
echo  Interfaz: http://localhost:5173
echo  API:      http://localhost:8000
echo  API docs: http://localhost:8000/docs
echo  Prisma:   http://localhost:3001/health/ready
echo.
echo Crea tu primer usuario desde la pantalla de acceso.
echo Para detenerlos, cierra las ventanas de Prisma, API y frontend.
endlocal
