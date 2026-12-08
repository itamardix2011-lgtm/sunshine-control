# ============================================================
# SUNSHINE CONTROL - Dockerfile para Producción
# ============================================================
# Build: docker build -t sunshine-control .
# Run: docker run -d -p 8000:8000 --env-file .env sunshine-control
# ============================================================

FROM python:3.12-slim

# Metadata
LABEL maintainer="Sunshine Export S.A.C."
LABEL description="Sistema Integral de Control de Accesos y Operaciones Logísticas"
LABEL version="2.0.0"

# Variables de entorno
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Usuario no-root para seguridad
RUN groupadd -r sunshine && useradd -r -g sunshine sunshine

# Directorio de trabajo
WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copiar requirements primero (cache layer)
COPY requirements.txt .

# Instalar dependencias Python
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código de la aplicación
COPY . .

# Crear directorio de storage para fotos
RUN mkdir -p /app/storage/fotos && chown -R sunshine:sunshine /app/storage

# Cambiar a usuario no-root
USER sunshine

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Puerto
EXPOSE 8000

# Comando por defecto
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]