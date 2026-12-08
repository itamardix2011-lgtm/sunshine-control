"""
Personas y Vehículos: choferes, vehículos
"""
from sqlalchemy import String, ForeignKey, UniqueConstraint, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, BaseModelMixin
from models.enums import EstadoVisita
from models.catalogos import TipoVehiculo, CategoriaVehiculo


class Chofer(Base, BaseModelMixin):
    __tablename__ = "choferes"
    
    id_chofer: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    brevete: Mapped[str] = mapped_column(
        String(40),
        unique=True,
        nullable=False,
        comment="Número de brevete (licencia)"
    )
    nombres: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
        comment="Nombres del chofer"
    )
    apellidos: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
        comment="Apellidos del chofer"
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="",
        comment="Hash bcrypt de la contraseña"
    )
    activo: Mapped[bool] = mapped_column(
        nullable=False,
        default=True,
        comment="Si el chofer puede acceder al sistema"
    )
    
    # Relaciones
    ingresos_vehiculo: Mapped[list["IngresoVehiculo"]] = relationship(
        back_populates="chofer", lazy="selectin", foreign_keys="IngresoVehiculo.id_chofer"
    )
    salidas_vehiculo: Mapped[list["SalidaVehiculo"]] = relationship(
        back_populates="chofer", lazy="selectin"
    )
    ingresos_contenedor: Mapped[list["IngresoContenedor"]] = relationship(
        back_populates="chofer", lazy="selectin"
    )
    
    @property
    def nombre_completo(self) -> str:
        return f"{self.nombres} {self.apellidos}"
    
    def __repr__(self) -> str:
        return f"<Chofer(id={self.id_chofer}, brevete={self.brevete}, nombre={self.nombre_completo})>"


class Vehiculo(Base, BaseModelMixin):
    __tablename__ = "vehiculos"
    
    id_vehiculo: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    id_tipo_vehiculo: Mapped[int] = mapped_column(
        ForeignKey("tipos_vehiculo.id_tipo_vehiculo", ondelete="RESTRICT"),
        nullable=False
    )
    id_categoria: Mapped[int] = mapped_column(
        ForeignKey("categorias_vehiculo.id_categoria", ondelete="RESTRICT"),
        nullable=False
    )
    placa: Mapped[str] = mapped_column(
        String(15),
        unique=True,
        nullable=False,
        comment="Placa en mayúsculas sin espacios"
    )
    marca: Mapped[str] = mapped_column(String(80), nullable=False)
    modelo: Mapped[str] = mapped_column(String(80), nullable=False)
    
    # Relaciones
    tipo_vehiculo: Mapped[TipoVehiculo] = relationship(back_populates="vehiculos", lazy="selectin")
    categoria: Mapped[CategoriaVehiculo] = relationship(back_populates="vehiculos", lazy="selectin")
    ingresos: Mapped[list["IngresoVehiculo"]] = relationship(
        back_populates="vehiculo", lazy="selectin"
    )
    
    # Índices compuestos definidos en tabla
    __table_args__ = (
        Index("ix_vehiculos_tipo_categoria", "id_tipo_vehiculo", "id_categoria"),
    )
    
    @property
    def es_planta(self) -> bool:
        return self.categoria.nombre == CategoriaVehiculoNombre.PLANTA
    
    def __repr__(self) -> str:
        return f"<Vehiculo(id={self.id_vehiculo}, placa={self.placa}, tipo={self.tipo_vehiculo.nombre.value}, cat={self.categoria.nombre.value})>"


# Importación tardía para evitar circular
from models.movimientos_vehiculo import IngresoVehiculo, SalidaVehiculo  # noqa: E402
from models.contenedores import IngresoContenedor  # noqa: E402