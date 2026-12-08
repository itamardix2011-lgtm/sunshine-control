# SUNSHINE EXPORT S.A.C. - Sistema de Control de Acceso

Esquema PostgreSQL + Modelos SQLAlchemy 2.0 + API Ready para gestión de vehículos, contenedores y movimientos en planta exportadora.

## 🏗️ Arquitectura

```
├── 001_schema.sql          # Esquema BD completo (PostgreSQL 14+)
├── init-extensions.sql     # Extensiones PG útiles
├── docker-compose.yml      # PostgreSQL + pgAdmin + auto-inicialización
├── models/                 # Modelos SQLAlchemy 2.0 (async/sync)
├── schemas/                # Schemas Pydantic v2 (validación API)
├── database.py             # Engine, sessions, lifespan FastAPI
├── config.py               # Settings con Pydantic Settings
├── ER_DIAGRAM.md           # Diagrama Mermaid.js
├── requirements.txt        # Dependencias Python
└── .env.example            # Configuración de entorno
```

El servicio adicional `prisma-api` usa Prisma Client para comprobar la conexión
a la misma base de datos mediante `GET /health/ready` en el puerto 3001. La API
de negocio y el frontend siguen usando FastAPI/SQLAlchemy.

## 🚀 Inicio Rápido

### 1. Levantar Base de Datos (Docker)

```bash
# Copia configuración
cp .env.example .env

# Levanta PostgreSQL + pgAdmin + ejecuta schema automáticamente
docker compose up -d

# Verifica logs
docker compose logs -f postgres

# pgAdmin: http://localhost:5050 (admin@sunshine.local / admin123)
# PostgreSQL: localhost:5433 (sunshine_user / sunshine_pass / sunshine_db)
```

### 2. Instalar Dependencias Python

```bash
# Crear entorno virtual
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Instalar
pip install -r requirements.txt
```

### 3. Probar Conexión y Modelos

```python
# test_connection.py
import asyncio
from database import init_db, get_async_session, close_db
from models import Chofer, Vehiculo, TipoVehiculo, CategoriaVehiculo
from sqlalchemy import select

async def main():
    await init_db()
    
    async with get_async_session() as session:
        # Verificar catálogos seed
        result = await session.execute(select(TipoVehiculo))
        print("Tipos vehículo:", [t.nombre.value for t in result.scalars()])
        
        result = await session.execute(select(CategoriaVehiculo))
        print("Categorías:", [c.nombre.value for c in result.scalars()])
        
        # Crear chofer de prueba
        chofer = Chofer(brevete="B12345678", nombres="Juan", apellidos="Pérez")
        session.add(chofer)
        await session.flush()
        print(f"Chofer creado: {chofer.id_chofer}")
    
    await close_db()

asyncio.run(main())
```

```bash
python test_connection.py
```

## 📦 Estructura de Modelos

### Catálogos
| Modelo | Tabla | Descripción |
|--------|-------|-------------|
| `TipoVehiculo` | `tipos_vehiculo` | CAMIONETA, CAMION |
| `CategoriaVehiculo` | `categorias_vehiculo` | PLANTA, INTERNO, EXTERNO |
| `Naviera` | `navieras` | Empresas navieras |
| `TipoNave` | `tipos_nave` | Pack en frescos, Nave de congelados |

### Personas y Vehículos
| Modelo | Tabla | Descripción |
|--------|-------|-------------|
| `Chofer` | `choferes` | Conductor con brevete |
| `Vehiculo` | `vehiculos` | Camioneta/Camión con placa, tipo, categoría |

### Movimientos Vehículo
| Modelo | Tabla | Descripción |
|--------|-------|-------------|
| `IngresoVehiculo` | `ingresos_vehiculo` | Entrada con procedencia, observación |
| `SalidaVehiculo` | `salidas_vehiculo` | Salida vinculada 1:1 a ingreso |
| `FotoIngresoVehiculo` | `fotos_ingreso_vehiculo` | Fotos solo PLANTA con observación |

