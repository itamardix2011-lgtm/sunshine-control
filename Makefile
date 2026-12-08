# SUNSHINE EXPORT - Makefile para comandos comunes
# Uso: make <comando>

.PHONY: help up down logs db-shell install verify test run migrate upgrade downgrade clean

# Por defecto muestra ayuda
help:
	@echo "🌞 SUNSHINE EXPORT - Comandos disponibles:"
	@echo ""
	@echo "  Docker:"
	@echo "    make up          - Levantar PostgreSQL + pgAdmin"
	@echo "    make down        - Bajar contenedores"
	@echo "    make logs        - Ver logs de PostgreSQL"
	@echo "    make db-shell    - Conectar a psql en el contenedor"
	@echo ""
	@echo "  Python:"
	@echo "    make install     - Instalar dependencias"
	@echo "    make verify      - Verificar modelos importan OK"
	@echo "    make test        - Ejecutar tests"
	@echo ""
	@echo "  Desarrollo:"
	@echo "    make run         - Ejecutar API (FastAPI + Uvicorn)"
	@echo "    make migrate     - Generar migración Alembic"
	@echo "    make upgrade     - Aplicar migraciones"
	@echo ""
	@echo "  Limpieza:"
	@echo "    make clean       - Limpiar volúmenes Docker + __pycache__"

# ============================================================
# DOCKER
# ============================================================

up:
	docker compose up -d
	@echo "✅ PostgreSQL en localhost:5433"
	@echo "✅ pgAdmin en http://localhost:5050"

down:
	docker compose down

logs:
	docker compose logs -f postgres

db-shell:
	docker compose exec postgres psql -U sunshine_user -d sunshine_db

# ============================================================
# PYTHON
# ============================================================

install:
	pip install -r requirements.txt

verify:
	python scripts/verify_models.py

test:
	python -m pytest -v --asyncio-mode=auto

# ============================================================
# DESARROLLO
# ============================================================

run:
	uvicorn main:app --reload --host 0.0.0.0 --port 8000

migrate:
	alembic revision --autogenerate -m "$(msg)"

upgrade:
	alembic upgrade head

downgrade:
	alembic downgrade -1

# ============================================================
# LIMPIEZA
# ============================================================

clean:
	docker compose down -v
	find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	find . -type f -name "*.pyc" -delete 2>/dev/null || true
	rm -rf .pytest_cache .coverage htmlcov 2>/dev/null || true
	@echo "🧹 Limpieza completa"