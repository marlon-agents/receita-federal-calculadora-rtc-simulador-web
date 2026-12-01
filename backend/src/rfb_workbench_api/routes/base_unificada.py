"""Rotas do Calculador de Base Unificada (2026-2033)."""

from __future__ import annotations

from fastapi import APIRouter, Response

from ..models import BaseUnificadaRequest, BaseUnificadaResponse
from ..rfb_service import rfb_service

router = APIRouter(prefix="/api/base-unificada", tags=["Base Unificada"])


@router.post("/calcular", response_model=BaseUnificadaResponse)
async def calcular_base_unificada(payload: BaseUnificadaRequest, response: Response) -> BaseUnificadaResponse:
    result = await rfb_service.calcular_base_unificada(payload)
    response.headers["X-RFB-Engine-Mode"] = result.engineMode
    return result
