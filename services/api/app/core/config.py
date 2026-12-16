"""Central settings. All credentials come from environment variables."""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_ROOT_ENV = Path(__file__).resolve().parents[4] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", str(_ROOT_ENV)), extra="ignore")

    app_env: str = "development"  # development | staging | production
    app_name: str = "AaKaro AI API"
    app_version: str = "0.1.0"
    log_level: str = "INFO"
    database_url: str = "postgresql+psycopg://aakaro:CHANGE_ME@localhost:5432/aakaro_dev"
    redis_url: str = "redis://localhost:6379/0"
    cors_allowed_origins: str = "http://localhost:3000"

    # Sessions and account security
    session_cookie_name: str = "aakaro_session"
    session_ttl_hours: int = 12
    password_reset_ttl_minutes: int = 30
    max_failed_logins: int = 5
    lockout_minutes: int = 15

    # Uploads (formats and limits are configurable, not hard-coded)
    allowed_image_types: str = "image/jpeg,image/png"
    max_upload_bytes: int = 10 * 1024 * 1024
    max_images_per_case: int = 5
    min_image_side_px: int = 400
    max_image_pixels: int = 50_000_000

    # Payments (sandbox only; a real provider adapter must be written and approved)
    payment_provider: str = "sandbox"
    payment_webhook_secret: str = ""
    payment_pending_ttl_minutes: int = 60

    # Storage / scanning / AI
    storage_backend: str = "local"  # only "local" (development) exists so far
    storage_local_root: str = ".local-storage"
    malware_scan_required: bool = False  # always enforced outside development
    ai_mode: str = "mock"  # mock | live
    ai_providers: str = ""  # live mode only, e.g. "gemini,openai" (no live adapter exists yet)

    @property
    def allowed_types(self) -> set[str]:
        return {t.strip() for t in self.allowed_image_types.split(",") if t.strip()}

    @property
    def scan_enforced(self) -> bool:
        return self.malware_scan_required or self.app_env != "development"

    @property
    def cookie_secure(self) -> bool:
        return self.app_env != "development"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip() for o in self.cors_allowed_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
