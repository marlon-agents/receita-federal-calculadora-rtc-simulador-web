"""Testes abrangentes do Backend BFF RFB RTC Workbench (LC 214/2025 & NT 2026.005)."""

from __future__ import annotations

import os
import pytest
from fastapi.testclient import TestClient

# Garante execucao deterministica e rapida em sandbox durante os testes unitarios
os.environ["RFB_MODE"] = "sandbox"

from rfb_workbench_api.config import settings
from rfb_workbench_api.main import app
from rfb_workbench_api.presets import PRESETS_BY_ID, SAMPLE_NFSE_XML
from rfb_workbench_api.rfb_service import rfb_service


@pytest.fixture(autouse=True)
def force_sandbox_mode() -> None:
    settings.rfb_mode = "sandbox"
    rfb_service.cfg.rfb_mode = "sandbox"
    rfb_service.cfg.rfb_regime_regular_url = "http://localhost:8080/api/calculadora"
    rfb_service.cfg.rfb_simples_nacional_url = "http://localhost:8082/api"
    rfb_service.cfg.rfb_danfse_url = "http://localhost:8081"
    rfb_service.cfg.rfb_probe_timeout = 0.35
    rfb_service.cfg.rfb_http_timeout = 5.0
    rfb_service._last_probe_ts = 0.0


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


# ---------------------------------------------------------------------------
# 1. Health & Presets
# ---------------------------------------------------------------------------


def test_health_endpoint(client: TestClient) -> None:
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.headers.get("x-rfb-engine-mode") == "sandbox"
    body = resp.json()
    assert body["status"] == "ok"
    assert body["activeEngine"] == "sandbox"
    assert "LC 214/2025" in body["engineBadge"]
    assert len(body["services"]) >= 3


def test_presets_list_and_detail(client: TestClient) -> None:
    resp = client.get("/api/presets")
    assert resp.status_code == 200
    presets = resp.json()
    ids = {p["id"] for p in presets}
    assert ids == {
        "operacao_mista_rfb",
        "saas_ti_fator_r",
        "cesta_basica_varejo",
        "bebidas_imposto_seletivo",
        "clinica_saude_reducao_60",
    }

    detail = client.get("/api/presets/operacao_mista_rfb")
    assert detail.status_code == 200
    assert len(detail.json()["payload"]["itens"]) == 4

    not_found = client.get("/api/presets/inexistente")
    assert not_found.status_code == 404


def test_sample_nfse_xml_endpoint(client: TestClient) -> None:
    resp = client.get("/api/presets/sample-nfse-xml")
    assert resp.status_code == 200
    data = resp.json()
    assert "<NFSe" in data["xml"]
    assert "<IBSCBS>" in data["xml"]


# ---------------------------------------------------------------------------
# 2. Regime Geral (LC 214/2025)
# ---------------------------------------------------------------------------


