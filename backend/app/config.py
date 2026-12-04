"""Environment-driven application settings.

The legacy Flask application keeps its own configuration. The FastAPI service
uses this module so secrets, storage paths, limits, and database URLs are not
scattered through route handlers.
"""
import os
from dataclasses import dataclass
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "ACT Forensics")
    app_env: str = os.getenv("APP_ENV", "development")
    secret_key: str = os.getenv("SECRET_KEY", "")
    database_url: str = os.getenv(
        "DATABASE_URL", "sqlite:///./data/act_forensics_backend.db"
    )
    legacy_database_path: Path = PROJECT_ROOT / os.getenv(
        "LEGACY_DATABASE_PATH", "data/act_forensics.db"
    )
    storage_root: Path = PROJECT_ROOT / os.getenv("STORAGE_ROOT", "storage")
    supabase_url: str = os.getenv("SUPABASE_URL", "").rstrip("/")
    supabase_service_role_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    supabase_storage_bucket: str = os.getenv("SUPABASE_STORAGE_BUCKET", "act-evidence")
    max_upload_bytes: int = _int_env("MAX_UPLOAD_BYTES", 50 * 1024 * 1024)
    max_scanner_response_bytes: int = _int_env("MAX_SCANNER_RESPONSE_BYTES", 2 * 1024 * 1024)
    scanner_timeout_seconds: int = _int_env("SCANNER_TIMEOUT_SECONDS", 10)
    allowed_origins: tuple[str, ...] = tuple(
        value.strip()
        for value in os.getenv(
            "ALLOWED_ORIGINS",
            "http://127.0.0.1:3000,http://localhost:3000,http://127.0.0.1:5173,http://localhost:5173,http://127.0.0.1:5175,http://localhost:5175",
        ).split(",")
        if value.strip()
    )
    bootstrap_admin_username: str = os.getenv("BOOTSTRAP_ADMIN_USERNAME", "")
    bootstrap_admin_password: str = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() in {"production", "prod"}

    @property
    def object_storage_enabled(self) -> bool:
        return bool(self.supabase_url and self.supabase_service_role_key and self.supabase_storage_bucket)

    def ensure_directories(self) -> None:
        for relative in ("evidence", "uploads", "temporary"):
            (self.storage_root / relative).mkdir(parents=True, exist_ok=True)
        (PROJECT_ROOT / "data").mkdir(parents=True, exist_ok=True)


settings = Settings()
