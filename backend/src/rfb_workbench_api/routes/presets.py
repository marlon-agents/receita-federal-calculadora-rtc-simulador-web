"""Rotas de presets brasileiros (1-click) e XML NFS-e de exemplo."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from ..models import PresetSummary
from ..presets import PRESETS_BY_ID, PRESETS_LIST, SAMPLE_NFSE_XML

router = APIRouter(prefix="/api/presets", tags=["Presets"])


@router.get("", response_model=list[PresetSummary])
async def list_presets() -> list[PresetSummary]:
    return PRESETS_LIST


@router.get("/sample-nfse-xml")
async def get_sample_nfse_xml() -> dict[str, str]:
    return {"filename": "nfse_exemplo_lc214.xml", "xml": SAMPLE_NFSE_XML}


@router.get("/{preset_id}", response_model=PresetSummary)
async def get_preset(preset_id: str) -> PresetSummary:
    preset = PRESETS_BY_ID.get(preset_id)
    if preset is None:
        raise HTTPException(status_code=404, detail=f"Preset '{preset_id}' nao encontrado.")
    return preset
