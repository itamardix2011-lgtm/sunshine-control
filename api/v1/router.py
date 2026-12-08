"""
Router principal API v1 - Agrupa todos los endpoints
"""
from fastapi import APIRouter

from api.v1.endpoints import (
    auth,
    catalogos,
    choferes,
    vehiculos,
    ingresos_vehiculo,
    salidas_vehiculo,
    fotos,
    contenedores,
    registros_contenedores,
    contenedores_carga,
    ingresos_contenedor,
    salidas_contenedor,
    precintos,
    guias_remision,
    reportes,
    salud,
    auditoria,
    patio,
    visitantes,
    web_dashboard,
    asistente,
    unidades_transporte,
)

api_router = APIRouter()

# Autenticación
api_router.include_router(
    auth.router,
    prefix="/auth",
    tags=["🔐 Autenticación"]
)

# Catálogos
api_router.include_router(
    catalogos.router,
    prefix="/catalogos",
    tags=["📋 Catálogos"]
)

# Choferes
api_router.include_router(
    choferes.router,
    prefix="/choferes",
    tags=["👥 Choferes"]
)

# Vehículos
api_router.include_router(
    vehiculos.router,
    prefix="/vehiculos",
    tags=["🚗 Vehículos"]
)

# Ingresos Vehículo
api_router.include_router(
    ingresos_vehiculo.router,
    prefix="/ingresos/vehiculo",
    tags=["🚗 Ingresos Vehículo"]
)

# Salidas Vehículo
api_router.include_router(
    salidas_vehiculo.router,
    prefix="/salidas/vehiculo",
    tags=["🚗 Salidas Vehículo"]
)

# Fotos
api_router.include_router(
    fotos.router,
    prefix="/fotos",
    tags=["📸 Fotos"]
)

# Contenedores
api_router.include_router(
    contenedores.router,
    prefix="/contenedores",
    tags=["📦 Contenedores"]
)

# Formulario operativo de registro (fecha, transporte, guías, precintos y estado)
api_router.include_router(
    registros_contenedores.router,
    prefix="/registros-contenedores",
    tags=["📦 Registro operativo de contenedores"]
)
api_router.include_router(
    contenedores_carga.router,
    prefix="/contenedores-carga",
    tags=["📦 Catálogo de contenedores de carga"]
)

# Ingresos Contenedor
api_router.include_router(
    ingresos_contenedor.router,
    prefix="/ingresos/contenedor",
    tags=["📦 Ingresos Contenedor"]
)

# Salidas Contenedor
api_router.include_router(
    salidas_contenedor.router,
    prefix="/salidas/contenedor",
    tags=["📦 Salidas Contenedor"]
)

# Precintos
api_router.include_router(
    precintos.router,
    prefix="/precintos",
    tags=["🔒 Precintos"]
)

# Guías de Remisión
api_router.include_router(
    guias_remision.router,
    prefix="/guias",
    tags=["📄 Guías de Remisión"]
)

# Reportes
api_router.include_router(
    reportes.router,
    prefix="/reportes",
    tags=["📊 Reportes"]
)

# Salud del sistema
api_router.include_router(
    salud.router,
    prefix="/salud",
    tags=["🏥 Salud"]
)

# Auditoría
api_router.include_router(
    auditoria.router,
    prefix="/auditoria",
    tags=["📋 Auditoría"]
)

# Patio/Estados Operacionales
api_router.include_router(
    patio.router,
    prefix="/patio",
    tags=["🏗️ Patio/Estados"]
)

# Visitantes
api_router.include_router(
    visitantes.router,
    prefix="/visitantes",
    tags=["👤 Visitantes"]
)

# Web Dashboard (SSR)
api_router.include_router(
    web_dashboard.router,
    prefix="/dashboard",
    tags=["🌐 Web Dashboard"]
)

# Help assistant
api_router.include_router(
    asistente.router,
    prefix="/asistente",
    tags=["🤖 Asistente de ayuda"]
)

# Unidades de Transporte
api_router.include_router(
    unidades_transporte.router,
    prefix="/unidades-transporte",
    tags=["🚛 Unidades de Transporte"]
)
