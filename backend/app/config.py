"""Environment-based configuration. Values come from environment variables or a
.env file (see .env.example). No secrets or passwords are written in the code."""
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_prefix="TEXEYE_", extra="ignore")

    environment: str = "development"                 # development | test | production
    database_url: str = Field(..., description="e.g. postgresql+psycopg://user:pass@host:5432/texeye")

    # Sessions (NFR-SEC-04: idle time-out To Be Confirmed, so it is configurable)
    session_idle_minutes: int = 30
    session_absolute_hours: int = 12
    session_cookie_name: str = "texeye_session"
    cookie_secure: bool = False                      # must be True in production (HTTPS, NFR-SEC-03)

    # Password rules (UC-29: To Be Confirmed, so configurable)
    password_min_length: int = 8

    # Web origins allowed to call the API with cookies (comma separated)
    cors_origins: str = "http://localhost:5173"

    # Quality values are To Be Confirmed with the mill (UC-11). While False the UI labels
    # all defect types, point rules and grade limits as demonstration values.
    quality_values_confirmed: bool = False

    @field_validator("database_url")
    @classmethod
    def _use_psycopg3(cls, v: str) -> str:
        # Hosted Postgres providers hand out postgres:// or postgresql:// URLs; use the psycopg 3 driver.
        for prefix in ("postgres://", "postgresql://"):
            if v.startswith(prefix):
                return "postgresql+psycopg://" + v[len(prefix):]
        return v

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
