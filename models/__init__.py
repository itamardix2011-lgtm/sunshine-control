"""
Sunshine Export S.A.C. - Modelos SQLAlchemy 2.0
Generados automáticamente desde 001_schema.sql
"""

from models.base import Base, BaseModelMixin
from models.enums import (
    EstadoVisita,
    TipoMimeFoto,
    TipoPrecinto,
    TipoVehiculoNombre,
    CategoriaVehiculoNombre,
    TipoNaveNombre,
)
from models.catalogos import (
    TipoVehiculo,
    CategoriaVehiculo,
    Naviera,
    TipoNave,
)
from models.personas_vehiculos import (
    Chofer,
    Vehiculo,
)
from models.movimientos_vehiculo import (
    IngresoVehiculo,
    SalidaVehiculo,
    FotoIngresoVehiculo,
)
from models.contenedores import (
    Contenedor,
    IngresoContenedor,
    SalidaContenedor,
    Precinto,
    GuiaRemision,
)
from models.registro_contenedor import RegistroContenedor
from models.contenedor_carga import ContenedorCarga
from models.auditoria import AuditoriaLog
from models.usuarios import UsuarioSistema, TokenRecuperacion
from models.patio import (
    EstadoPatio,
    MotivoRetencion,
    TipoMovimientoPatio,
    EstadoPatioVehiculo,
    HistorialPatioVehiculo,
    EstadoPatioContenedor,
    HistorialPatioContenedor,
)

__all__ = [
    # Base
    "Base",
    "BaseModelMixin",
    # Enums
    "EstadoVisita",
    "TipoMimeFoto",
    "TipoPrecinto",
    "TipoVehiculoNombre",
    "CategoriaVehiculoNombre",
    "TipoNaveNombre",
    # Catálogos
    "TipoVehiculo",
    "CategoriaVehiculo",
    "Naviera",
    "TipoNave",
    # Personas y vehículos
    "Chofer",
    "Vehiculo",
    # Movimientos vehículo
    "IngresoVehiculo",
    "SalidaVehiculo",
    "FotoIngresoVehiculo",
    # Contenedores
    "Contenedor",
    "IngresoContenedor",
    "SalidaContenedor",
    "Precinto",
    "GuiaRemision",
    "RegistroContenedor",
    "ContenedorCarga",
    # Auditoría
    "AuditoriaLog",
    "UsuarioSistema",
    "TokenRecuperacion",
    # Patio/Estados
    "EstadoPatio",
    "MotivoRetencion",
    "TipoMovimientoPatio",
    "EstadoPatioVehiculo",
    "HistorialPatioVehiculo",
    "EstadoPatioContenedor",
    "HistorialPatioContenedor",
]
