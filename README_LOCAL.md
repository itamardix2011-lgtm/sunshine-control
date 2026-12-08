# 🚀 SUNSHINE CONTROL - Guía de Validación Local

## Prerrequisitos

- **Docker Desktop** instalado y corriendo
- **Python 3.11+** 
- **Node.js 18+** y npm
- **Git** (opcional)

## Iniciar la aplicación completa

Para abrir la API y el frontend juntos en Windows:

```cmd
start_app.bat
```

En Linux o macOS:

```bash
bash start_app.sh
```

El arranque inicia PostgreSQL y el servicio Prisma; después abre la API y la interfaz.
Si `.env` ya existe, se conserva; solo se crea desde `.env.local` cuando falta.
La aplicación no ejecuta datos de prueba automáticamente. Crea una cuenta desde
la pantalla de acceso o usa el seed de desarrollo descrito más abajo.

- Interfaz: **http://localhost:5173**
- API: **http://localhost:8000**
- Documentación de API: **http://localhost:8000/docs**
- Prisma: **http://localhost:3001/health/ready**

El servicio Prisma arranca como proceso Node local y comparte la configuración
de base de datos de `.env`. La interfaz y las rutas de negocio continúan usando
FastAPI; Prisma ofrece un endpoint de salud de base de datos.

### Módulos operativos

- **Contenedores** registra únicamente el código del contenedor.
- **Movimientos de contenedores** captura viajes, conductor, transporte, carga, guías, precintos y estado.
- En los movimientos, los contenidos que indiquen fresco/frescos se normalizan a `MANGO FRESCO`, y Sakura se registra como `TRANSPORTES SAKURA EIRL`, también al importar historiales.
- **Unidades de planta** mantiene el catálogo de camionetas propias.
- **Movimientos de unidades** registra cada ingreso y salida como un ciclo separado; el chofer puede cambiar entre movimientos, incluso el mismo día.
- **Choferes** conserva nombres, apellidos y brevete. Las cuentas y roles de acceso se administran en **Usuarios**.
- **Asistente Sunshine** ofrece ayuda contextual en todos los módulos. Sin clave configurada responde con una guía local; para preguntas abiertas configura `AI_API_KEY` en `.env` (compatible con APIs de chat de OpenAI) y reinicia la API. Las preguntas se envían al proveedor de IA configurado, pero no se adjuntan datos de la base de datos.
- **Fotos de unidades** son opcionales al registrar el ingreso o la salida. En celular puedes tomar una foto con la cámara trasera o elegir una imagen existente. Para una foto de ingreso se requiere una observación de condición.

Al iniciar, la API crea las tablas nuevas y completa los códigos de registros operativos antiguos con identificadores `LEGACY-*` cuando la base ya tenía movimientos sin código. En entornos que administran el esquema solo con Alembic, ejecutar `alembic upgrade head` antes de iniciar la API.

---

## Inicio Rápido (Windows)

```cmd
cd Control_Sunshine
start_app.bat
```

El script inicia PostgreSQL, Prisma, la API y el frontend. Para levantar solo la
base de datos y la API, se conserva `start_local.bat`; ambos scripts también
inician el servicio Prisma.

---

## Inicio Rápido (Linux/Mac)

```bash
bash start_app.sh
```

---

## Manual (Paso a Paso)

### 1. Configurar entorno
```bash
cp .env.local .env
# Editar .env si necesitas cambiar puertos, passwords, etc.
```

### 2. Levantar PostgreSQL local (si vas a usar Docker local)
```bash
docker compose -f docker-compose.local.yml up -d postgres
```

### 3. Verificar BD lista
```bash
docker compose -f docker-compose.local.yml exec postgres pg_isready -U sunshine_user -d sunshine_db
# Debe responder: "accepting connections"
```

### 4. Instalar dependencias de Python y Prisma
```bash
pip install -r requirements.txt
npm ci
npm run prisma:generate
```

En una terminal aparte, inicia el servicio Prisma con `npm run prisma:serve`.
Comprueba la conexión en `http://localhost:3001/health/ready`.

