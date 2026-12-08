"""
Schemas Pydantic v2 para validación de API (request/response)
"""
from schemas.catalogos import (
    TipoVehiculoCreate,
    TipoVehiculoRead,
    CategoriaVehiculoCreate,
    CategoriaVehiculoRead,
    NavieraCreate,
    NavieraRead,
    TipoNaveCreate,
    TipoNaveRead,
)
from schemas.personas_vehiculos import (
    ChoferCreate,
    ChoferRead,
    ChoferUpdate,
    VehiculoCreate,
    VehiculoRead,
    VehiculoUpdate,
)
from schemas.movimientos_vehiculo import (
    IngresoVehiculoCreate,
    IngresoVehiculoRead,
    SalidaVehiculoCreate,
    SalidaVehiculoRead,
    FotoIngresoCreate,
    FotoIngresoRead,
)
from schemas.contenedores import (
    ContenedorCreate,
    ContenedorRead,
    IngresoContenedorCreate,
    IngresoContenedorRead,
    SalidaContenedorCreate,
    SalidaContenedorRead,
    PrecintoCreate,
    PrecintoRead,
    GuiaRemisionCreate,
    GuiaRemisionRead,
)
from schemas.auditoria import (
    AuditoriaLogRead,
    AuditoriaLogCreate,
    AuditoriaLogFilter,
    AuditoriaEstadisticas,
)
from schemas.patio import (
    EstadoPatioVehiculoRead, EstadoPatioVehiculoCreate, EstadoPatioVehiculoUpdate,
    HistorialPatioVehiculoRead,
    EstadoPatioContenedorRead, EstadoPatioContenedorCreate, EstadoPatioContenedorUpdate,
    HistorialPatioContenedorRead,
    CambioEstadoRapido, DashboardPatio, MovimientoPatioReciente, FiltroPatio,
)
from schemas.visitantes import (
    VisitanteCreate, VisitanteRead, VisitanteUpdate, VisitanteReadSimple,
    VisitaCreate, VisitaCreateRapida, VisitaIngresoRapido, VisitaSalidaRapida,
    VisitaUpdate, VisitaRead, VisitaReadSimple,
    AutorizacionVisitaCreate, AutorizacionVisitaUpdate, AutorizacionVisitaRead,
    PorteriaDashboard, AlertaPorteria, BusquedaVisitanteRapida,
    DocumentoOCRResponse,
)

__all__ = [
    # Catálogos
    "TipoVehiculoCreate",
    "TipoVehiculoRead",
    "CategoriaVehiculoCreate",
    "CategoriaVehiculoRead",
    "NavieraCreate",
    "NavieraRead",
    "TipoNaveCreate",
    "TipoNaveRead",
    # Personas y vehículos
    "ChoferCreate",
    "ChoferRead",
    "ChoferUpdate",
    "VehiculoCreate",
    "VehiculoRead",
    "VehiculoUpdate",
    # Movimientos vehículo
    "IngresoVehiculoCreate",
    "IngresoVehiculoRead",
    "SalidaVehiculoCreate",
    "SalidaVehiculoRead",
    "FotoIngresoCreate",
    "FotoIngresoRead",
    # Contenedores
    "ContenedorCreate",
    "ContenedorRead",
    "IngresoContenedorCreate",
    "IngresoContenedorRead",
    "SalidaContenedorCreate",
    "SalidaContenedorRead",
    "PrecintoCreate",
    "PrecintoRead",
    "GuiaRemisionCreate",
    "GuiaRemisionRead",
    # Auditoría
    "AuditoriaLogRead",
    "AuditoriaLogCreate",
    "AuditoriaLogFilter",
    "AuditoriaEstadisticas",
    # Patio
    "EstadoPatioVehiculoRead",
    "EstadoPatioVehiculoCreate",
    "EstadoPatioVehiculoUpdate",
    "HistorialPatioVehiculoRead",
    "EstadoPatioContenedorRead",
    "EstadoPatioContenedorCreate",
    "EstadoPatioContenedorUpdate",
    "HistorialPatioContenedorRead",
    "CambioEstadoRapido",
    "DashboardPatio",
    "MovimientoPatioReciente",
    "FiltroPatio",
    # Visitantes
    "VisitanteCreate",
    "VisitanteRead",
    "VisitanteUpdate",
    "VisitanteReadSimple",
    "VisitaCreate",
    "VisitaCreateRapida",
    "VisitaIngresoRapido",
    "VisitaSalidaRapida",
    "VisitaUpdate",
    "VisitaRead",
    "VisitaReadSimple",
    "AutorizacionVisitaCreate",
    "AutorizacionVisitaUpdate",
    "AutorizacionVisitaRead",
    "PorteriaDashboard",
    "AlertaPorteria",
    "BusquedaVisitanteRapida",
    "DocumentoOCRResponse",
]