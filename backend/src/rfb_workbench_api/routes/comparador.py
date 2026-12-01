"""Rotas do Comparador Regime Geral vs Simples Nacional."""

from __future__ import annotations

from fastapi import APIRouter, Response

from ..models import (
    ComparadorRequest,
    ComparadorResponse,
    RegimeGeralResponse,
    SimplesNacionalResponse,
)
from ..rfb_service import rfb_service

router = APIRouter(prefix="/api/comparador", tags=["Comparador"])


@router.post("/simular", response_model=ComparadorResponse)
async def simular_comparador(payload: ComparadorRequest, response: Response) -> ComparadorResponse:
    result = await rfb_service.simular_comparador(payload)
    response.headers["X-RFB-Engine-Mode"] = result.engineMode
    return result


@router.post("/regime-geral", response_model=RegimeGeralResponse)
async def calcular_regime_geral(payload: ComparadorRequest, response: Response) -> RegimeGeralResponse:
    result = await rfb_service.calcular_regime_geral(payload)
    response.headers["X-RFB-Engine-Mode"] = result.engineMode
    return result


@router.post("/simples-nacional", response_model=SimplesNacionalResponse)
async def calcular_simples_nacional(payload: ComparadorRequest, response: Response) -> SimplesNacionalResponse:
    result = await rfb_service.calcular_simples_nacional(payload)
    response.headers["X-RFB-Engine-Mode"] = result.engineMode
    return result