### 5. (Opcional) Seed inicial
```bash
python scripts/seed.py
```
Crea:
- **Admin**: `ADMIN001` / `SunshineAdmin2024!`
- **Operador**: `OPER001` / `Operador123!`
- 3 choferes, 3 vehículos, 2 contenedores de prueba
- Catálogos base (tipos, categorías, 10 navieras, 2 tipos nave)

`ADMIN001` es la cuenta principal y recibe permisos de superadministrador;
los demás perfiles de chofer conservan acceso limitado. Tras actualizar permisos,
cierra sesión y vuelve a entrar para renovar el token. Cambia la contraseña inicial
antes de publicar el sistema.

### 6. Iniciar API
```bash
python -m uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

---

## ✅ Validar que Funciona

### 1. Health Check
```bash
curl http://localhost:8000/health
```
```json
{
  "status": "ok",
  "version": "2.0.0",
  "environment": "development",
  "database": "healthy"
}
```

### 2. Prisma y base de datos
```bash
curl http://localhost:3001/health/ready
```
Debe responder `{"status":"ok","database":"healthy"}`.

### 3. Documentación Swagger
Abrir: **http://localhost:8000/docs**

### 3. Login (obtener token)
```bash
curl -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username": "ADMIN001", "password": "SunshineAdmin2024!"}'
```
Respuesta: `access_token`, `refresh_token`, `user` info

Las cuentas nuevas se registran desde la pantalla de acceso o con
`POST /api/v1/auth/register`; no crean ni modifican choferes. Los perfiles disponibles
son `vigilancia` y `operador`. La recuperación usa `POST /api/v1/auth/password/forgot`
y `POST /api/v1/auth/password/reset`.

Para habilitar el envío del correo de recuperación, configure `SMTP_HOST`, `SMTP_PORT`,
`SMTP_USER`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_USE_TLS` y `FRONTEND_BASE_URL` en `.env`.
Sin SMTP, el sistema indicará que la recuperación no está configurada.

Para restablecer una cuenta en una instalación local sin correo, ejecuta desde la raíz
del proyecto `python scripts/reset_password.py ADMIN001`. El script solicita la nueva
contraseña dos veces sin mostrarla en pantalla. Puedes sustituir `ADMIN001` por el
usuario, correo o brevete de la cuenta.

### 4. Test Automatizado Completo
```bash
python scripts/test_local.py
```
Ejecuta tests de: health, auth, catálogos, vehículos, ingreso/salida, patio, visitantes, auditoría.

---

## 🎯 Flujos Clave a Probar

### A. Vehículo - Ingreso → Patio → Salida
```bash
# 1. Crear vehículo (si no existe)
curl -X POST http://localhost:8000/api/v1/vehiculos \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"id_tipo_vehiculo": 1, "id_categoria": 1, "placa": "ABC-123", "marca": "Toyota", "modelo": "Hilux"}'

# 2. Ingreso (estado DENTRO + EN_PATIO)
curl -X POST http://localhost:8000/api/v1/ingresos/vehiculo \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"id_vehiculo": 1, "id_chofer": 1, "ingresado_en": "2024-01-15T08:00:00", "procedencia": "Planta Norte", "observacion_condicion": "OK"}'

# 3. Ver estado patio (debe ser EN_PATIO)
curl http://localhost:8000/api/v1/patio/vehiculos/ingreso/1 \
  -H "Authorization: Bearer <TOKEN>"

# 4. Cambiar a EN_OBSERVACION (inspección SENASA)
curl -X POST http://localhost:8000/api/v1/patio/cambio-estado-rapido \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"id_ingreso": 1, "tipo": "vehiculo", "nuevo_estado": "EN_OBSERVACION", "motivo": "Inspección SENASA"}'

# 5. Cambiar a DESPACHADO (listo para salir)
curl -X POST http://localhost:8000/api/v1/patio/cambio-estado-rapido \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"id_ingreso": 1, "tipo": "vehiculo", "nuevo_estado": "DESPACHADO"}'

# 6. Salida
curl -X POST http://localhost:8000/api/v1/salidas/vehiculo \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"id_ingreso": 1, "id_chofer": 1, "salido_en": "2024-01-15T12:00:00", "destino": "Puerto"}'
```

