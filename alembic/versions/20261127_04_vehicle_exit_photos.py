"""Associate optional vehicle photos with ingress and egress events.

Revision ID: 20261127_04
Revises: 20261127_03
"""
from alembic import op
import sqlalchemy as sa


revision = "20261127_04"
down_revision = "20261127_03"
branch_labels = None
depends_on = None


def upgrade() -> None:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table("fotos_ingreso_vehiculo"):
        return

    columns = {column["name"] for column in inspector.get_columns("fotos_ingreso_vehiculo")}
    if "id_salida" not in columns:
        op.add_column("fotos_ingreso_vehiculo", sa.Column("id_salida", sa.Integer(), nullable=True))
        op.create_foreign_key(
            "fk_fotos_ingreso_vehiculo_id_salida_salidas_vehiculo",
            "fotos_ingreso_vehiculo",
            "salidas_vehiculo",
            ["id_salida"],
            ["id_salida"],
            ondelete="SET NULL",
        )
    if "evento" not in columns:
        op.add_column(
            "fotos_ingreso_vehiculo",
            sa.Column("evento", sa.String(length=10), nullable=False, server_default="INGRESO"),
        )

    constraints = {constraint["name"] for constraint in sa.inspect(op.get_bind()).get_check_constraints("fotos_ingreso_vehiculo")}
    if "ck_fotos_ingreso_vehiculo_ck_foto_evento" not in constraints:
        op.execute("ALTER TABLE fotos_ingreso_vehiculo ADD CONSTRAINT ck_fotos_ingreso_vehiculo_ck_foto_evento CHECK (evento IN ('INGRESO', 'SALIDA'))")
    if "ck_fotos_ingreso_vehiculo_ck_foto_evento_salida" not in constraints:
        op.execute("ALTER TABLE fotos_ingreso_vehiculo ADD CONSTRAINT ck_fotos_ingreso_vehiculo_ck_foto_evento_salida CHECK ((evento = 'INGRESO' AND id_salida IS NULL) OR (evento = 'SALIDA' AND id_salida IS NOT NULL))")

    op.execute("""
        CREATE OR REPLACE FUNCTION fn_foto_solo_planta() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE
            v_categoria VARCHAR(40);
            v_observacion TEXT;
            v_salida_ingreso INTEGER;
        BEGIN
            SELECT cv.nombre, i.observacion_condicion INTO v_categoria, v_observacion
            FROM ingresos_vehiculo i
            JOIN vehiculos v ON v.id_vehiculo = i.id_vehiculo
            JOIN categorias_vehiculo cv ON cv.id_categoria = v.id_categoria
            WHERE i.id_ingreso = NEW.id_ingreso;

            IF v_categoria IS DISTINCT FROM 'PLANTA' THEN
                RAISE EXCEPTION 'Solo se pueden registrar fotos de vehículos de PLANTA (ingreso %)', NEW.id_ingreso;
            END IF;
            IF NEW.evento = 'INGRESO' AND (v_observacion IS NULL OR btrim(v_observacion) = '') THEN
                RAISE EXCEPTION 'La foto de ingreso requiere una observación de condición (ingreso %)', NEW.id_ingreso;
            END IF;
            IF NEW.evento = 'SALIDA' THEN
                SELECT id_ingreso INTO v_salida_ingreso FROM salidas_vehiculo WHERE id_salida = NEW.id_salida;
                IF v_salida_ingreso IS DISTINCT FROM NEW.id_ingreso THEN
                    RAISE EXCEPTION 'La salida no corresponde al ingreso %', NEW.id_ingreso;
                END IF;
            END IF;
            RETURN NEW;
        END;
        $$;
        DROP TRIGGER IF EXISTS tr_foto_solo_planta ON fotos_ingreso_vehiculo;
        CREATE TRIGGER tr_foto_solo_planta
        BEFORE INSERT OR UPDATE OF id_ingreso, id_salida, evento ON fotos_ingreso_vehiculo
        FOR EACH ROW EXECUTE FUNCTION fn_foto_solo_planta();
    """)


def downgrade() -> None:
    op.execute("""
        CREATE OR REPLACE FUNCTION fn_foto_solo_planta() RETURNS trigger
        LANGUAGE plpgsql AS $$
        DECLARE v_categoria VARCHAR(40); v_observacion TEXT;
        BEGIN
            SELECT cv.nombre, i.observacion_condicion INTO v_categoria, v_observacion
            FROM ingresos_vehiculo i
            JOIN vehiculos v ON v.id_vehiculo = i.id_vehiculo
            JOIN categorias_vehiculo cv ON cv.id_categoria = v.id_categoria
            WHERE i.id_ingreso = NEW.id_ingreso;
            IF v_categoria IS DISTINCT FROM 'PLANTA' THEN
                RAISE EXCEPTION 'Solo se pueden registrar fotos de vehículos de PLANTA (ingreso %)', NEW.id_ingreso;
            END IF;
            IF v_observacion IS NULL OR btrim(v_observacion) = '' THEN
                RAISE EXCEPTION 'La foto solo se registra cuando el ingreso tiene observación (ingreso %)', NEW.id_ingreso;
            END IF;
            RETURN NEW;
        END;
        $$;
        DROP TRIGGER IF EXISTS tr_foto_solo_planta ON fotos_ingreso_vehiculo;
        CREATE TRIGGER tr_foto_solo_planta
        BEFORE INSERT OR UPDATE OF id_ingreso ON fotos_ingreso_vehiculo
        FOR EACH ROW EXECUTE FUNCTION fn_foto_solo_planta();
    """)
    op.drop_constraint("ck_fotos_ingreso_vehiculo_ck_foto_evento_salida", "fotos_ingreso_vehiculo", type_="check")
    op.drop_constraint("ck_fotos_ingreso_vehiculo_ck_foto_evento", "fotos_ingreso_vehiculo", type_="check")
    op.drop_constraint("fk_fotos_ingreso_vehiculo_id_salida_salidas_vehiculo", "fotos_ingreso_vehiculo", type_="foreignkey")
    op.drop_column("fotos_ingreso_vehiculo", "evento")
    op.drop_column("fotos_ingreso_vehiculo", "id_salida")
