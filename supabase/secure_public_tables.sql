-- Close the Supabase Data API to anonymous/authenticated table access.
-- Sunshine reads and writes through its own permission-checked FastAPI backend.
-- Run after creating the application schema in the Supabase SQL Editor.
DO $$
DECLARE
    table_row RECORD;
BEGIN
    FOR table_row IN
        SELECT tablename
        FROM pg_tables
        WHERE schemaname = 'public'
    LOOP
        EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', table_row.tablename);
    END LOOP;
END
$$;

-- These reporting views should follow the underlying tables' RLS if they are
-- ever granted to a database client in the future. Remove their current broad
-- direct grants, since Sunshine serves this data through its own API.
ALTER VIEW public.vw_estado_contenedores SET (security_invoker = true);
ALTER VIEW public.vw_estado_vehiculos SET (security_invoker = true);
ALTER VIEW public.vw_fotos_ingreso_planta SET (security_invoker = true);
REVOKE ALL PRIVILEGES ON TABLE public.vw_estado_contenedores FROM PUBLIC, anon, authenticated;
REVOKE ALL PRIVILEGES ON TABLE public.vw_estado_vehiculos FROM PUBLIC, anon, authenticated;
REVOKE ALL PRIVILEGES ON TABLE public.vw_fotos_ingreso_planta FROM PUBLIC, anon, authenticated;

-- Remove old broad grants on the RLS auto-enable event-trigger function.
REVOKE EXECUTE ON FUNCTION public.rls_auto_enable() FROM PUBLIC, anon, authenticated;
