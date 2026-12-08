DO $$ BEGIN CREATE TYPE public.tipovisitante AS ENUM ('PROVEEDOR', 'CLIENTE', 'AUDITOR', 'CONTRATISTA', 'TRANSPORTISTA', 'VISITA_GENERAL'); EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN CREATE TYPE public.estadopatio AS ENUM ('EN_PATIO', 'EN_OBSERVACION', 'RETENIDO', 'EN_CARGA', 'DESPACHADO', 'EN_TRANSITO'); EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN CREATE TYPE public.motivoretencion AS ENUM ('DOCUMENTACION_INCOMPLETA', 'PESO_FUERA_RANGO', 'CALIDAD_NO_CUMPLE', 'SENASA_OBSERVACION', 'ADUANA_REVISION', 'FALTA_AUTORIZACION', 'VEHICULO_DEFECTUOSO', 'OTRO'); EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN CREATE TYPE public.tipomovimientopatio AS ENUM ('INGRESO', 'CAMBIO_ESTADO', 'INICIO_INSPECCION', 'FIN_INSPECCION', 'RETENCION', 'LIBERACION', 'INICIO_CARGA', 'FIN_CARGA', 'DESPACHO', 'TRASLADO', 'SALIDA'); EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN CREATE TYPE public.estadovisitavisitante AS ENUM ('PROGRAMADA', 'EN_PLANTAS', 'FINALIZADA', 'CANCELADA', 'EXPIRADA'); EXCEPTION WHEN duplicate_object THEN NULL; END $$;

CREATE TABLE contenedores_carga (
	id_contenedor_carga SERIAL NOT NULL, 
	codigo VARCHAR(30) NOT NULL, 
	creado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	actualizado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_contenedores_carga PRIMARY KEY (id_contenedor_carga), 
	CONSTRAINT uq_contenedores_carga_codigo UNIQUE (codigo)
);

CREATE TABLE auditoria_log (
	id_auditoria BIGSERIAL NOT NULL, 
	id_chofer INTEGER, 
	usuario_ip VARCHAR(45), 
	user_agent VARCHAR(500), 
	accion VARCHAR(50) NOT NULL, 
	recurso_tipo VARCHAR(50) NOT NULL, 
	recurso_id VARCHAR(100), 
	descripcion TEXT, 
	datos_anteriores TEXT, 
	datos_nuevos TEXT, 
	metadata_extra TEXT, 
	exito BOOLEAN NOT NULL, 
	codigo_error VARCHAR(50), 
	mensaje_error TEXT, 
	creado_en TIMESTAMP WITHOUT TIME ZONE NOT NULL, 
	actualizado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_auditoria_log PRIMARY KEY (id_auditoria), 
	CONSTRAINT fk_auditoria_log_id_chofer_choferes FOREIGN KEY(id_chofer) REFERENCES choferes (id_chofer) ON DELETE SET NULL
);

CREATE TABLE visitantes (
	id_visitante SERIAL NOT NULL, 
	tipo_documento VARCHAR(20) NOT NULL, 
	numero_documento VARCHAR(20) NOT NULL, 
	nombres VARCHAR(120) NOT NULL, 
	apellidos VARCHAR(120) NOT NULL, 
	telefono VARCHAR(20), 
	email VARCHAR(120), 
	empresa VARCHAR(160), 
	cargo VARCHAR(80), 
	tipo_visitante tipovisitante NOT NULL, 
	foto_ruta VARCHAR(255), 
	foto_hash VARCHAR(64), 
	activo BOOLEAN NOT NULL, 
	observaciones TEXT, 
	creado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	actualizado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_visitantes PRIMARY KEY (id_visitante)
);

