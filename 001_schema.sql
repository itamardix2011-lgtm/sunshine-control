-- SUNSHINE EXPORT S.A.C. — esquema PostgreSQL v2
-- Requiere PostgreSQL 15+ (incluye vistas con security_invoker).
-- Ejecutar una sola vez sobre una base de datos vacía.

BEGIN;

-- =========================================================
-- CATÁLOGOS
-- =========================================================

CREATE TABLE tipos_vehiculo (
    id_tipo_vehiculo BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(40) NOT NULL UNIQUE,
    CONSTRAINT ck_tipo_vehiculo_nombre CHECK (btrim(nombre) <> '')
);

-- Categoría de acceso del vehículo: PLANTA, INTERNO o EXTERNO.
CREATE TABLE categorias_vehiculo (
    id_categoria BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(40) NOT NULL UNIQUE,
    CONSTRAINT ck_categoria_vehiculo_nombre CHECK (btrim(nombre) <> '')
);

CREATE TABLE navieras (
    id_naviera BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL UNIQUE,
    CONSTRAINT ck_naviera_nombre CHECK (btrim(nombre) <> '')
);

CREATE TABLE tipos_nave (
    id_tipo_nave BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nombre VARCHAR(80) NOT NULL UNIQUE,
    CONSTRAINT ck_tipo_nave_nombre CHECK (btrim(nombre) <> '')
);

-- =========================================================
-- PERSONAS Y VEHÍCULOS
-- =========================================================

CREATE TABLE choferes (
    id_chofer BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    brevete VARCHAR(40) NOT NULL UNIQUE,
    nombres VARCHAR(120) NOT NULL,
    apellidos VARCHAR(120) NOT NULL,
    password_hash VARCHAR(255) NOT NULL DEFAULT '',
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT ck_chofer_brevete CHECK (btrim(brevete) <> ''),
    CONSTRAINT ck_chofer_nombres CHECK (btrim(nombres) <> ''),
    CONSTRAINT ck_chofer_apellidos CHECK (btrim(apellidos) <> '')
);

-- Cuentas de acceso independientes de las personas registradas como choferes.
CREATE TABLE usuarios (
    id_usuario BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    username VARCHAR(50) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    nombre_completo VARCHAR(160) NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    rol VARCHAR(20) NOT NULL DEFAULT 'vigilancia',
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT ck_usuarios_username CHECK (btrim(username) <> ''),
    CONSTRAINT ck_usuarios_email CHECK (btrim(email) <> ''),
    CONSTRAINT ck_usuarios_nombre CHECK (btrim(nombre_completo) <> ''),
    CONSTRAINT ck_usuarios_rol CHECK (rol IN ('operador', 'vigilancia'))
);

