# Configurar Sunshine Control con Supabase

La API actual de Sunshine conserva el inicio de sesión, los roles y las validaciones de negocio. Supabase se usa como PostgreSQL administrado y como almacenamiento privado de fotos; el navegador sigue hablando únicamente con la API Sunshine.

## Estado del proyecto conectado

El proyecto Supabase vinculado ya tiene el esquema operativo aplicado: 26 tablas, RLS habilitado y protección de las vistas de reporte. También están desplegados los campos y la validación de fotos de salida. **No vuelvas a ejecutar `001_schema.sql` ni las revisiones Alembic sobre este proyecto**, porque ya está provisionado.

La API local aún necesita `DATABASE_URL` para conectarse. Obtén la URI **Session pooler** desde **Supabase > Connect** y configúrala en el `.env` privado del backend con `DATABASE_SSL=true` y `DB_CREATE_TABLES=false`. No compartas la contraseña ni la clave `service_role` en el frontend.

## 1. Crear el proyecto y el esquema

1. Para un proyecto nuevo, crea el proyecto de Supabase y guarda la contraseña de base de datos en un gestor de secretos. No ejecutes este procedimiento en el proyecto que ya quedó provisionado.
2. En **SQL Editor**, ejecuta el contenido de [`001_schema.sql`](001_schema.sql) una sola vez sobre el proyecto vacío.
3. Marca el esquema base de Alembic y aplica las revisiones de la aplicación, desde la raíz del repositorio:

   ```powershell
   alembic stamp 20261126_01
   alembic upgrade head
   ```

   El `stamp` es necesario porque `001_schema.sql` ya crea las tablas iniciales de usuarios; así Alembic no intenta crearlas de nuevo.
4. Ejecuta [`supabase/migrations/20261201162816_sunshine_operational_schema.sql`](supabase/migrations/20261201162816_sunshine_operational_schema.sql) y luego [`supabase/migrations/20261201162935_photo_trigger_message_encoding.sql`](supabase/migrations/20261201162935_photo_trigger_message_encoding.sql) en el SQL Editor para crear los módulos de patio, visitantes y auditoría y actualizar la validación de fotos.
5. Ejecuta [`supabase/secure_public_tables.sql`](supabase/secure_public_tables.sql) en el SQL Editor. Activa RLS sin políticas para que la Data API no permita leer ni cambiar filas desde clientes anónimos; también convierte las vistas de reporte a `security_invoker` y les retira el acceso directo a `anon` y `authenticated`. La API propia conecta con el usuario de base de datos y aplica sus permisos actuales.

Si el proyecto de Supabase ya tiene datos o tablas, no ejecutes el esquema base a ciegas. Primero hay que planificar y revisar una migración/traslado que conserve esos datos.

## 2. Conectar la API

En el entorno del backend configura `DATABASE_URL` con la cadena **Session pooler** de **Connect** en Supabase, `DATABASE_SSL=true` y `DB_CREATE_TABLES=false`. Session pooler es la opción adecuada para un backend persistente si el host de la aplicación solo tiene IPv4; usa exactamente el host, usuario y puerto que muestra Supabase. La contraseña va codificada como URL si contiene caracteres reservados.

```env
DATABASE_URL=postgresql://USUARIO:CONTRASENA@HOST-DEL-POOLER:PUERTO/postgres
DATABASE_SSL=true
DB_CREATE_TABLES=false
```

`DATABASE_URL` prevalece sobre `POSTGRES_HOST`, `POSTGRES_PORT`, `POSTGRES_USER`, `POSTGRES_PASSWORD` y `POSTGRES_DB`. La clave de base de datos es solo para el backend; nunca debe ponerse en una variable `VITE_*`.

Para una conexión **Transaction pooler** (puerto 6543), activa también `DB_DISABLE_STATEMENT_CACHE=true`. Para `alembic upgrade head`, ejecuta el comando con una URL de conexión directa o de sesión que admita migraciones. Supabase documenta los modos disponibles según dónde corre el backend y exige SSL para conexiones seguras: [conectar con PostgreSQL](https://supabase.com/docs/guides/database/connecting-to-postgres).

## 3. Guardar fotos en Storage

En **Storage**, crea un bucket privado llamado `fotos-vehiculos` con límite de 10 MB y tipos MIME `image/jpeg`, `image/png` y `image/webp`. En las variables privadas del backend configura:

```env
STORAGE_TYPE=supabase
SUPABASE_URL=https://PROJECT_REF.supabase.co
SUPABASE_SERVICE_ROLE_KEY=...
SUPABASE_STORAGE_BUCKET=fotos-vehiculos
```

La API sube y elimina objetos con la clave de servidor y transmite las descargas solo después de comprobar el permiso `foto:read`. La clave `SUPABASE_SERVICE_ROLE_KEY` evita las políticas RLS de Storage, por eso se mantiene únicamente en el servidor; la documentación oficial advierte que esa clave las omite: [control de acceso de Storage](https://supabase.com/docs/guides/storage/security/access-control).

## 4. Despliegue

Configura estas variables en el backend del servicio web (por ejemplo, Render) y reinícialo. No hace falta configurar el frontend con una clave Supabase: sigue consumiendo `/api/v1`. Para trasladar la base local existente, primero crea y valida un respaldo y luego impórtalo en Supabase antes de cambiar el backend.
