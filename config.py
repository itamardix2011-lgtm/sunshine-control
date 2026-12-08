"""
Configuración centralizada con Pydantic Settings
"""
from functools import lru_cache
from pydantic import PostgresDsn, computed_field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import Optional
from sqlalchemy.engine import make_url


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )
    
    # App
    app_name: str = "Sunshine Export API"
    app_version: str = "2.0.0"
    debug: bool = False
    environment: str = "development"  # development, staging, production
    
    # Database - Async (asyncpg on Windows and Linux)
    postgres_host: str = "localhost"
    postgres_port: int = 5433
    postgres_user: str = "sunshine_user"
    postgres_password: str = "sunshine_pass"
    postgres_db: str = "sunshine_db"
    # If set, DATABASE_URL takes precedence over the local POSTGRES_* settings.
    # This supports managed PostgreSQL providers such as Supabase.
    database_url: Optional[str] = None
    database_ssl: bool = False
    db_disable_statement_cache: bool = False

    def _database_url(self, driver: str, *, sync_sslmode: bool = False) -> str:
        if self.database_url and self.database_url.strip():
            url = make_url(self.database_url.strip())
            if url.drivername in {"postgres", "postgresql"}:
                url = url.set(drivername=driver)
            elif "+" not in url.drivername:
                url = url.set(drivername=driver)
            else:
                url = url.set(drivername=driver)
            query = dict(url.query)
            # asyncpg uses its `ssl` connect argument; psycopg/Alembic use sslmode.
            query.pop("sslmode", None)
            # Supabase connection examples may include this legacy hint, but
            # asyncpg and psycopg reject it as a connection parameter. Pooler
            # behavior is configured through DB_DISABLE_STATEMENT_CACHE.
            query.pop("pgbouncer", None)
            if sync_sslmode and self.database_ssl:
                query["sslmode"] = "require"
            return url.set(query=query).render_as_string(hide_password=False)

        return str(PostgresDsn.build(
            scheme=driver,
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            path=self.postgres_db,
        ))
    
    @computed_field
    @property
    def database_url_async(self) -> str:
        return self._database_url("postgresql+asyncpg")
    
    @computed_field
    @property
    def database_url_sync(self) -> str:
        return self._database_url("postgresql+psycopg", sync_sslmode=True)

    @computed_field
    @property
    def public_registration_enabled(self) -> bool:
        if self.allow_public_registration is not None:
            return self.allow_public_registration
        return True
    
    # Pool settings
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_echo: bool = False
    db_create_tables: bool = True  # Solo para dev; en prod usar Alembic
    
    # Security
    secret_key: str = "change-me-in-production-min-32-chars"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    # El registro público siempre crea cuentas de rol "vigilancia".
    # Set ALLOW_PUBLIC_REGISTRATION=false to disable self-registration.
    allow_public_registration: bool | None = None
    
    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    # Logging
    log_level: str = "INFO"
    log_format: str = "json"  # json, console
    
    # File storage (para fotos)
    storage_type: str = "local"  # local, supabase, s3, minio
    storage_local_path: str = "./storage/fotos"
    supabase_url: Optional[str] = None
    supabase_service_role_key: Optional[str] = None
    supabase_storage_bucket: str = "fotos-vehiculos"
    storage_s3_bucket: Optional[str] = None
    storage_s3_region: Optional[str] = None
    storage_s3_access_key: Optional[str] = None
    storage_s3_secret_key: Optional[str] = None

    # SMTP para recuperación de contraseña (opcional en desarrollo)
    smtp_host: Optional[str] = None
    smtp_port: int = 587
    smtp_user: Optional[str] = None
    smtp_password: Optional[str] = None
    smtp_from: Optional[str] = None
    smtp_use_tls: bool = True
    frontend_base_url: str = "http://localhost:5173"

    # Optional OpenAI-compatible model for the in-app help assistant.
    ai_api_key: Optional[str] = None
    ai_base_url: str = "https://api.openai.com/v1"
    ai_model: str = "gpt-4o-mini"
    ai_timeout_seconds: int = 20

    @model_validator(mode="after")
    def validate_environment_security(self):
        environment = self.environment.strip().lower()
        if environment not in {"development", "staging", "production"}:
            raise ValueError("ENVIRONMENT debe ser development, staging o production")

        if environment == "production":
            insecure_secrets = {
                "",
                "change-me-in-production-min-32-chars",
                "replace-with-a-random-secret-of-at-least-32-characters",
            }
            if len(self.secret_key.strip()) < 32 or self.secret_key in insecure_secrets:
                raise ValueError("SECRET_KEY debe tener al menos 32 caracteres y ser única")
            if self.debug:
                raise ValueError("DEBUG debe ser false en producción")
            if self.db_create_tables:
                raise ValueError("DB_CREATE_TABLES debe ser false en producción")
        if self.storage_type.strip().lower() == "supabase":
            if not self.supabase_url or not self.supabase_service_role_key:
                raise ValueError("SUPABASE_URL y SUPABASE_SERVICE_ROLE_KEY son obligatorios con STORAGE_TYPE=supabase")
        return self


def get_settings() -> Settings:
    # No cache in development to allow env file changes without restart
    settings = Settings()
    if settings.environment == "development":
        return settings
    # Cache in production
    if not hasattr(get_settings, "_cached"):
        get_settings._cached = settings
    return get_settings._cached


settings = get_settings()
