"""Rotas do XML Studio (geracao e validacao NT 2026.005)."""

from __future__ import annotations

from fastapi import APIRouter, Response

from ..models import (
    XmlGenerateRequest,
    XmlGenerateResponse,
    XmlValidateRequest,
    XmlValidateResponse,
)
from ..rfb_service import rfb_service

router = APIRouter(prefix="/api/xml-studio", tags=["XML Studio"])


@router.post("/generate", response_model=XmlGenerateResponse)
async def generate_xml(payload: XmlGenerateRequest, response: Response) -> XmlGenerateResponse:
    result = await rfb_service.gerar_xml(payload)
    response.headers["X-RFB-Engine-Mode"] = result.engineMode
    return result


@router.post("/validate", response_model=XmlValidateResponse)
async def validate_xml(payload: XmlValidateRequest, response: Response) -> XmlValidateResponse:
    result = await rfb_service.validar_xml(payload)
    response.headers["X-RFB-Engine-Mode"] = result.engineMode
    return result
