"""
Catálogos: tipos de vehículo, categorías, navieras, tipos de nave
"""
from sqlalchemy import String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from models.base import Base, BaseModelMixin
from models.enums import (
    TipoVehiculoNombre,
    CategoriaVehiculoNombre,
    TipoNaveNombre,
)


class TipoVehiculo(Base, BaseModelMixin):
    __tablename__ = "tipos_vehiculo"
    
    id_tipo_vehiculo: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[TipoVehiculoNombre] = mapped_column(
        String(40),
        unique=True,
        nullable=False,
        comment="Nombre del tipo: CAMIONETA, CAMION"
    )
    
    # Relaciones
    vehiculos: Mapped[list["Vehiculo"]] = relationship(back_populates="tipo_vehiculo", lazy="selectin")


class CategoriaVehiculo(Base, BaseModelMixin):
    __tablename__ = "categorias_vehiculo"
    
    id_categoria: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[CategoriaVehiculoNombre] = mapped_column(
        String(40),
        unique=True,
        nullable=False,
        comment="Categoría de acceso: PLANTA, INTERNO, EXTERNO"
    )
    
    # Relaciones
    vehiculos: Mapped[list["Vehiculo"]] = relationship(back_populates="categoria", lazy="selectin")


class Naviera(Base, BaseModelMixin):
    __tablename__ = "navieras"
    
    id_naviera: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[str] = mapped_column(
        String(120),
        unique=True,
        nullable=False,
        comment="Nombre de la naviera"
    )
    
    # Relaciones
    salidas_contenedor: Mapped[list["SalidaContenedor"]] = relationship(
        back_populates="naviera", lazy="selectin"
    )


class TipoNave(Base, BaseModelMixin):
    __tablename__ = "tipos_nave"
    
    id_tipo_nave: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    nombre: Mapped[TipoNaveNombre] = mapped_column(
        String(80),
        unique=True,
        nullable=False,
        comment="Tipo de nave: Pack en frescos, Nave de congelados"
    )
    
    # Relaciones
    salidas_contenedor: Mapped[list["SalidaContenedor"]] = relationship(
        back_populates="tipo_nave", lazy="selectin"
    )