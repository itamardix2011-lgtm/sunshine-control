import pytest
from pydantic import ValidationError
from sqlalchemy.engine import make_url

from config import Settings


def test_database_urls_preserve_password_and_ssl_settings():
    settings = Settings(
        database_url="postgresql://db_user:test-password@db.example.com:5432/app",
        database_ssl=True,
    )

    async_url = make_url(settings.database_url_async)
    sync_url = make_url(settings.database_url_sync)

    assert async_url.password == "test-password"
    assert async_url.drivername == "postgresql+asyncpg"
    assert sync_url.password == "test-password"
    assert sync_url.drivername == "postgresql+psycopg"
    assert sync_url.query["sslmode"] == "require"


def test_development_settings_allow_local_defaults():
    settings = Settings(environment="development", db_create_tables=True, debug=True)
    assert settings.environment == "development"


def test_production_rejects_debug_mode():
    with pytest.raises(ValidationError, match="DEBUG"):
        Settings(
            environment="production",
            debug=True,
            db_create_tables=False,
            secret_key="this-is-a-production-secret-with-more-than-32-characters",
        )


def test_production_rejects_create_tables():
    with pytest.raises(ValidationError, match="DB_CREATE_TABLES"):
        Settings(
            environment="production",
            debug=False,
            db_create_tables=True,
            secret_key="this-is-a-production-secret-with-more-than-32-characters",
        )


def test_production_rejects_insecure_secret():
    with pytest.raises(ValidationError, match="SECRET_KEY"):
        Settings(
            environment="production",
            debug=False,
            db_create_tables=False,
            secret_key="change-me-in-production-min-32-chars",
        )


def test_public_registration_is_enabled_in_production_by_default():
    settings = Settings(
        environment="production",
        debug=False,
        db_create_tables=False,
        secret_key="this-is-a-production-secret-with-more-than-32-characters",
    )

    assert settings.public_registration_enabled is True


def test_public_registration_can_be_disabled_explicitly():
    settings = Settings(
        environment="production",
        debug=False,
        db_create_tables=False,
        secret_key="this-is-a-production-secret-with-more-than-32-characters",
        allow_public_registration=False,
    )

    assert settings.public_registration_enabled is False


def test_public_registration_is_enabled_in_development():
    settings = Settings(environment="development")

    assert settings.public_registration_enabled is True
