CREATE OR REPLACE FUNCTION public.fn_foto_solo_planta() RETURNS trigger
LANGUAGE plpgsql
SET search_path = public
AS $$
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
    RAISE EXCEPTION 'La foto de ingreso requiere una observacion de condicion (ingreso %)', NEW.id_ingreso;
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
