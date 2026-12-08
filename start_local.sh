#!/bin/bash
# ============================================================
# SUNSHINE CONTROL - Inicio Local (Linux/Mac)
# ============================================================

set -e

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

log_info() { echo -e "${GREEN}[INFO]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

echo "============================================================"
echo "  SUNSHINE CONTROL - Inicio Local (Linux/Mac)"
echo "============================================================"

# 1. Verificar Docker
log_info "[1/5] Verificando Docker..."
if ! command -v docker &> /dev/null; then
    log_error "Docker no está instalado"
    echo "Instala Docker: https://docs.docker.com/get-docker/"
    exit 1
fi
if ! docker compose version &> /dev/null; then
    log_error "Docker Compose no disponible (requiere Docker Desktop o plugin compose)"
    exit 1
fi
log_info "    Docker y Compose disponibles"

# 2. Configurar .env
log_info "[2/5] Configurando variables de entorno..."
if [ ! -f .env ]; then
    cp .env.local .env
    log_info "    Creado .env desde .env.local"
else
    log_info "    .env ya existe"
fi

# 3. Levantar PostgreSQL
log_info "[3/5] Levantando PostgreSQL..."
docker compose -f docker-compose.local.yml up -d postgres

# 4. Esperar BD
log_info "[4/5] Esperando base de datos..."
MAX_WAIT=60
WAITED=0
while [ $WAITED -lt $MAX_WAIT ]; do
    if docker compose -f docker-compose.local.yml exec -T postgres pg_isready -U sunshine_user -d sunshine_db >/dev/null 2>&1; then
        log_info "    Base de datos lista"
        break
    fi
    sleep 2
    WAITED=$((WAITED + 2))
done

if [ $WAITED -ge $MAX_WAIT ]; then
    log_error "Timeout esperando base de datos ($MAX_WAIT segundos)"
    echo "Revisa logs: docker compose -f docker-compose.local.yml logs postgres"
    exit 1
fi

# 5. Verificar Python
log_info "[5/5] Verificando entorno Python..."
if ! python3 -c "import fastapi, sqlalchemy, pydantic" 2>/dev/null; then
    log_warn "Instalando dependencias..."
    pip install -r requirements.txt
else
    log_info "    Dependencias OK"
fi

echo ""
echo "============================================================"
echo "  Todo listo! Opciones:"
echo "============================================================"
echo "  1. Ejecutar seed inicial (crea admin, catálogos, datos prueba)"
echo "  2. Iniciar API directamente"
echo "  3. Ver logs de PostgreSQL"
echo "  4. Levantar pgAdmin"
echo ""
read -p "Selecciona opción (1-4, default=2): " OPCION
OPCION=${OPCION:-2}

if [ "$OPCION" = "1" ]; then
    log_info "Ejecutando seed..."
    python scripts/seed.py
    echo ""
    read -p "Seed completado. Presiona Enter para iniciar API..."
fi

if [ "$OPCION" = "3" ]; then
    log_info "Mostrando logs (Ctrl+C para salir)..."
    docker compose -f docker-compose.local.yml logs -f postgres
    exit 0
fi

if [ "$OPCION" = "4" ]; then
    log_info "Levantando pgAdmin..."
    docker compose -f docker-compose.local.yml --profile tools up -d pgadmin
    echo "pgAdmin: http://localhost:5050 (admin@sunshine.local / admin123)"
    echo ""
fi

if [[ ! -x node_modules/.bin/prisma ]]; then
    log_info "Instalando dependencias del servicio Prisma..."
    npm ci
fi
npm run prisma:generate
node src/prisma-server.js &
PRISMA_PID=$!
trap 'kill "$PRISMA_PID" 2>/dev/null || true' EXIT INT TERM

echo ""
log_info "Iniciando API en http://localhost:8000"
echo "  Docs: http://localhost:8000/docs"
echo "  Health: http://localhost:8000/health"
echo "Prisma: http://localhost:3001/health/ready"
echo ""
echo "Presiona Ctrl+C para detener"
echo "============================================================"

python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000