CREATE TABLE tokens_recuperacion (
    id_token BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_usuario BIGINT NOT NULL REFERENCES usuarios(id_usuario) ON DELETE CASCADE,
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    expira_en TIMESTAMPTZ NOT NULL,
    usado_en TIMESTAMPTZ,
    creado_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    actualizado_en TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ix_tokens_recuperacion_usuario_expira
    ON tokens_recuperacion(id_usuario, expira_en);

-- Camionetas y camiones en una sola tabla; el tipo se indica con id_tipo_vehiculo.
CREATE TABLE vehiculos (
    id_vehiculo BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_tipo_vehiculo BIGINT NOT NULL REFERENCES tipos_vehiculo(id_tipo_vehiculo) ON DELETE RESTRICT,
    id_categoria BIGINT NOT NULL REFERENCES categorias_vehiculo(id_categoria) ON DELETE RESTRICT,
    placa VARCHAR(15) NOT NULL UNIQUE,
    marca VARCHAR(80) NOT NULL,
    modelo VARCHAR(80) NOT NULL,
    CONSTRAINT ck_vehiculo_placa CHECK (placa = upper(btrim(placa)) AND placa <> ''),
    CONSTRAINT ck_vehiculo_marca CHECK (btrim(marca) <> ''),
    CONSTRAINT ck_vehiculo_modelo CHECK (btrim(modelo) <> '')
);

-- =========================================================
-- VEHÍCULOS: INGRESO Y SALIDA
-- =========================================================

CREATE TABLE ingresos_vehiculo (
    id_ingreso BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_vehiculo BIGINT NOT NULL REFERENCES vehiculos(id_vehiculo) ON DELETE RESTRICT,
    id_chofer BIGINT NOT NULL REFERENCES choferes(id_chofer) ON DELETE RESTRICT,
    ingresado_en TIMESTAMPTZ NOT NULL,
    procedencia VARCHAR(160) NOT NULL,
    observacion_condicion TEXT,
    estado VARCHAR(10) NOT NULL DEFAULT 'DENTRO',
    CONSTRAINT ck_ingreso_vehiculo_estado CHECK (estado IN ('DENTRO', 'SALIO')),
    CONSTRAINT ck_ingreso_vehiculo_procedencia CHECK (btrim(procedencia) <> '')
);

CREATE TABLE salidas_vehiculo (
    id_salida BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_ingreso BIGINT NOT NULL UNIQUE REFERENCES ingresos_vehiculo(id_ingreso) ON DELETE RESTRICT,
    id_chofer BIGINT NOT NULL REFERENCES choferes(id_chofer) ON DELETE RESTRICT,
    salido_en TIMESTAMPTZ NOT NULL,
    destino VARCHAR(160) NOT NULL,
    observacion TEXT,
    CONSTRAINT ck_salida_vehiculo_destino CHECK (btrim(destino) <> '')
);

-- =========================================================
-- FOTOGRAFÍAS DE INGRESO (solo vehículos de PLANTA)
-- El archivo se guarda en almacenamiento (disco, S3 u otro); aquí solo su ruta y metadatos.
-- =========================================================

CREATE TABLE fotos_ingreso_vehiculo (
    id_foto BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_ingreso BIGINT NOT NULL REFERENCES ingresos_vehiculo(id_ingreso) ON DELETE RESTRICT,
    ruta_archivo VARCHAR(255) NOT NULL UNIQUE,
    tipo_mime VARCHAR(30) NOT NULL,
    tamano_bytes INTEGER NOT NULL,
    hash_sha256 CHAR(64) NOT NULL,
    tomada_en TIMESTAMPTZ NOT NULL DEFAULT now(),
    registrada_por VARCHAR(120),
    CONSTRAINT ck_foto_tipo_mime CHECK (tipo_mime IN ('image/jpeg', 'image/png', 'image/webp')),
    CONSTRAINT ck_foto_tamano CHECK (tamano_bytes > 0 AND tamano_bytes <= 10485760),
    CONSTRAINT ck_foto_ruta CHECK (btrim(ruta_archivo) <> ''),
    CONSTRAINT ck_foto_hash CHECK (hash_sha256 ~ '^[0-9a-f]{64}$')
);

-- =========================================================
-- CONTENEDORES (siempre externos)
-- =========================================================

CREATE TABLE contenedores (
    id_contenedor BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    placa_tracto VARCHAR(15) NOT NULL,
    placa_carreta VARCHAR(15) NOT NULL,
    marca_contenedor VARCHAR(80) NOT NULL,
    CONSTRAINT ck_contenedor_placa_tracto CHECK (placa_tracto = upper(btrim(placa_tracto)) AND placa_tracto <> ''),
    CONSTRAINT ck_contenedor_placa_carreta CHECK (placa_carreta = upper(btrim(placa_carreta)) AND placa_carreta <> ''),
    CONSTRAINT ck_contenedor_marca CHECK (btrim(marca_contenedor) <> ''),
    CONSTRAINT uq_contenedor_tracto_carreta UNIQUE (placa_tracto, placa_carreta)
);

CREATE TABLE ingresos_contenedor (
    id_ingreso BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_contenedor BIGINT NOT NULL REFERENCES contenedores(id_contenedor) ON DELETE RESTRICT,
    id_chofer BIGINT NOT NULL REFERENCES choferes(id_chofer) ON DELETE RESTRICT,
    ingresado_en TIMESTAMPTZ NOT NULL,
    observacion TEXT,
    estado VARCHAR(10) NOT NULL DEFAULT 'DENTRO',
    CONSTRAINT ck_ingreso_contenedor_estado CHECK (estado IN ('DENTRO', 'SALIO'))
);

CREATE TABLE salidas_contenedor (
    id_salida BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_ingreso BIGINT NOT NULL UNIQUE REFERENCES ingresos_contenedor(id_ingreso) ON DELETE RESTRICT,
    salido_en TIMESTAMPTZ NOT NULL,
    tipo_producto VARCHAR(120) NOT NULL,
    destino VARCHAR(160) NOT NULL,
    observacion TEXT,
    id_naviera BIGINT REFERENCES navieras(id_naviera) ON DELETE RESTRICT,
    id_tipo_nave BIGINT REFERENCES tipos_nave(id_tipo_nave) ON DELETE RESTRICT,
    CONSTRAINT ck_salida_contenedor_producto CHECK (btrim(tipo_producto) <> ''),
    CONSTRAINT ck_salida_contenedor_destino CHECK (btrim(destino) <> '')
);

-- Precintos: una salida puede tener varios (Sunshine, APHIS, SENASA).
CREATE TABLE precintos (
    id_precinto BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_salida BIGINT NOT NULL REFERENCES salidas_contenedor(id_salida) ON DELETE CASCADE,
    tipo VARCHAR(20) NOT NULL,
    codigo VARCHAR(80) NOT NULL,
    CONSTRAINT ck_precinto_tipo CHECK (tipo IN ('SUNSHINE', 'APHIS', 'SENASA')),
    CONSTRAINT ck_precinto_codigo CHECK (btrim(codigo) <> ''),
    CONSTRAINT uq_precinto_salida_tipo_codigo UNIQUE (id_salida, tipo, codigo)
);

-- Guías de remisión: una salida puede tener varias; el número es único en el sistema.
CREATE TABLE guias_remision (
    id_guia BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    id_salida BIGINT NOT NULL REFERENCES salidas_contenedor(id_salida) ON DELETE CASCADE,
    numero VARCHAR(40) NOT NULL UNIQUE,
    CONSTRAINT ck_guia_numero CHECK (btrim(numero) <> '')
);

-- =========================================================
-- ÍNDICES
-- =========================================================

-- Una sola visita abierta por vehículo o contenedor a la vez.
CREATE UNIQUE INDEX uq_ingreso_vehiculo_abierto
    ON ingresos_vehiculo (id_vehiculo) WHERE estado = 'DENTRO';
CREATE UNIQUE INDEX uq_ingreso_contenedor_abierto
    ON ingresos_contenedor (id_contenedor) WHERE estado = 'DENTRO';

-- Claves foráneas y consultas frecuentes (PostgreSQL no indexa FK automáticamente).
CREATE INDEX ix_vehiculos_tipo_categoria ON vehiculos (id_tipo_vehiculo, id_categoria);
CREATE INDEX ix_ingresos_vehiculo_vehiculo ON ingresos_vehiculo (id_vehiculo);
CREATE INDEX ix_ingresos_vehiculo_chofer ON ingresos_vehiculo (id_chofer);
CREATE INDEX ix_ingresos_vehiculo_fecha ON ingresos_vehiculo (ingresado_en DESC);
CREATE INDEX ix_salidas_vehiculo_chofer ON salidas_vehiculo (id_chofer);
CREATE INDEX ix_salidas_vehiculo_fecha ON salidas_vehiculo (salido_en DESC);
CREATE INDEX ix_ingresos_contenedor_contenedor ON ingresos_contenedor (id_contenedor);
CREATE INDEX ix_ingresos_contenedor_chofer ON ingresos_contenedor (id_chofer);
CREATE INDEX ix_ingresos_contenedor_fecha ON ingresos_contenedor (ingresado_en DESC);
CREATE INDEX ix_salidas_contenedor_fecha ON salidas_contenedor (salido_en DESC);
CREATE INDEX ix_salidas_contenedor_destino ON salidas_contenedor (destino);
CREATE INDEX ix_salidas_contenedor_producto ON salidas_contenedor (tipo_producto);
CREATE INDEX ix_salidas_contenedor_naviera ON salidas_contenedor (id_naviera);
CREATE INDEX ix_salidas_contenedor_tipo_nave ON salidas_contenedor (id_tipo_nave);
CREATE INDEX ix_precintos_salida ON precintos (id_salida);
CREATE INDEX ix_guias_salida ON guias_remision (id_salida);
CREATE INDEX ix_fotos_ingreso_vehiculo ON fotos_ingreso_vehiculo (id_ingreso);

-- =========================================================
-- FUNCIONES Y TRIGGERS
-- =========================================================

-- Al registrar una salida, la visita pasa a SALIO; al eliminarla, vuelve a DENTRO.
CREATE FUNCTION fn_estado_salida_vehiculo() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_estado VARCHAR(10);
    v_ingresado_en TIMESTAMPTZ;
BEGIN
    IF TG_OP = 'INSERT' THEN
        SELECT estado, ingresado_en INTO v_estado, v_ingresado_en
        FROM ingresos_vehiculo
        WHERE id_ingreso = NEW.id_ingreso
        FOR UPDATE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'No existe el ingreso de vehículo %', NEW.id_ingreso;
        END IF;
        IF v_estado <> 'DENTRO' THEN
            RAISE EXCEPTION 'El ingreso de vehículo % ya tiene estado %', NEW.id_ingreso, v_estado;
        END IF;
        IF NEW.salido_en < v_ingresado_en THEN
            RAISE EXCEPTION 'La salida no puede ser anterior al ingreso del vehículo %', NEW.id_ingreso;
        END IF;
        UPDATE ingresos_vehiculo SET estado = 'SALIO' WHERE id_ingreso = NEW.id_ingreso;
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE ingresos_vehiculo SET estado = 'DENTRO' WHERE id_ingreso = OLD.id_ingreso;
        RETURN OLD;
    END IF;
    RETURN NULL;
END;
$$;

CREATE TRIGGER tr_estado_salida_vehiculo
BEFORE INSERT OR DELETE ON salidas_vehiculo
FOR EACH ROW EXECUTE FUNCTION fn_estado_salida_vehiculo();

CREATE FUNCTION fn_estado_salida_contenedor() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_estado VARCHAR(10);
    v_ingresado_en TIMESTAMPTZ;
BEGIN
    IF TG_OP = 'INSERT' THEN
        SELECT estado, ingresado_en INTO v_estado, v_ingresado_en
        FROM ingresos_contenedor
        WHERE id_ingreso = NEW.id_ingreso
        FOR UPDATE;
        IF NOT FOUND THEN
            RAISE EXCEPTION 'No existe el ingreso de contenedor %', NEW.id_ingreso;
        END IF;
        IF v_estado <> 'DENTRO' THEN
            RAISE EXCEPTION 'El ingreso de contenedor % ya tiene estado %', NEW.id_ingreso, v_estado;
        END IF;
        IF NEW.salido_en < v_ingresado_en THEN
            RAISE EXCEPTION 'La salida no puede ser anterior al ingreso del contenedor %', NEW.id_ingreso;
        END IF;
        UPDATE ingresos_contenedor SET estado = 'SALIO' WHERE id_ingreso = NEW.id_ingreso;
        RETURN NEW;
    ELSIF TG_OP = 'DELETE' THEN
        UPDATE ingresos_contenedor SET estado = 'DENTRO' WHERE id_ingreso = OLD.id_ingreso;
        RETURN OLD;
    END IF;
    RETURN NULL;
END;
$$;

CREATE TRIGGER tr_estado_salida_contenedor
BEFORE INSERT OR DELETE ON salidas_contenedor
FOR EACH ROW EXECUTE FUNCTION fn_estado_salida_contenedor();

-- Una salida no puede cambiar de visita; sus datos sí se pueden corregir.
CREATE FUNCTION fn_proteger_vinculo_salida() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF NEW.id_ingreso <> OLD.id_ingreso THEN
        RAISE EXCEPTION 'No se puede cambiar el ingreso vinculado a una salida';
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER tr_proteger_vinculo_salida_vehiculo
BEFORE UPDATE OF id_ingreso ON salidas_vehiculo
FOR EACH ROW EXECUTE FUNCTION fn_proteger_vinculo_salida();

CREATE TRIGGER tr_proteger_vinculo_salida_contenedor
BEFORE UPDATE OF id_ingreso ON salidas_contenedor
FOR EACH ROW EXECUTE FUNCTION fn_proteger_vinculo_salida();

-- Solo se pueden adjuntar fotos a ingresos de vehículos de categoría PLANTA
-- y que tengan una observación de condición registrada.
CREATE FUNCTION fn_foto_solo_planta() RETURNS trigger
LANGUAGE plpgsql AS $$
DECLARE
    v_categoria VARCHAR(40);
    v_observacion TEXT;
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

-- No se puede borrar la observación de un ingreso que ya tiene fotos.
CREATE FUNCTION fn_observacion_con_fotos() RETURNS trigger
LANGUAGE plpgsql AS $$
BEGIN
    IF (NEW.observacion_condicion IS NULL OR btrim(NEW.observacion_condicion) = '')
       AND EXISTS (SELECT 1 FROM fotos_ingreso_vehiculo WHERE id_ingreso = NEW.id_ingreso) THEN
        RAISE EXCEPTION 'No se puede quitar la observación del ingreso % porque tiene fotos', NEW.id_ingreso;
    END IF;
    RETURN NEW;
END;
$$;

CREATE TRIGGER tr_observacion_con_fotos
BEFORE UPDATE OF observacion_condicion ON ingresos_vehiculo
FOR EACH ROW EXECUTE FUNCTION fn_observacion_con_fotos();

CREATE TRIGGER tr_foto_solo_planta
BEFORE INSERT OR UPDATE OF id_ingreso ON fotos_ingreso_vehiculo
FOR EACH ROW EXECUTE FUNCTION fn_foto_solo_planta();

-- =========================================================
-- VISTAS DE ESTADO ACTUAL (derivado de la visita abierta)
-- =========================================================

-- Consulta de fotos por placa, fecha y chofer del ingreso.
CREATE VIEW vw_fotos_ingreso_planta WITH (security_invoker = true) AS
SELECT f.id_foto, v.placa, i.ingresado_en, ch.brevete, f.ruta_archivo,
       f.tipo_mime, f.tomada_en, f.registrada_por
FROM fotos_ingreso_vehiculo f
JOIN ingresos_vehiculo i ON i.id_ingreso = f.id_ingreso
JOIN vehiculos v ON v.id_vehiculo = i.id_vehiculo
JOIN choferes ch ON ch.id_chofer = i.id_chofer;

CREATE VIEW vw_estado_vehiculos WITH (security_invoker = true) AS
SELECT v.id_vehiculo, tv.nombre AS tipo_vehiculo, cv.nombre AS categoria,
       v.placa, v.marca, v.modelo,
       COALESCE(i.estado, 'FUERA') AS estado
FROM vehiculos v
JOIN tipos_vehiculo tv ON tv.id_tipo_vehiculo = v.id_tipo_vehiculo
JOIN categorias_vehiculo cv ON cv.id_categoria = v.id_categoria
LEFT JOIN ingresos_vehiculo i
  ON i.id_vehiculo = v.id_vehiculo AND i.estado = 'DENTRO';

CREATE VIEW vw_estado_contenedores WITH (security_invoker = true) AS
SELECT c.id_contenedor, c.placa_tracto, c.placa_carreta, c.marca_contenedor,
       COALESCE(i.estado, 'FUERA') AS estado
FROM contenedores c
LEFT JOIN ingresos_contenedor i
  ON i.id_contenedor = c.id_contenedor AND i.estado = 'DENTRO';

-- =========================================================
-- DATOS INICIALES
-- =========================================================

INSERT INTO tipos_vehiculo (nombre) VALUES ('CAMIONETA'), ('CAMION')
ON CONFLICT (nombre) DO NOTHING;

INSERT INTO categorias_vehiculo (nombre) VALUES ('PLANTA'), ('INTERNO'), ('EXTERNO')
ON CONFLICT (nombre) DO NOTHING;

INSERT INTO tipos_nave (nombre) VALUES ('Pack en frescos'), ('Nave de congelados')
ON CONFLICT (nombre) DO NOTHING;

COMMIT;