### B. Visita Portería (Vigilancia)
```bash
# 1. Buscar visitante por DNI (escáner)
curl http://localhost:8000/api/v1/visitantes/porteria/buscar/DNI/12345678 \
  -H "Authorization: Bearer <TOKEN>"

# 2. Ingreso rápido (crea visita + badge automático)
curl -X POST http://localhost:8000/api/v1/visitantes/porteria/ingreso-rapido \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"tipo_documento": "DNI", "numero_documento": "12345678", "proposito": "Entrega materiales", "area_destino": "ALMACEN", "contacto_interno": "Juan Pérez"}'

# 3. Ver en planta
curl http://localhost:8000/api/v1/visitantes/porteria/en-planta \
  -H "Authorization: Bearer <TOKEN>"

# 4. Salida rápida (por badge)
curl -X POST http://localhost:8000/api/v1/visitantes/porteria/salida-rapida \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"badge_numero": "V-A1B2C3D4"}'
```

### C. Contenedor con Temperatura (Reefer)
```bash
# Ingreso contenedor
curl -X POST http://localhost:8000/api/v1/ingresos/contenedor \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"id_contenedor": 1, "id_chofer": 1, "ingresado_en": "2024-01-15T08:00:00"}'

# Registrar temperatura en patio
curl -X POST http://localhost:8000/api/v1/patio/cambio-estado-rapido \
  -H "Authorization: Bearer <TOKEN>" \
  -d '{"id_ingreso": 1, "tipo": "contenedor", "nuevo_estado": "EN_PATIO", "temperatura_actual": -18.5, "precintos_verificados": true, "precintos_intactos": true}'
```

---

## 🛠️ Comandos Útiles

### Ver logs
```bash
# API
# (se ve en la terminal donde corrió uvicorn)

# PostgreSQL
docker compose -f docker-compose.local.yml logs -f postgres

# pgAdmin (si se levantó con --profile tools)
docker compose -f docker-compose.local.yml --profile tools logs -f pgadmin
```

### Acceder a PostgreSQL
```bash
docker compose -f docker-compose.local.yml exec postgres psql -U sunshine_user -d sunshine_db
```

### pgAdmin
```bash
docker compose -f docker-compose.local.yml --profile tools up -d pgadmin
# http://localhost:5050
# Email: admin@sunshine.local
# Pass: admin123
# Servidor: postgres (host: postgres, port: 5432, user: sunshine_user, pass: sunshine_pass)
```

### Limpiar todo (reset)
```bash
docker compose -f docker-compose.local.yml down -v
rm -f .env
# Vuelve a empezar desde paso 1
```

### Ejecutar migraciones (Alembic)
```bash
alembic revision --autogenerate -m "Cambios en modelos"
alembic upgrade head
```

---

## 🐛 Troubleshooting

| Error | Solución |
|-------|----------|
| `Connection refused` en BD | `docker compose -f docker-compose.local.yml up -d postgres` y esperar 10s |
| `ModuleNotFoundError` | `pip install -r requirements.txt` |
| `Port 5432 already in use` | Cambia `POSTGRES_PORT` en `.env` o detén PostgreSQL local |
| `Token invalid/expired` | Haz login de nuevo para obtener token fresco |
| `409 Conflict` en ingreso | El vehículo/contenedor ya tiene un ingreso `DENTRO` abierto |
| `403 Forbidden` | El usuario no tiene el permiso requerido (revisa roles) |

---

## 📱 Para Probar en Móvil (Portería)

La API está lista para consumir desde una PWA/app móvil:

1. **CORS configurado** para `localhost:3000`, `localhost:5173`
2. **Endpoints portería** optimizados:
   - `GET /porteria/buscar/{doc}/{num}` - Una llamada, toda la info
   - `POST /porteria/ingreso-rapido` - Ingreso + badge en 1 request
   - `POST /porteria/salida-rapida` - Salida por badge o DNI
3. **WebSocket** (futuro) para tiempo real

---

## 📞 Soporte

- Logs API: terminal donde corre `uvicorn`
- Logs BD: `docker compose -f docker-compose.local.yml logs postgres`
- Health: `curl localhost:8000/health`
- Docs: `http://localhost:8000/docs`
