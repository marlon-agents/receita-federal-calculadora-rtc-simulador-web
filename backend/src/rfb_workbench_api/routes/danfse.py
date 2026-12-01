"""Rotas do DANFSe Studio (geracao de PDF real com stc e canhoto)."""

from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import Response

from ..presets import SAMPLE_NFSE_XML
from ..rfb_service import rfb_service

router = APIRouter(prefix="/api/danfse", tags=["DANFSe Studio"])


@router.get("/sample")
async def get_sample_xml() -> dict[str, str]:
    return {"filename": "nfse_padrao_nacional_lc214.xml", "xml": SAMPLE_NFSE_XML}


@router.post("/pdf")
async def generate_danfse_pdf(
    request: Request,
    stc: int = Query(default=0, ge=0, le=2, description="0=Normal, 1=Cancelada, 2=Substituida"),
    canhoto: bool = Query(default=False, description="Incluir canhoto destacavel no PDF"),
) -> Response:
    content_type = (request.headers.get("content-type") or "").lower()
    raw_body = await request.body()

    if "application/json" in content_type:
        try:
            data = json.loads(raw_body.decode("utf-8"))
        except Exception as exc:
            raise HTTPException(status_code=422, detail=f"JSON invalido: {exc}") from exc
        xml_str = str(data.get("xml", ""))
        stc = int(data.get("stc", stc))
        canhoto = bool(data.get("canhoto", canhoto))
    else:
        xml_str = raw_body.decode("utf-8", errors="replace")

    if stc not in (0, 1, 2):
        raise HTTPException(status_code=422, detail="Parametro 'stc' deve ser 0 (Normal), 1 (Cancelada) ou 2 (Substituida).")

    pdf_bytes, engine_mode = await rfb_service.gerar_danfse_pdf(xml_str, stc=stc, canhoto=canhoto)
    filename = f"danfse-stc{stc}{'-canhoto' if canhoto else ''}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'inline; filename="{filename}"',
            "X-RFB-Engine-Mode": engine_mode,
        },
    )
