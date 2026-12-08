"""Allow imported historical movements without a container code.

Revision ID: 20261127_03
Revises: 20261127_02
"""
from alembic import op
import sqlalchemy as sa


revision = "20261127_03"
down_revision = "20261127_02"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if inspector.has_table("registros_contenedores"):
        columns = {column["name"]: column for column in inspector.get_columns("registros_contenedores")}
        if "codigo_contenedor" in columns and not columns["codigo_contenedor"]["nullable"]:
            op.alter_column(
                "registros_contenedores",
                "codigo_contenedor",
                existing_type=sa.String(length=30),
                nullable=True,
            )


def downgrade() -> None:
    # This intentionally fails if any imported movement still lacks a code;
    # callers must resolve those records before restoring the NOT NULL rule.
    op.alter_column(
        "registros_contenedores",
        "codigo_contenedor",
        existing_type=sa.String(length=30),
        nullable=False,
    )
