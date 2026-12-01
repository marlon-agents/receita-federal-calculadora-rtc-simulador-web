"""Aplicacao principal FastAPI do RFB RTC Workbench Backend BFF."""

from __future__ import annotations

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import __version__
from .config import settings
from .routes import (
    base_unificada_router,
    comparador_router,
    dados_abertos_router,
    danfse_router,
    health_router,
    presets_router,
    xml_studio_router,
)


def create_app() -> FastAPI:
    app = FastAPI(
        title="RFB RTC Workbench API",
        description=(
            "Backend BFF hibrido (auto|live|sandbox) para simulacao visual da Reforma Tributaria "
            "Brasileira (LC 214/2025 & NT 2026.005) integrando os 3 repositorios oficiais da Receita Federal."
        ),
        version=__version__,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-RFB-Engine-Mode", "Content-Disposition"],
    )

    app.include_router(health_router)
    app.include_router(presets_router)
    app.include_router(comparador_router)
    app.include_router(base_unificada_router)
    app.include_router(dados_abertos_router)
    app.include_router(xml_studio_router)
    app.include_router(danfse_router)

    @app.get("/")
    async def root() -> dict[str, str]:
        return {
            "service": "rfb-rtc-workbench-api",
            "version": __version__,
            "docs": "/docs",
            "health": "/api/health",
        }

    return app


app = create_app()


def run() -> None:
    uvicorn.run(
        "rfb_workbench_api.main:app",
        host=settings.host,
        port=settings.port,
        reload=False,
    )


if __name__ == "__main__":
    run()
