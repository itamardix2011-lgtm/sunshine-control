-- Elimina los campos de teléfono y correo de la tabla visitantes.
-- No afecta la tabla usuarios (donde email se usa para cuentas y recuperación de clave).
ALTER TABLE public.visitantes
  DROP COLUMN IF EXISTS telefono,
  DROP COLUMN IF EXISTS email;
