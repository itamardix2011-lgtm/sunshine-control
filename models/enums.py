"""
Enumeraciones que mapean los CHECK constraints de la BD
"""
import enum


class EstadoVisita(str, enum.Enum):
    """Estado de una visita (ingreso)"""
    DENTRO = "DENTRO"
    SALIO = "SALIO"
    FUERA = "FUERA"  # Para contenedores/vehiculos fuera del patio


class TipoMimeFoto(str, enum.Enum):
    """Tipos MIME permitidos para fotos de ingreso"""
    JPEG = "image/jpeg"
    PNG = "image/png"
    WEBP = "image/webp"


class TipoPrecinto(str, enum.Enum):
    """Tipos de precinto permitidos"""
    SUNSHINE = "SUNSHINE"
    APHIS = "APHIS"
    SENASA = "SENASA"


# Valores semilla para catálogos (coinciden con INSERT iniciales)
class TipoVehiculoNombre(str, enum.Enum):
    CAMIONETA = "CAMIONETA"
    CAMION = "CAMION"
    TRACTOR = "TRACTOR"
    REMOLQUE = "REMOLQUE"
    AUTOMOVIL = "AUTOMOVIL"
    MOTOCICLETA = "MOTOCICLETA"
    OTRO = "OTRO"


class CategoriaVehiculoNombre(str, enum.Enum):
    PLANTA = "PLANTA"
    INTERNO = "INTERNO"
    EXTERNO = "EXTERNO"


class TipoNaveNombre(str, enum.Enum):
    CONTENEDOR = "CONTENEDOR"
    GRANELERO = "GRANELERO"
    TANQUE = "TANQUE"
    RO_RO = "RO-RO"
    MULTIPROPOSITO = "MULTIPROPOSITO"
    OTRO = "OTRO"
    PACK_EN_FRESCOS = "Pack en frescos"
    NAVE_DE_CONGELADOS = "Nave de congelados"