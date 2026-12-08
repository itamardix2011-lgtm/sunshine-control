-- Extensiones útiles para Sunshine
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";
CREATE EXTENSION IF NOT EXISTS "pg_trgm";  -- búsqueda difusa en placas, nombres
CREATE EXTENSION IF NOT EXISTS "btree_gin"; -- índices GIN en columnas escalares