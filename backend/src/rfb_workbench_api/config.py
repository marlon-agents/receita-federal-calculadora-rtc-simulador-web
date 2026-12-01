"""Configurações do RFB RTC Workbench Backend BFF."""

from __future__ import annotations

from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Variáveis de ambiente suportadas pelo BFF."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    rfb_mode: Literal["auto", "live", "sandbox"] = "auto"
    rfb_gateway_url: str | None = None
    rfb_regime_regular_url: str = "http://localhost:8080/api/calculadora"
    rfb_simples_nacional_url: str = "http://localhost:8082/api"
    rfb_danfse_url: str = "http://localhost:8081"
    rfb_http_timeout: float = 5.0
    rfb_probe_timeout: float = 0.35
    rfb_probe_cache_ttl: float = 15.0
    port: int = 8020
    host: str = "0.0.0.0"
    cors_origins: list[str] = ["*"]


settings = Settings()
