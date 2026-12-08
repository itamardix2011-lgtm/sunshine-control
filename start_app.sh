#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

PYTHON_BIN="${PYTHON_BIN:-python3}"
command -v docker >/dev/null || { echo "Docker y Docker Compose son necesarios."; exit 1; }
command -v "$PYTHON_BIN" >/dev/null || { echo "Instala Python 3.11 o superior."; exit 1; }
"$PYTHON_BIN" -c 'import sys; raise SystemExit(0 if sys.version_info >= (3, 11) else 1)' || { echo "Se requiere Python 3.11 o superior."; exit 1; }
command -v node >/dev/null || { echo "Instala Node.js 18 o superior."; exit 1; }
command -v npm >/dev/null || { echo "npm no está disponible en PATH."; exit 1; }

if [[ ! -f .env ]]; then
  [[ -f .env.local ]] || { echo "No se encontró .env.local."; exit 1; }
  cp .env.local .env
  echo "Se creó .env desde la configuración local."
else
  echo "Se conserva el archivo .env existente."
fi

echo "Iniciando PostgreSQL..."
docker compose -f docker-compose.local.yml up -d postgres
ready=false
for _ in {1..30}; do
  if docker compose -f docker-compose.local.yml exec -T postgres pg_isready -U sunshine_user -d sunshine_db >/dev/null 2>&1; then
    ready=true
    break
  fi
  sleep 2
done
[[ "$ready" == true ]] || { echo "PostgreSQL no estuvo listo en 60 segundos."; exit 1; }

if ! "$PYTHON_BIN" -c "import fastapi, sqlalchemy, pydantic, asyncpg" >/dev/null 2>&1; then
  echo "Instalando dependencias de Python..."
  "$PYTHON_BIN" -m pip install -r requirements.txt
fi
if [[ ! -f sunshine-frontend/node_modules/vite/bin/vite.js ]]; then
  echo "Instalando dependencias del frontend..."
  (cd sunshine-frontend && npm ci)
fi
if [[ ! -x node_modules/.bin/prisma ]]; then
  echo "Instalando dependencias del servicio Prisma..."
  npm ci
fi
npm run prisma:generate

echo "Interfaz: http://localhost:5173"
echo "API:      http://localhost:8000"
echo "API docs: http://localhost:8000/docs"
echo "Prisma:   http://localhost:3001/health/ready"
echo "Crea tu primer usuario desde la pantalla de acceso. Pulsa Ctrl+C para detener los servicios."

"$PYTHON_BIN" -m uvicorn main:app --reload --host 127.0.0.1 --port 8000 &
API_PID=$!
(cd sunshine-frontend && npm run dev -- --host 127.0.0.1) &
FRONTEND_PID=$!
node src/prisma-server.js &
PRISMA_PID=$!
stop_services() {
  kill "$API_PID" "$FRONTEND_PID" "$PRISMA_PID" 2>/dev/null || true
}
trap stop_services EXIT INT TERM
wait
