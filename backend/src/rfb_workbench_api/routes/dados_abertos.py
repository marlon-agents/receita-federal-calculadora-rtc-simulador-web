"""Rotas do Explorador de Dados Abertos (LC 214/2025 & NT 2026.005)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Response

from ..rfb_service import rfb_service

router = APIRouter(prefix="/api/dados-abertos", tags=["Dados Abertos"])


@router.get("/resumo")
async def get_resumo() -> dict[str, Any]:
    return rfb_service.resumo_dados_abertos()


@router.get("/{categoria}")
async def get_categoria(
    categoria: str,
    response: Response,
    q: str | None = Query(default=None, description="Filtro de busca livre"),
) -> dict[str, Any]:
    data = rfb_service.listar_dados_abertos(categoria, query=q)
    response.headers["X-RFB-Engine-Mode"] = data.get("engineMode", "sandbox")
    return data
