"""Drop unused telefono and email columns from visitantes.

Revision ID: 20261222_05
Revises: 20261127_04
"""
from alembic import op
import sqlalchemy as sa


revision = "20261222_05"
down_revision = "20261127_04"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table("visitantes"):
        return

    columns = {column["name"] for column in inspector.get_columns("visitantes")}
    if "telefono" in columns:
        op.drop_column("visitantes", "telefono")
    if "email" in columns:
        op.drop_column("visitantes", "email")


def downgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table("visitantes"):
        return

    columns = {column["name"] for column in inspector.get_columns("visitantes")}
    if "telefono" not in columns:
        op.add_column("visitantes", sa.Column("telefono", sa.String(length=20), nullable=True))
    if "email" not in columns:
        op.add_column("visitantes", sa.Column("email", sa.String(length=120), nullable=True))
