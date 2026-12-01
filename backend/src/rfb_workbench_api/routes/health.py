"""Rota de healthcheck e diagnostico do motor hibrido."""

from __future__ import annotations

from fastapi import APIRouter, Query, Response

from ..models import HealthResponse
from ..rfb_service import rfb_service

router = APIRouter(prefix="/api", tags=["Health"])


@router.get("/health", response_model=HealthResponse)
async def get_health(
    response: Response,
    force: bool = Query(default=False, description="Forca nova sondagem aos servicos RFB"),
) -> HealthResponse:
    health = await rfb_service.get_health(force_probe=force)
    response.headers["X-RFB-Engine-Mode"] = health.activeEngine
    return health