CREATE TABLE autorizaciones_visita (
	id_autorizacion SERIAL NOT NULL, 
	id_visitante INTEGER NOT NULL, 
	autorizado_por_id INTEGER NOT NULL, 
	fecha_desde DATE NOT NULL, 
	fecha_hasta DATE NOT NULL, 
	areas_permitidas TEXT NOT NULL, 
	requiere_acompanante BOOLEAN NOT NULL, 
	max_visitas_dia INTEGER NOT NULL, 
	id_vehiculo INTEGER, 
	activa BOOLEAN NOT NULL, 
	motivo TEXT NOT NULL, 
	creado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	actualizado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_autorizaciones_visita PRIMARY KEY (id_autorizacion), 
	CONSTRAINT fk_autorizaciones_visita_id_visitante_visitantes FOREIGN KEY(id_visitante) REFERENCES visitantes (id_visitante) ON DELETE RESTRICT, 
	CONSTRAINT fk_autorizaciones_visita_autorizado_por_id_choferes FOREIGN KEY(autorizado_por_id) REFERENCES choferes (id_chofer) ON DELETE RESTRICT, 
	CONSTRAINT fk_autorizaciones_visita_id_vehiculo_vehiculos FOREIGN KEY(id_vehiculo) REFERENCES vehiculos (id_vehiculo) ON DELETE SET NULL
);

CREATE TABLE registros_contenedores (
	id_registro SERIAL NOT NULL, 
	id_contenedor INTEGER, 
	id_chofer INTEGER, 
	fecha DATE NOT NULL, 
	codigo_contenedor VARCHAR(30), 
	hora_ingreso TIME WITHOUT TIME ZONE, 
	hora_salida TIME WITHOUT TIME ZONE, 
	motivo VARCHAR(255), 
	conductor VARCHAR(240), 
	brevete VARCHAR(40), 
	placa_tracto VARCHAR(15), 
	placa_carreta VARCHAR(15), 
	marca VARCHAR(80), 
	empresa_transportista VARCHAR(160), 
	guia_transportista VARCHAR(40), 
	guia_sunshine VARCHAR(40), 
	nave VARCHAR(120), 
	precinto_sunshine VARCHAR(80), 
	precinto_senasa VARCHAR(80), 
	precinto_aphis VARCHAR(80), 
	contenido VARCHAR(120), 
	destino VARCHAR(160), 
	observacion TEXT, 
	estado VARCHAR(12) NOT NULL, 
	nota_estado VARCHAR(500), 
	creado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	actualizado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_registros_contenedores PRIMARY KEY (id_registro), 
	CONSTRAINT ck_registros_contenedores_estado_registro_contenedor CHECK (estado IN ('PATIO', 'DESPACHADO', 'RETENIDO')), 
	CONSTRAINT fk_registros_contenedores_id_contenedor_contenedores FOREIGN KEY(id_contenedor) REFERENCES contenedores (id_contenedor) ON DELETE SET NULL, 
	CONSTRAINT fk_registros_contenedores_id_chofer_choferes FOREIGN KEY(id_chofer) REFERENCES choferes (id_chofer) ON DELETE SET NULL
);

CREATE TABLE estado_patio_vehiculo (
	id_estado SERIAL NOT NULL, 
	id_ingreso INTEGER NOT NULL, 
	estado estadopatio NOT NULL, 
	zona VARCHAR(50), 
	posicion VARCHAR(50), 
	motivo_retencion motivoretencion, 
	detalle_retencion TEXT, 
	registrado_por_id INTEGER, 
	fecha_estado_actual TIMESTAMP WITH TIME ZONE NOT NULL, 
	fecha_ingreso_patio TIMESTAMP WITH TIME ZONE NOT NULL, 
	fecha_despacho TIMESTAMP WITH TIME ZONE, 
	fecha_salida_patio TIMESTAMP WITH TIME ZONE, 
	observaciones TEXT, 
	creado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	actualizado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_estado_patio_vehiculo PRIMARY KEY (id_estado), 
	CONSTRAINT uq_estado_patio_vehiculo_id_ingreso UNIQUE (id_ingreso), 
	CONSTRAINT fk_estado_patio_vehiculo_id_ingreso_ingresos_vehiculo FOREIGN KEY(id_ingreso) REFERENCES ingresos_vehiculo (id_ingreso) ON DELETE CASCADE, 
	CONSTRAINT fk_estado_patio_vehiculo_registrado_por_id_choferes FOREIGN KEY(registrado_por_id) REFERENCES choferes (id_chofer) ON DELETE SET NULL
);

