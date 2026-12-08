# Diagrama Entidad-Relación - SUNSHINE EXPORT S.A.C.

```mermaid
erDiagram
    %% =======================
    %% CATÁLOGOS
    %% =======================
    TIPOS_VEHICULO {
        BIGINT id_tipo_vehiculo PK
        VARCHAR nombre UK "CAMIONETA, CAMION"
    }
    
    CATEGORIAS_VEHICULO {
        BIGINT id_categoria PK
        VARCHAR nombre UK "PLANTA, INTERNO, EXTERNO"
    }
    
    NAVIERAS {
        BIGINT id_naviera PK
        VARCHAR nombre UK
    }
    
    TIPOS_NAVE {
        BIGINT id_tipo_nave PK
        VARCHAR nombre UK "Pack en frescos, Nave de congelados"
    }

    %% =======================
    %% PERSONAS Y VEHÍCULOS
    %% =======================
    CHOFERES {
        BIGINT id_chofer PK
        VARCHAR brevete UK
        VARCHAR nombres
        VARCHAR apellidos
    }
    
    VEHICULOS {
        BIGINT id_vehiculo PK
        BIGINT id_tipo_vehiculo FK
        BIGINT id_categoria FK
        VARCHAR placa UK
        VARCHAR marca
        VARCHAR modelo
    }

    %% =======================
    %% MOVIMIENTOS VEHÍCULO
    %% =======================
    INGRESOS_VEHICULO {
        BIGINT id_ingreso PK
        BIGINT id_vehiculo FK
        BIGINT id_chofer FK
        TIMESTAMPTZ ingresado_en
        VARCHAR procedencia
        TEXT observacion_condicion
        VARCHAR estado "DENTRO, SALIO"
    }
    
    SALIDAS_VEHICULO {
        BIGINT id_salida PK
        BIGINT id_ingreso FK UK
        BIGINT id_chofer FK
        TIMESTAMPTZ salido_en
        VARCHAR destino
        TEXT observacion
    }
    
    FOTOS_INGRESO_VEHICULO {
        BIGINT id_foto PK
        BIGINT id_ingreso FK
        VARCHAR ruta_archivo UK
        VARCHAR tipo_mime "jpeg, png, webp"
        INTEGER tamano_bytes
        CHAR hash_sha256
        TIMESTAMPTZ tomada_en
        VARCHAR registrada_por
    }

    %% =======================
    %% CONTENEDORES
    %% =======================
    CONTENEDORES {
        BIGINT id_contenedor PK
        VARCHAR placa_tracto
        VARCHAR placa_carreta
        VARCHAR marca_contenedor
        UK (placa_tracto, placa_carreta)
    }
    
    INGRESOS_CONTENEDOR {
        BIGINT id_ingreso PK
        BIGINT id_contenedor FK
        BIGINT id_chofer FK
        TIMESTAMPTZ ingresado_en
        TEXT observacion
        VARCHAR estado "DENTRO, SALIO"
    }
    
    SALIDAS_CONTENEDOR {
        BIGINT id_salida PK
        BIGINT id_ingreso FK UK
        TIMESTAMPTZ salido_en
        VARCHAR tipo_producto
        VARCHAR destino
        TEXT observacion
        BIGINT id_naviera FK
        BIGINT id_tipo_nave FK
    }
    
    PRECINTOS {
        BIGINT id_precinto PK
        BIGINT id_salida FK
        VARCHAR tipo "SUNSHINE, APHIS, SENASA"
        VARCHAR codigo
        UK (id_salida, tipo, codigo)
    }
    
    GUIAS_REMISION {
        BIGINT id_guia PK
        BIGINT id_salida FK
        VARCHAR numero UK
    }

    %% =======================
    %% RELACIONES
    %% =======================
    
    %% Catálogos -> Vehículos
    TIPOS_VEHICULO ||--o{ VEHICULOS : "tipo"
    CATEGORIAS_VEHICULO ||--o{ VEHICULOS : "categoria"
    
    %% Chofer -> Movimientos
    CHOFERES ||--o{ INGRESOS_VEHICULO : "conduce ingreso"
    CHOFERES ||--o{ SALIDAS_VEHICULO : "conduce salida"
    CHOFERES ||--o{ INGRESOS_CONTENEDOR : "conduce contenedor"
    
    %% Vehículo -> Ingresos
    VEHICULOS ||--o{ INGRESOS_VEHICULO : "tiene ingresos"
    
    %% Ingreso Vehículo <-> Salida Vehículo (1:1)
    INGRESOS_VEHICULO ||--|| SALIDAS_VEHICULO : "visita completa"
    
    %% Ingreso Vehículo -> Fotos (1:N)
    INGRESOS_VEHICULO ||--o{ FOTOS_INGRESO_VEHICULO : "tiene fotos"
    
    %% Contenedor -> Ingresos
    CONTENEDORES ||--o{ INGRESOS_CONTENEDOR : "tiene ingresos"
    
    %% Ingreso Contenedor <-> Salida Contenedor (1:1)
    INGRESOS_CONTENEDOR ||--|| SALIDAS_CONTENEDOR : "visita completa"
    
    %% Salida Contenedor -> Naviera (N:1)
    NAVIERAS ||--o{ SALIDAS_CONTENEDOR : "naviera"
    
    %% Salida Contenedor -> Tipo Nave (N:1)
    TIPOS_NAVE ||--o{ SALIDAS_CONTENEDOR : "tipo nave"
    
    %% Salida Contenedor -> Precintos (1:N)
    SALIDAS_CONTENEDOR ||--o{ PRECINTOS : "tiene precintos"
    
    %% Salida Contenedor -> Guías (1:N)
    SALIDAS_CONTENEDOR ||--o{ GUIAS_REMISION : "tiene guías"
```

