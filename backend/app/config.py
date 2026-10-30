"""Application settings loaded from environment / backend/.env (TSD §3)."""

from __future__ import annotations

from datetime import date
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent

WEIGHT_KEYS = ("ml", "anomaly", "external", "network")


def parse_weights(raw: str) -> dict[str, float]:
    """Parse ``ml=0.55,anomaly=0.15,...`` into a validated dict."""
    weights: dict[str, float] = {}
    for part in raw.split(","):
        if not part.strip():
            continue
        key, sep, value = part.partition("=")
        if not sep:
            raise ValueError(f"RISK_WEIGHTS entry '{part}' must look like key=value")
        weights[key.strip()] = float(value)
    if set(weights) != set(WEIGHT_KEYS):
        raise ValueError(f"RISK_WEIGHTS must define exactly {', '.join(WEIGHT_KEYS)}")
    if any(v < 0 for v in weights.values()):
        raise ValueError("RISK_WEIGHTS must be non-negative")
    if abs(sum(weights.values()) - 1.0) > 1e-6:
        raise ValueError("RISK_WEIGHTS must sum to 1")
    return weights


def parse_cutoffs(raw: str) -> tuple[float, float, float]:
    parts = [float(p) for p in raw.split(",") if p.strip()]
    if len(parts) != 3:
        raise ValueError("RISK_BAND_CUTOFFS must have exactly three values")
    a, b, c = parts
    if not (0 < a < b < c < 100):
        raise ValueError("RISK_BAND_CUTOFFS must be strictly increasing within (0, 100)")
    return (a, b, c)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"), env_file_encoding="utf-8", extra="ignore"
    )

    app_env: Literal["dev", "test", "demo"] = "dev"
    database_url: str = "sqlite:///./data/app.db"
    demo_as_of_date: date = date(2026, 9, 30)
    seed: int = 42
    delay_threshold_days: int = Field(default=2, ge=0, le=30)
    risk_weights: str = "ml=0.55,anomaly=0.15,external=0.15,network=0.15"
    risk_band_cutoffs: str = "45,60,75"
    external_signals_mode: Literal["fixture", "live"] = "fixture"
    external_timeout_seconds: float = Field(default=3.0, gt=0, le=30)
    open_meteo_base_url: str = "https://api.open-meteo.com/v1/forecast"
    artifacts_dir: str = "./artifacts"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    log_level: str = "INFO"
    max_upload_bytes: int = Field(default=1_048_576, gt=0)
    max_upload_rows: int = Field(default=5000, gt=0)
    serve_frontend: bool = True
    anomaly_z_threshold: float = Field(default=3.5, gt=0)
    cold_chain_min_c: float = 2.0
    cold_chain_max_c: float = 8.0

    @field_validator("risk_weights")
    @classmethod
    def _validate_weights(cls, v: str) -> str:
        parse_weights(v)
        return v

    @field_validator("risk_band_cutoffs")
    @classmethod
    def _validate_cutoffs(cls, v: str) -> str:
        parse_cutoffs(v)
        return v

    @field_validator("cors_origins")
    @classmethod
    def _validate_cors(cls, v: str) -> str:
        if "*" in v:
            raise ValueError("CORS_ORIGINS must not contain '*'")
        return v

    @model_validator(mode="after")
    def _validate_cold_chain(self) -> Settings:
        if self.cold_chain_min_c >= self.cold_chain_max_c:
            raise ValueError("COLD_CHAIN_MIN_C must be below COLD_CHAIN_MAX_C")
        return self

    @property
    def weights(self) -> dict[str, float]:
        return parse_weights(self.risk_weights)

    @property
    def cutoffs(self) -> tuple[float, float, float]:
        return parse_cutoffs(self.risk_band_cutoffs)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def artifacts_path(self) -> Path:
        p = Path(self.artifacts_dir)
        return p if p.is_absolute() else (BACKEND_DIR / p).resolve()

    @property
    def resolved_database_url(self) -> str:
        """Resolve relative sqlite paths against backend/ so cwd does not matter."""
        prefix = "sqlite:///"
        url = self.database_url
        if url.startswith(prefix) and not url.startswith(prefix + "/"):
            rel = url[len(prefix) :]
            if rel != ":memory:":
                path = (BACKEND_DIR / rel).resolve()
                path.parent.mkdir(parents=True, exist_ok=True)
                return prefix + str(path)
        return url


@lru_cache
def get_settings() -> Settings:
    return Settings()