### Contenedores
| Modelo | Tabla | Descripción |
|--------|-------|-------------|
| `Contenedor` | `contenedores` | Tracto + Carreta + Marca |
| `IngresoContenedor` | `ingresos_contenedor` | Entrada de contenedor |
| `SalidaContenedor` | `salidas_contenedor` | Salida con producto, naviera, nave |
| `Precinto` | `precintos` | SUNSHINE / APHIS / SENASA |
| `GuiaRemision` | `guias_remision` | Número único por sistema |

## ⚙️ Reglas de Negocio (En BD via Triggers)

1. **Visita única**: Un vehículo/contenedor solo puede tener un ingreso `DENTRO` a la vez (índice parcial)
2. **Estado automático**: Al insertar salida → ingreso pasa a `SALIO`; al borrar salida → vuelve a `DENTRO`
3. **Validación temporal**: `salido_en >= ingresado_en`
4. **Vínculo inmutable**: No se puede cambiar `id_ingreso` de una salida
5. **Fotos solo PLANTA**: Requieren categoría `PLANTA` + `observacion_condicion` no vacía
6. **Observación protegida**: No se puede borrar si el ingreso tiene fotos

## 🔧 Uso en FastAPI

```python
# main.py
from fastapi import FastAPI, Depends
from database import init_db, close_db, get_async_session
from models import Vehiculo, IngresoVehiculo
from schemas import VehiculoCreate, VehiculoRead, IngresoVehiculoCreate
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

app = FastAPI(title="Sunshine Export API", lifespan=lifespan)

async def lifespan(app: FastAPI):
    await init_db()
    yield
    await close_db()

@app.post("/vehiculos", response_model=VehiculoRead)
async def crear_vehiculo(data: VehiculoCreate, session: AsyncSession = Depends(get_async_session)):
    vehiculo = Vehiculo(**data.model_dump())
    session.add(vehiculo)
    await session.flush()
    return vehiculo

@app.post("/ingresos/vehiculo", response_model=IngresoVehiculoRead)
async def registrar_ingreso(data: IngresoVehiculoCreate, session: AsyncSession = Depends(get_async_session)):
    ingreso = IngresoVehiculo(**data.model_dump())
    session.add(ingreso)
    await session.flush()
    return ingreso
```

## 📊 Diagrama ER

Ver [`ER_DIAGRAM.md`](ER_DIAGRAM.md) - Renderizable en:
- GitHub / GitLab
- VS Code (extensión Markdown Preview Mermaid)
- Notion, Obsidian, HackMD
- [Mermaid Live Editor](https://mermaid.live)

## 🗃️ Migraciones (Producción)

```bash
# Inicializar Alembic (una vez)
alembic init -t async alembic

# Configurar alembic/env.py para usar models.Base.metadata
# Luego:
alembic revision --autogenerate -m "Initial schema"
alembic upgrade head
```

## 🧪 Testing

```bash
pytest -v --asyncio-mode=auto
```

## 📝 Licencia

Uso interno - SUNSHINE EXPORT S.A.C.
# Importar movimientos históricos de LogiContainer

El importador conserva las fechas, horas, choferes, brevetes, placas, guías, carga, destino, observaciones y estado del Excel. Si la hoja no incluye código de contenedor, lo deja vacío y la aplicación lo muestra como **Sin dato**; el formulario para movimientos nuevos sigue exigiendo seleccionar un contenedor.

Con PostgreSQL disponible y las dependencias instaladas, ejecuta desde la raíz del proyecto:

```powershell
alembic upgrade head
py -3.14 scripts/import_logicontainer_excel.py "C:\ruta\contenedores.xlsx" --dry-run
py -3.14 scripts/import_logicontainer_excel.py "C:\ruta\contenedores.xlsx" --apply
```

La simulación y la importación evitan volver a insertar movimientos idénticos ya existentes. La importación se ejecuta en una transacción.