---

## Índices Clave

| Tabla | Índice | Tipo | Propósito |
|-------|--------|------|-----------|
| `ingresos_vehiculo` | `uq_ingreso_vehiculo_abierto` | Parcial Unique | Un solo ingreso `DENTRO` por vehículo |
| `ingresos_contenedor` | `uq_ingreso_contenedor_abierto` | Parcial Unique | Un solo ingreso `DENTRO` por contenedor |
| `vehiculos` | `ix_vehiculos_tipo_categoria` | Compuesto | Filtros por tipo + categoría |
| `*_fecha` | Varios | DESC | Consultas temporales recientes primero |

---

## Reglas de Negocio (Triggers)

| Trigger | Tabla | Acción | Validación |
|---------|-------|--------|------------|
| `tr_estado_salida_vehiculo` | `salidas_vehiculo` | INSERT/DELETE | Cambia estado ingreso a `SALIO`/`DENTRO`; valida `salido_en >= ingresado_en` |
| `tr_estado_salida_contenedor` | `salidas_contenedor` | INSERT/DELETE | Igual para contenedores |
| `tr_proteger_vinculo_salida` | `salidas_*` | UPDATE `id_ingreso` | Impide cambiar el ingreso vinculado |
| `tr_foto_solo_planta` | `fotos_ingreso_vehiculo` | INSERT/UPDATE | Solo vehículos categoría `PLANTA` con `observacion_condicion` |
| `tr_observacion_con_fotos` | `ingresos_vehiculo` | UPDATE `observacion_condicion` | No permite borrar observación si hay fotos |

---

## Vistas de Estado Actual

```sql
-- Estado de vehículos (DENTRO/FUERA)
vw_estado_vehiculos

-- Estado de contenedores (DENTRO/FUERA)  
vw_estado_contenedores

-- Fotos con placa, fecha, chofer
vw_fotos_ingreso_planta
```

---

## Datos Iniciales (Seeds)

```sql
INSERT INTO tipos_vehiculo (nombre) VALUES ('CAMIONETA'), ('CAMION');
INSERT INTO categorias_vehiculo (nombre) VALUES ('PLANTA'), ('INTERNO'), ('EXTERNO');
INSERT INTO tipos_nave (nombre) VALUES ('Pack en frescos'), ('Nave de congelados');
```