CREATE TABLE historial_patio_vehiculo (
	id_historial SERIAL NOT NULL, 
	id_estado_patio INTEGER NOT NULL, 
	tipo_movimiento tipomovimientopatio NOT NULL, 
	estado_anterior estadopatio, 
	estado_nuevo estadopatio NOT NULL, 
	realizado_por_id INTEGER, 
	realizado_en TIMESTAMP WITH TIME ZONE NOT NULL, 
	motivo TEXT, 
	observaciones TEXT, 
	zona VARCHAR(50), 
	posicion VARCHAR(50), 
	metadata_json TEXT, 
	creado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	actualizado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_historial_patio_vehiculo PRIMARY KEY (id_historial), 
	CONSTRAINT fk_historial_patio_vehiculo_id_estado_patio_estado_pati_561c FOREIGN KEY(id_estado_patio) REFERENCES estado_patio_vehiculo (id_estado) ON DELETE CASCADE, 
	CONSTRAINT fk_historial_patio_vehiculo_realizado_por_id_choferes FOREIGN KEY(realizado_por_id) REFERENCES choferes (id_chofer) ON DELETE SET NULL
);

CREATE TABLE estado_patio_contenedor (
	id_estado SERIAL NOT NULL, 
	id_ingreso INTEGER NOT NULL, 
	estado estadopatio NOT NULL, 
	zona VARCHAR(50), 
	posicion VARCHAR(50), 
	motivo_retencion motivoretencion, 
	detalle_retencion TEXT, 
	precintos_verificados BOOLEAN NOT NULL, 
	precintos_intactos BOOLEAN, 
	temperatura_registro DOUBLE PRECISION, 
	temperatura_actual DOUBLE PRECISION, 
	registrado_por_id INTEGER, 
	fecha_estado_actual TIMESTAMP WITH TIME ZONE NOT NULL, 
	fecha_ingreso_patio TIMESTAMP WITH TIME ZONE NOT NULL, 
	fecha_despacho TIMESTAMP WITH TIME ZONE, 
	fecha_salida_patio TIMESTAMP WITH TIME ZONE, 
	observaciones TEXT, 
	creado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	actualizado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_estado_patio_contenedor PRIMARY KEY (id_estado), 
	CONSTRAINT uq_estado_patio_contenedor_id_ingreso UNIQUE (id_ingreso), 
	CONSTRAINT fk_estado_patio_contenedor_id_ingreso_ingresos_contenedor FOREIGN KEY(id_ingreso) REFERENCES ingresos_contenedor (id_ingreso) ON DELETE CASCADE, 
	CONSTRAINT fk_estado_patio_contenedor_registrado_por_id_choferes FOREIGN KEY(registrado_por_id) REFERENCES choferes (id_chofer) ON DELETE SET NULL
);

CREATE TABLE historial_patio_contenedor (
	id_historial SERIAL NOT NULL, 
	id_estado_patio INTEGER NOT NULL, 
	tipo_movimiento tipomovimientopatio NOT NULL, 
	estado_anterior estadopatio, 
	estado_nuevo estadopatio NOT NULL, 
	realizado_por_id INTEGER, 
	realizado_en TIMESTAMP WITH TIME ZONE NOT NULL, 
	motivo TEXT, 
	observaciones TEXT, 
	zona VARCHAR(50), 
	posicion VARCHAR(50), 
	metadata_json TEXT, 
	creado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	actualizado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_historial_patio_contenedor PRIMARY KEY (id_historial), 
	CONSTRAINT fk_historial_patio_contenedor_id_estado_patio_estado_pa_1c28 FOREIGN KEY(id_estado_patio) REFERENCES estado_patio_contenedor (id_estado) ON DELETE CASCADE, 
	CONSTRAINT fk_historial_patio_contenedor_realizado_por_id_choferes FOREIGN KEY(realizado_por_id) REFERENCES choferes (id_chofer) ON DELETE SET NULL
);

