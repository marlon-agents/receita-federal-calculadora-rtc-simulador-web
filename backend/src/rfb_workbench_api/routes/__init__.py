"""Rotas modulares do RFB RTC Workbench API."""

from .base_unificada import router as base_unificada_router
from .comparador import router as comparador_router
from .dados_abertos import router as dados_abertos_router
from .danfse import router as danfse_router
from .health import router as health_router
from .presets import router as presets_router
from .xml_studio import router as xml_studio_router

__all__ = [
    "base_unificada_router",
    "comparador_router",
    "dados_abertos_router",
    "danfse_router",
    "health_router",
    "presets_router",
    "xml_studio_router",
]
