import pytest

from fincore.core.config import Settings


def production_settings(**overrides: object) -> Settings:
    values: dict[str, object] = {
        "env": "production",
        "database_url": "postgresql+psycopg://fincore:secret@db:5432/fincore",
        "jwt_secret": "a-unique-production-secret-with-more-than-32-bytes",
        "provider_mode": "stripe",
        "cors_origins": ["https://ledger.example.com"],
        "allowed_hosts": ["ledger.example.com"],
    }
    values.update(overrides)
    return Settings(**values)


def test_production_settings_accept_explicit_secure_configuration() -> None:
    settings = production_settings()

    assert settings.env == "production"
    assert settings.provider_mode == "stripe"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("jwt_secret", "development-only-secret-change-me-32-chars"),
        ("provider_mode", "development"),
        ("database_url", "sqlite:///./fincore.db"),
        ("cors_origins", ["*"]),
        ("allowed_hosts", ["*"]),
    ],
)
def test_production_settings_fail_closed_on_insecure_defaults(field: str, value: object) -> None:
    with pytest.raises(ValueError):
        production_settings(**{field: value})