CREATE TABLE visitas (
	id_visita SERIAL NOT NULL, 
	id_visitante INTEGER NOT NULL, 
	id_autorizacion INTEGER, 
	id_chofer_acompanante INTEGER, 
	id_vehiculo INTEGER, 
	fecha_programada DATE NOT NULL, 
	hora_ingreso_programada TIMESTAMP WITH TIME ZONE, 
	hora_salida_programada TIMESTAMP WITH TIME ZONE, 
	ingresado_en TIMESTAMP WITH TIME ZONE, 
	salido_en TIMESTAMP WITH TIME ZONE, 
	ingresado_por_id INTEGER, 
	salido_por_id INTEGER, 
	estado estadovisitavisitante NOT NULL, 
	proposito TEXT NOT NULL, 
	area_destino VARCHAR(120) NOT NULL, 
	contacto_interno VARCHAR(120) NOT NULL, 
	observacion_ingreso TEXT, 
	observacion_salida TEXT, 
	badge_numero VARCHAR(50), 
	badge_entregado BOOLEAN NOT NULL, 
	badge_devuelto BOOLEAN NOT NULL, 
	creado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	actualizado_en TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL, 
	CONSTRAINT pk_visitas PRIMARY KEY (id_visita), 
	CONSTRAINT fk_visitas_id_visitante_visitantes FOREIGN KEY(id_visitante) REFERENCES visitantes (id_visitante) ON DELETE RESTRICT, 
	CONSTRAINT fk_visitas_id_autorizacion_autorizaciones_visita FOREIGN KEY(id_autorizacion) REFERENCES autorizaciones_visita (id_autorizacion) ON DELETE SET NULL, 
	CONSTRAINT fk_visitas_id_chofer_acompanante_choferes FOREIGN KEY(id_chofer_acompanante) REFERENCES choferes (id_chofer) ON DELETE SET NULL, 
	CONSTRAINT fk_visitas_id_vehiculo_vehiculos FOREIGN KEY(id_vehiculo) REFERENCES vehiculos (id_vehiculo) ON DELETE SET NULL, 
	CONSTRAINT fk_visitas_ingresado_por_id_choferes FOREIGN KEY(ingresado_por_id) REFERENCES choferes (id_chofer) ON DELETE SET NULL, 
	CONSTRAINT fk_visitas_salido_por_id_choferes FOREIGN KEY(salido_por_id) REFERENCES choferes (id_chofer) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS ix_contenedores_carga_codigo ON contenedores_carga (codigo);

CREATE INDEX IF NOT EXISTS ix_auditoria_chofer_fecha ON auditoria_log (id_chofer, creado_en);

CREATE INDEX IF NOT EXISTS ix_auditoria_accion_fecha ON auditoria_log (accion, creado_en);

CREATE INDEX IF NOT EXISTS ix_auditoria_fecha ON auditoria_log (creado_en);

CREATE INDEX IF NOT EXISTS ix_auditoria_recurso ON auditoria_log (recurso_tipo, recurso_id);

CREATE INDEX IF NOT EXISTS ix_auditoria_exito ON auditoria_log (exito);

CREATE INDEX IF NOT EXISTS ix_visitante_empresa ON visitantes (empresa);

CREATE UNIQUE INDEX IF NOT EXISTS ix_visitante_documento ON visitantes (tipo_documento, numero_documento);

CREATE INDEX IF NOT EXISTS ix_visitante_tipo_activo ON visitantes (tipo_visitante, activo);

CREATE INDEX IF NOT EXISTS ix_autorizacion_visitante ON autorizaciones_visita (id_visitante, activa);

CREATE INDEX IF NOT EXISTS ix_autorizacion_vigencia ON autorizaciones_visita (fecha_desde, fecha_hasta, activa);

CREATE INDEX IF NOT EXISTS ix_registros_contenedores_placa_tracto ON registros_contenedores (placa_tracto);

CREATE INDEX IF NOT EXISTS ix_registros_contenedores_fecha ON registros_contenedores (fecha);

CREATE INDEX IF NOT EXISTS ix_registros_contenedores_placa_carreta ON registros_contenedores (placa_carreta);

CREATE INDEX IF NOT EXISTS ix_registros_contenedores_estado_fecha ON registros_contenedores (estado, fecha);

CREATE INDEX IF NOT EXISTS ix_registros_contenedores_codigo ON registros_contenedores (codigo_contenedor);

CREATE INDEX IF NOT EXISTS ix_estado_patio_vehiculo_fecha ON estado_patio_vehiculo (fecha_estado_actual);

CREATE INDEX IF NOT EXISTS ix_estado_patio_vehiculo_zona ON estado_patio_vehiculo (zona);

CREATE INDEX IF NOT EXISTS ix_estado_patio_vehiculo_estado ON estado_patio_vehiculo (estado);

CREATE INDEX IF NOT EXISTS ix_historial_patio_vehiculo_fecha ON historial_patio_vehiculo (realizado_en);

CREATE INDEX IF NOT EXISTS ix_historial_patio_vehiculo_tipo ON historial_patio_vehiculo (tipo_movimiento);

CREATE INDEX IF NOT EXISTS ix_estado_patio_contenedor_temp ON estado_patio_contenedor (temperatura_actual);

CREATE INDEX IF NOT EXISTS ix_estado_patio_contenedor_zona ON estado_patio_contenedor (zona);

CREATE INDEX IF NOT EXISTS ix_estado_patio_contenedor_estado ON estado_patio_contenedor (estado);

CREATE INDEX IF NOT EXISTS ix_historial_patio_contenedor_tipo ON historial_patio_contenedor (tipo_movimiento);

CREATE INDEX IF NOT EXISTS ix_historial_patio_contenedor_fecha ON historial_patio_contenedor (realizado_en);

CREATE INDEX IF NOT EXISTS ix_visita_fecha_estado ON visitas (fecha_programada, estado);

CREATE UNIQUE INDEX IF NOT EXISTS ix_visita_badge ON visitas (badge_numero);

CREATE INDEX IF NOT EXISTS ix_visita_estado ON visitas (estado);

CREATE INDEX IF NOT EXISTS ix_visita_visitante_fecha ON visitas (id_visitante, fecha_programada);

ALTER TABLE public.contenedores_carga ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.auditoria_log ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.visitantes ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.autorizaciones_visita ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.registros_contenedores ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.estado_patio_vehiculo ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.historial_patio_vehiculo ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.estado_patio_contenedor ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.historial_patio_contenedor ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.visitas ENABLE ROW LEVEL SECURITY;

ALTER TABLE public.fotos_ingreso_vehiculo ADD COLUMN IF NOT EXISTS id_salida INTEGER;

ALTER TABLE public.fotos_ingreso_vehiculo ADD COLUMN IF NOT EXISTS evento VARCHAR(10) NOT NULL DEFAULT 'INGRESO';

DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'fk_fotos_ingreso_vehiculo_id_salida_salidas_vehiculo') THEN
    ALTER TABLE public.fotos_ingreso_vehiculo ADD CONSTRAINT fk_fotos_ingreso_vehiculo_id_salida_salidas_vehiculo FOREIGN KEY (id_salida) REFERENCES public.salidas_vehiculo(id_salida) ON DELETE SET NULL;
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_fotos_ingreso_vehiculo_ck_foto_evento') THEN
    ALTER TABLE public.fotos_ingreso_vehiculo ADD CONSTRAINT ck_fotos_ingreso_vehiculo_ck_foto_evento CHECK (evento IN ('INGRESO', 'SALIDA'));
  END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_fotos_ingreso_vehiculo_ck_foto_evento_salida') THEN
    ALTER TABLE public.fotos_ingreso_vehiculo ADD CONSTRAINT ck_fotos_ingreso_vehiculo_ck_foto_evento_salida CHECK ((evento = 'INGRESO' AND id_salida IS NULL) OR (evento = 'SALIDA' AND id_salida IS NOT NULL));
  END IF;
END $$;

CREATE OR REPLACE FUNCTION public.fn_foto_solo_planta() RETURNS trigger
LANGUAGE plpgsql SET search_path = public AS $$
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
    RAISE EXCEPTION 'Solo se pueden registrar fotos de vehiculos de PLANTA (ingreso %)', NEW.id_ingreso;
  END IF;
  IF NEW.evento = 'INGRESO' AND (v_observacion IS NULL OR btrim(v_observacion) = '') THEN
    RAISE EXCEPTION 'La foto de ingreso requiere una observacion de condici�n (ingreso %)', NEW.id_ingreso;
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

DROP TRIGGER IF EXISTS tr_foto_solo_planta ON public.fotos_ingreso_vehiculo;
CREATE TRIGGER tr_foto_solo_planta
BEFORE INSERT OR UPDATE OF id_ingreso, id_salida, evento ON public.fotos_ingreso_vehiculo
FOR EACH ROW EXECUTE FUNCTION public.fn_foto_solo_planta();

