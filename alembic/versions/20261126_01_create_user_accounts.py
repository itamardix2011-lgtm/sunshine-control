"""Create independent user accounts and password reset tokens.

Revision ID: 20261126_01
Revises:
Create Date: 2026-11-26
"""
from alembic import op
import sqlalchemy as sa


revision = "20261126_01"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "usuarios",
        sa.Column("id_usuario", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("username", sa.String(length=50), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("nombre_completo", sa.String(length=160), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("rol", sa.String(length=20), nullable=False, server_default="vigilancia"),
        sa.Column("activo", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("rol IN ('operador', 'vigilancia')", name="ck_usuarios_rol"),
        sa.UniqueConstraint("username", name="uq_usuarios_username"),
        sa.UniqueConstraint("email", name="uq_usuarios_email"),
    )
    op.create_table(
        "tokens_recuperacion",
        sa.Column("id_token", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("id_usuario", sa.BigInteger(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("expira_en", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usado_en", sa.DateTime(timezone=True), nullable=True),
        sa.Column("creado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("actualizado_en", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.ForeignKeyConstraint(["id_usuario"], ["usuarios.id_usuario"], ondelete="CASCADE"),
        sa.UniqueConstraint("token_hash", name="uq_tokens_recuperacion_token_hash"),
    )
    op.create_index(
        "ix_tokens_recuperacion_usuario_expira",
        "tokens_recuperacion",
        ["id_usuario", "expira_en"],
    )


def downgrade() -> None:
    op.drop_index("ix_tokens_recuperacion_usuario_expira", table_name="tokens_recuperacion")
    op.drop_table("tokens_recuperacion")
    op.drop_table("usuarios")