def test_regime_geral_operacao_mista_rfb(client: TestClient) -> None:
    payload = PRESETS_BY_ID["operacao_mista_rfb"].payload.model_dump()
    resp = client.post("/api/comparador/regime-geral", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert len(data["objetos"]) == 4

    # Item 1: Cesta Basica (-100%)
    item1 = data["objetos"][0]
    assert item1["estadoItem"] == "ISENTO_ALIQUOTA_ZERO"
    assert item1["tribCalc"]["reducaoAplicadaPct"] == 100.0
    assert item1["tribCalc"]["valorCBS"] == 0.0
    assert item1["tribCalc"]["valorIBSTotal"] == 0.0
    assert len(item1["memoriaCalculo"]) == 3

    # Item 2: Educacao (-60%)
    item2 = data["objetos"][1]
    assert item2["estadoItem"] == "CALCULADO"
    assert item2["tribCalc"]["reducaoAplicadaPct"] == 60.0
    assert item2["tribCalc"]["aliquotaEfetivaCBS"] == pytest.approx(3.52, abs=0.01)
    assert item2["tribCalc"]["valorCBS"] == pytest.approx(2500.0 * 0.0352, abs=0.02)

    # Item 3: Imposto Seletivo integra a base de CBS e IBS (Art. 12 §1o V)
    item3 = data["objetos"][2]
    expected_is = round(1500.0 * 0.12 + 150.0 * 0.50, 2)  # 180 + 75 = 255.00
    assert item3["tribCalc"]["valorIS"] == expected_is
    assert item3["tribCalc"]["baseCalculoIBSCBS"] == pytest.approx(1500.0 + expected_is, abs=0.01)
    assert any(e["codigo"] == "REG-015" for e in item3["erros"])

    # Item 4: NCM 02013000 com cClassTrib 200035 -> REG-011
    item4 = data["objetos"][3]
    assert item4["estadoItem"] == "INCONSISTENCIA_ENTRADA"
    assert any(e["codigo"] == "REG-011" for e in item4["erros"])
    assert item4["tribCalc"]["reducaoAplicadaPct"] == 0.0


def test_regime_geral_cst_invalido_gera_reg001(client: TestClient) -> None:
    payload = PRESETS_BY_ID["clinica_saude_reducao_60"].payload.model_dump()
    payload["itens"][0]["cst"] = "999"
    resp = client.post("/api/comparador/regime-geral", json=payload)
    assert resp.status_code == 200
    obj0 = resp.json()["objetos"][0]
    assert obj0["estadoItem"] == "INCONSISTENCIA_ENTRADA"
    assert any(e["codigo"] == "REG-001" for e in obj0["erros"])


# ---------------------------------------------------------------------------
# 3. Simples Nacional & Comparador
# ---------------------------------------------------------------------------


def test_simples_nacional_fator_r_migracao_anexo_v_para_iii(client: TestClient) -> None:
    payload = PRESETS_BY_ID["saas_ti_fator_r"].payload.model_dump()
    resp_com_fator_r = client.post("/api/comparador/simples-nacional", json=payload)
    assert resp_com_fator_r.status_code == 200
    d_ok = resp_com_fator_r.json()
    assert d_ok["anexoOriginal"] == "V"
    assert d_ok["anexoAplicado"] == "III"
    assert d_ok["migradoPorFatorR"] is True
    assert any(d["codigo"] == "VSN-012" for d in d_ok["diagnosticos"])

    # Sem Fator R >= 28% permanece no Anexo V com carga mais alta
    payload["simplesConfig"]["fatorR"] = 0.20
    resp_sem_fator_r = client.post("/api/comparador/simples-nacional", json=payload)
    assert resp_sem_fator_r.status_code == 200
    d_v = resp_sem_fator_r.json()
    assert d_v["anexoAplicado"] == "V"
    assert d_v["migradoPorFatorR"] is False
    assert any(d["codigo"] == "VSN-013" for d in d_v["diagnosticos"])
    assert d_v["total"]["totalTributos"] > d_ok["total"]["totalTributos"]


def test_simples_nacional_sublimite_e_imposto_seletivo(client: TestClient) -> None:
    payload = PRESETS_BY_ID["bebidas_imposto_seletivo"].payload.model_dump()
    resp = client.post("/api/comparador/simples-nacional", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["impedimentoSublimite"] is True
    assert data["recolhePorFora"] is True
    assert data["total"]["valorIS"] > 0
    codes = {d["codigo"] for d in data["diagnosticos"]}
    assert "VSN-021" in codes
    assert "VSN-035" in codes


def test_simples_nacional_recolhe_por_fora_art41(client: TestClient) -> None:
    payload = PRESETS_BY_ID["saas_ti_fator_r"].payload.model_dump()
    payload["simplesConfig"]["recolhePorFora"] = True
    resp = client.post("/api/comparador/simples-nacional", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["recolhePorFora"] is True
    assert any(d["codigo"] == "VSN-030" for d in data["diagnosticos"])
    assert data["total"]["creditoTransferivelTotal"] > 0


def test_comparador_lado_a_lado_economia_e_chart(client: TestClient) -> None:
    payload = PRESETS_BY_ID["cesta_basica_varejo"].payload.model_dump()
    resp = client.post("/api/comparador/simular", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    # Com 3 itens de cesta basica (-100%), Regime Geral vence facilmente o Anexo I
    assert data["economia"]["melhorRegime"] == "REGIME_GERAL"
    assert data["economia"]["diferencaAbsoluta"] > 0
    assert len(data["composicaoPorTributo"]) == 5
    assert data["versaoLegislacao"] == "LC 214/2025 & NT 2026.005"


def test_comparador_clinica_saude_reducao_60(client: TestClient) -> None:
    payload = PRESETS_BY_ID["clinica_saude_reducao_60"].payload.model_dump()
    resp = client.post("/api/comparador/simular", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert data["regimeGeral"]["objetos"][0]["tribCalc"]["reducaoAplicadaPct"] == 60.0
    assert data["economia"]["melhorRegime"] == "REGIME_GERAL"


# ---------------------------------------------------------------------------
# 4. Base Unificada (Vigencia 2026-2033)
# ---------------------------------------------------------------------------


def test_base_unificada_2026_deduz_todos_tributos_por_dentro(client: TestClient) -> None:
    req = {
        "anoFatoGerador": 2026,
        "tipoDocumento": 55,
        "natureza": "bem",
        "vProd": 10000.0,
        "vFrete": 500.0,
        "vSeg": 100.0,
        "vOutro": 50.0,
        "vDesc": 150.0,
        "vIS": 400.0,
        "vPIS": 165.0,
        "vCOFINS": 760.0,
        "vICMS": 1800.0,
        "vFCP": 200.0,
    }
    resp = client.post("/api/base-unificada/calcular", json=req)
    assert resp.status_code == 200
    data = resp.json()
    # bruto = 10000 + 500 + 100 + 50 - 150 = 10500
    # deducoes 2026 = 165 + 760 + 1800 + 200 = 2925
    # baseIS = 10500 - 2925 = 7575; baseRG = 7575 + 400 = 7975
    assert data["valorBrutoOperacao"] == 10500.0
    assert data["deducoesAplicadasRG"] == 2925.0
    assert data["baseIS"] == 7575.0
    assert data["baseRG"] == 7975.0
    assert data["baseSN"] == 10500.0
    assert data["tributosIgnoradosPorVigencia"] == 0.0
    assert any(a["codigo"] == "VIG-2026-TESTE" for a in data["avisos"])


def test_base_unificada_2027_ignora_pis_cofins_com_aviso(client: TestClient) -> None:
    req = {
        "anoFatoGerador": 2027,
        "tipoDocumento": 55,
        "natureza": "bem",
        "vProd": 10000.0,
        "vFrete": 0.0,
        "vSeg": 0.0,
        "vOutro": 0.0,
        "vDesc": 0.0,
        "vIS": 300.0,
        "vPIS": 165.0,
        "vCOFINS": 760.0,
        "vICMS": 1800.0,
        "vFCP": 200.0,
    }
    resp = client.post("/api/base-unificada/calcular", json=req)
    assert resp.status_code == 200
    data = resp.json()
    assert data["deducoesAplicadasRG"] == 2000.0
    assert data["tributosIgnoradosPorVigencia"] == 925.0
    assert data["baseIS"] == 8000.0
    assert data["baseRG"] == 8300.0
    assert any(a["codigo"] == "VIG-2027-PISCOFINS" for a in data["avisos"])


def test_base_unificada_2030_transicao_e_2033_plena_vigencia(client: TestClient) -> None:
    base_req = {
        "tipoDocumento": 65,
        "natureza": "servico",
        "vProd": 10000.0,
        "vFrete": 100.0,
        "vSeg": 0.0,
        "vOutro": 0.0,
        "vDesc": 0.0,
        "vIS": 0.0,
        "vPIS": 100.0,
        "vCOFINS": 300.0,
        "vICMS": 1200.0,
        "vFCP": 100.0,
    }

    r2030 = client.post("/api/base-unificada/calcular", json={**base_req, "anoFatoGerador": 2030})
    assert r2030.status_code == 200
    d2030 = r2030.json()
    codes_2030 = {a["codigo"] for a in d2030["avisos"]}
    assert "VIG-2029-TRANSICAO" in codes_2030
    assert "VIG-SERV-ACESS" in codes_2030

    r2033 = client.post("/api/base-unificada/calcular", json={**base_req, "anoFatoGerador": 2033})
    assert r2033.status_code == 200
    d2033 = r2033.json()
    assert d2033["deducoesAplicadasRG"] == 0.0
    assert d2033["tributosIgnoradosPorVigencia"] == 1700.0
    assert d2033["baseRG"] == 10100.0
    assert any(a["codigo"] == "VIG-2033-PLENA" for a in d2033["avisos"])


# ---------------------------------------------------------------------------
# 5. Dados Abertos
# ---------------------------------------------------------------------------


def test_dados_abertos_resumo_e_busca(client: TestClient) -> None:
    resumo = client.get("/api/dados-abertos/resumo")
    assert resumo.status_code == 200
    cats = [c["id"] for c in resumo.json()["categorias"]]
    assert "ncm" in cats and "nbs" in cats and "cst" in cats and "aliquotas" in cats

    ncm_search = client.get("/api/dados-abertos/ncm?q=arroz")
    assert ncm_search.status_code == 200
    assert ncm_search.json()["total"] >= 1
    assert ncm_search.json()["itens"][0]["codigo"] == "10063021"

    err_search = client.get("/api/dados-abertos/erros?q=REG-011")
    assert err_search.status_code == 200
    assert err_search.json()["total"] == 1

    not_found = client.get("/api/dados-abertos/invalida")
    assert not_found.status_code == 404


# ---------------------------------------------------------------------------
# 6. XML Studio (Generate & Validate com lxml)
# ---------------------------------------------------------------------------


def test_xml_studio_generate_grupo_e_nota(client: TestClient) -> None:
    for tipo, subtipo, expected_tag in [
        ("nfe", "grupo", "<IBSCBS>"),
        ("nfe", "nota", "<NFe>"),
        ("nfce", "nota", "<mod>65</mod>"),
        ("nfse", "nota", "<NFSe"),
    ]:
        resp = client.post(
            "/api/xml-studio/generate",
            json={"tipo": tipo, "subtipo": subtipo, "presetId": "bebidas_imposto_seletivo"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["valido"] is True
        assert expected_tag in data["xml"]
        assert "<IS>" in data["xml"]


def test_xml_studio_validate_syntax_error_with_line_and_col(client: TestClient) -> None:
    bad_xml = "<IBSCBS>\n  <CST>000</CST>\n  <cClassTrib>000001\n</IBSCBS>"
    resp = client.post(
        "/api/xml-studio/validate",
        json={"xml": bad_xml, "tipo": "nfe", "subtipo": "grupo"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["valido"] is False
    assert data["erros"][0]["codigo"] == "XML-SYNTAX"
    assert data["erros"][0]["linha"] >= 3
    assert data["erros"][0]["coluna"] >= 1


def test_xml_studio_validate_semantic_nt2026005_errors(client: TestClient) -> None:
    semantic_bad = """<?xml version="1.0" encoding="UTF-8"?>
<IBSCBS>
  <CST>99</CST>
  <cClassTrib>123</cClassTrib>
  <gIBSCBS>
    <vBC>1000.00</vBC>
    <gIBSUF><pIBSUF>10.00</pIBSUF><vIBSUF>50.00</vIBSUF></gIBSUF>
    <gIBSMun><pIBSMun>7.00</pIBSMun><vIBSMun>70.00</vIBSMun></gIBSMun>
  </gIBSCBS>
</IBSCBS>"""
    resp = client.post(
        "/api/xml-studio/validate",
        json={"xml": semantic_bad, "tipo": "nfe", "subtipo": "grupo"},
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["valido"] is False
    codes = {e["codigo"] for e in data["erros"]}
    assert "NT-CST-INV" in codes
    assert "NT-CCLASS-FMT" in codes
    assert "NT-MISS-gCBS" in codes
    assert "NT-CALC-vIBSUF" in codes


# ---------------------------------------------------------------------------
# 7. DANFSe Studio (Geracao de PDF real com fpdf2)
# ---------------------------------------------------------------------------


def test_danfse_pdf_normal_xml_raw(client: TestClient) -> None:
    resp = client.post(
        "/api/danfse/pdf?stc=0&canhoto=false",
        content=SAMPLE_NFSE_XML.encode("utf-8"),
        headers={"Content-Type": "application/xml"},
    )
    assert resp.status_code == 200
    assert resp.headers["content-type"] == "application/pdf"
    assert resp.content.startswith(b"%PDF-")
    assert len(resp.content) > 1500


def test_danfse_pdf_cancelada_com_canhoto_json(client: TestClient) -> None:
    resp_normal = client.post(
        "/api/danfse/pdf",
        json={"xml": SAMPLE_NFSE_XML, "stc": 0, "canhoto": False},
    )
    resp_cancelada = client.post(
        "/api/danfse/pdf",
        json={"xml": SAMPLE_NFSE_XML, "stc": 1, "canhoto": True},
    )
    resp_substituida = client.post(
        "/api/danfse/pdf",
        json={"xml": SAMPLE_NFSE_XML, "stc": 2, "canhoto": False},
    )
    assert resp_normal.status_code == 200
    assert resp_cancelada.status_code == 200
    assert resp_substituida.status_code == 200
    assert resp_cancelada.content.startswith(b"%PDF-")
    assert resp_substituida.content.startswith(b"%PDF-")
    assert len(resp_cancelada.content) != len(resp_normal.content)


def test_danfse_pdf_xml_invalido_retorna_422(client: TestClient) -> None:
    resp = client.post(
        "/api/danfse/pdf?stc=0",
        content=b"<NFSe><broken>",
        headers={"Content-Type": "application/xml"},
    )
    assert resp.status_code == 422


# ---------------------------------------------------------------------------
# 8. Modo Hibrido (auto fallback -> sandbox & live strict -> 503)
# ---------------------------------------------------------------------------


def test_hybrid_auto_mode_fallback_to_sandbox(client: TestClient) -> None:
    rfb_service.cfg.rfb_mode = "auto"
    rfb_service.cfg.rfb_regime_regular_url = "http://127.0.0.1:19991/api/calculadora"
    rfb_service.cfg.rfb_simples_nacional_url = "http://127.0.0.1:19992/api"
    rfb_service.cfg.rfb_danfse_url = "http://127.0.0.1:19993"
    rfb_service.cfg.rfb_probe_timeout = 0.15
    rfb_service._last_probe_ts = 0.0

    health = client.get("/api/health?force=true")
    assert health.status_code == 200
    assert health.json()["activeEngine"] == "sandbox"

    payload = PRESETS_BY_ID["operacao_mista_rfb"].payload.model_dump()
    sim = client.post("/api/comparador/simular", json=payload)
    assert sim.status_code == 200
    assert sim.headers.get("x-rfb-engine-mode") == "sandbox"


def test_hybrid_live_mode_offline_returns_503(client: TestClient) -> None:
    rfb_service.cfg.rfb_mode = "live"
    rfb_service.cfg.rfb_regime_regular_url = "http://127.0.0.1:19991/api/calculadora"
    rfb_service.cfg.rfb_http_timeout = 0.3

    payload = PRESETS_BY_ID["operacao_mista_rfb"].payload.model_dump()
    resp = client.post("/api/comparador/regime-geral", json=payload)
    assert resp.status_code == 503

