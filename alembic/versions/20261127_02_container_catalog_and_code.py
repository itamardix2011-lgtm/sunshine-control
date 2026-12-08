"""Add a container code catalog and link each movement to a code.

Revision ID: 20261127_02
Revises: 20261126_01
"""
from alembic import op
import sqlalchemy as sa


revision = "20261127_02"
down_revision = "20261126_01"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if not sa.inspect(bind).has_table("registros_contenedores"):
        op.create_table(
            "registros_contenedores",
            sa.Column("id_registro", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("id_contenedor", sa.Integer(), sa.ForeignKey("contenedores.id_contenedor", ondelete="SET NULL"), nullable=True),
            sa.Column("id_chofer", sa.Integer(), sa.ForeignKey("choferes.id_chofer", ondelete="SET NULL"), nullable=True),
            sa.Column("fecha", sa.Date(), nullable=False),
            sa.Column("codigo_contenedor", sa.String(length=30), nullable=False),
            sa.Column("hora_ingreso", sa.Time(), nullable=True),
            sa.Column("hora_salida", sa.Time(), nullable=True),
            sa.Column("motivo", sa.String(length=255), nullable=True),
            sa.Column("conductor", sa.String(length=240), nullable=True),
            sa.Column("brevete", sa.String(length=40), nullable=True),
            sa.Column("placa_tracto", sa.String(length=15), nullable=True),
            sa.Column("placa_carreta", sa.String(length=15), nullable=True),
            sa.Column("marca", sa.String(length=80), nullable=True),
            sa.Column("empresa_transportista", sa.String(length=160), nullable=True),
            sa.Column("guia_transportista", sa.String(length=40), nullable=True),
            sa.Column("guia_sunshine", sa.String(length=40), nullable=True),
            sa.Column("nave", sa.String(length=120), nullable=True),
            sa.Column("precinto_sunshine", sa.String(length=80), nullable=True),
            sa.Column("precinto_senasa", sa.String(length=80), nullable=True),
            sa.Column("precinto_aphis", sa.String(length=80), nullable=True),
            sa.Column("contenido", sa.String(length=120), nullable=True),
            sa.Column("destino", sa.String(length=160), nullable=True),
            sa.Column("observacion", sa.Text(), nullable=True),
            sa.Column("estado", sa.String(length=12), nullable=False, server_default="PATIO"),
            sa.Column("nota_estado", sa.String(length=500), nullable=True),
            sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
            sa.CheckConstraint("estado IN ('PATIO', 'DESPACHADO', 'RETENIDO')", name="estado_registro_contenedor"),
        )
        op.create_index("ix_registros_contenedores_fecha", "registros_contenedores", ["fecha"])
        op.create_index("ix_registros_contenedores_estado_fecha", "registros_contenedores", ["estado", "fecha"])
        op.create_index("ix_registros_contenedores_placa_tracto", "registros_contenedores", ["placa_tracto"])
        op.create_index("ix_registros_contenedores_placa_carreta", "registros_contenedores", ["placa_carreta"])

    op.create_table(
        "contenedores_carga",
        sa.Column("id_contenedor_carga", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("codigo", sa.String(length=30), nullable=False),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("codigo", name="uq_contenedores_carga_codigo"),
    )
    op.create_index("ix_contenedores_carga_codigo", "contenedores_carga", ["codigo"])
    existing_columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("registros_contenedores")}
    if "codigo_contenedor" not in existing_columns:
        op.add_column("registros_contenedores", sa.Column("codigo_contenedor", sa.String(length=30), nullable=True))
    op.execute(sa.text("""
        INSERT INTO contenedores_carga (codigo)
        SELECT COALESCE(codigo_contenedor, 'LEGACY-' || id_registro::text)
        FROM registros_contenedores
        ON CONFLICT (codigo) DO NOTHING
    """))
    op.execute(sa.text("""
        UPDATE registros_contenedores
        SET codigo_contenedor = COALESCE(codigo_contenedor, 'LEGACY-' || id_registro::text)
        WHERE codigo_contenedor IS NULL
    """))
    op.alter_column("registros_contenedores", "codigo_contenedor", nullable=False)
    op.create_index("ix_registros_contenedores_codigo", "registros_contenedores", ["codigo_contenedor"])


def downgrade() -> None:
    op.drop_index("ix_registros_contenedores_codigo", table_name="registros_contenedores")
    op.drop_column("registros_contenedores", "codigo_contenedor")
    op.drop_index("ix_contenedores_carga_codigo", table_name="contenedores_carga")
    op.drop_table("contenedores_carga")
