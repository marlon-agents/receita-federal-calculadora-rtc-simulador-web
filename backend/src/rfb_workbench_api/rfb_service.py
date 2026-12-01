"""Servico hibrido RFB (auto|live|sandbox) com motor deterministico LC 214/2025 & NT 2026.005."""

from __future__ import annotations

import time
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

import httpx
from fastapi import HTTPException
from fpdf import FPDF
from lxml import etree

from .config import Settings, settings as default_settings
from .models import (
    AnexoSimples,
    AvisoVigencia,
    BaseUnificadaRequest,
    BaseUnificadaResponse,
    ComparadorRequest,
    ComparadorResponse,
    ComparativoTributoChartItem,
    ComposicaoParcela,
    DiagnosticoRegra,
    EconomiaComparativa,
    EngineMode,
    HealthResponse,
    ItemSimulacaoInput,
    MemoriaCalculoEntry,
    RegimeGeralObjeto,
    RegimeGeralResponse,
    ServiceHealthStatus,
    SimplesNacionalItemResult,
    SimplesNacionalResponse,
    TotaisRegimeGeral,
    TotaisSimplesNacional,
    TributosCalculadosItem,
    XmlGenerateRequest,
    XmlGenerateResponse,
    XmlValidateRequest,
    XmlValidateResponse,
    XmlValidationErrorItem,
)
from .presets import PRESETS_BY_ID, PRESETS_LIST


def _r2(val: float | Decimal) -> float:
    """Arredondamento contabil brasileiro (HALF_UP, 2 casas decimais)."""
    return float(Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _r4(val: float | Decimal) -> float:
    return float(Decimal(str(val)).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP))


def _fmt_brl(val: float) -> str:
    formatted = f"{val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def _latin1_safe(text: str) -> str:
    """Garante compatibilidade com fontes nativas Latin-1 do FPDF2."""
    replacements = {
        "\u2014": "-",
        "\u2013": "-",
        "\u2022": "*",
        "\u2192": "->",
        "\u201c": '"',
        "\u201d": '"',
        "\u2018": "'",
        "\u2019": "'",
        "\u00a0": " ",
    }
    out = text
    for src, dst in replacements.items():
        out = out.replace(src, dst)
    return out.encode("latin-1", errors="replace").decode("latin-1")


# ---------------------------------------------------------------------------
# Tabelas Oficiais de Referencia (LC 214/2025, NT 2026.005 & LC 123/2006)
# ---------------------------------------------------------------------------

VALID_CST_CODES: dict[str, dict[str, str]] = {
    "000": {"descricao": "Tributacao integral pelo IBS e pela CBS", "regime": "Padrao"},
    "010": {"descricao": "Tributacao com aliquotas uniformes", "regime": "Uniforme"},
    "011": {"descricao": "Tributacao com aliquotas uniformes reduzidas", "regime": "Uniforme Reduzido"},
    "200": {"descricao": "Aliquota reduzida (30%, 60% ou 100% - Cesta Basica / Saude / Educacao)", "regime": "Diferenciado"},
    "210": {"descricao": "Aliquota reduzida com redutor de base de calculo", "regime": "Diferenciado"},
    "220": {"descricao": "Aliquota fixa", "regime": "Especifico"},
    "221": {"descricao": "Aliquota fixa proporcional", "regime": "Especifico"},
    "400": {"descricao": "Isencao", "regime": "Desonerado"},
    "410": {"descricao": "Imunidade e nao incidencia", "regime": "Desonerado"},
    "510": {"descricao": "Diferimento", "regime": "Diferido"},
    "550": {"descricao": "Suspensao", "regime": "Suspenso"},
    "620": {"descricao": "Tributacao monofasica", "regime": "Monofasico"},
    "800": {"descricao": "Transferencia de credito", "regime": "Credito"},
}

CCLASSTRIB_RULES: dict[str, dict[str, Any]] = {
    "000001": {
        "cst": "000",
        "nome": "Tributacao integral padrao",
        "reducaoPct": 0.0,
        "fundamentacao": "LC 214/2025, Art. 14 e Art. 15",
        "ncmsPermitidos": None,
        "nbsPermitidos": None,
    },
    "200003": {
        "cst": "200",
        "nome": "Cesta Basica Nacional de Alimentos (Aliquota Zero)",
        "reducaoPct": 100.0,
        "fundamentacao": "LC 214/2025, Art. 125 e Anexo I",
        "ncmsPermitidos": {"10063021", "07133399", "04011010", "02013000", "11010010", "04072100", "15079011", "09012100"},
        "nbsPermitidos": set(),
    },
    "200028": {
        "cst": "200",
        "nome": "Servicos de Educacao (Reducao de 60%)",
        "reducaoPct": 60.0,
        "fundamentacao": "LC 214/2025, Art. 130 e Anexo II",
        "ncmsPermitidos": set(),
        "nbsPermitidos": {"122011200", "122011100", "122019000", "122021000"},
    },
    "200029": {
        "cst": "200",
        "nome": "Servicos de Saude Humana (Reducao de 60%)",
        "reducaoPct": 60.0,
        "fundamentacao": "LC 214/2025, Art. 129 e Anexo III",
        "ncmsPermitidos": {"30049099", "90189099"},
        "nbsPermitidos": {"123011100", "123012100", "123019000"},
    },
    "200035": {
        "cst": "200",
        "nome": "Produtos Horticolas, Frutas e Ovos in natura (Reducao de 100%)",
        "reducaoPct": 100.0,
        "fundamentacao": "LC 214/2025, Art. 148 e Anexo XV",
        "ncmsPermitidos": {"07019000", "07020000", "08039000", "08051000", "04072100"},
        "nbsPermitidos": set(),
    },
    "200038": {
        "cst": "200",
        "nome": "Transporte Coletivo / Profissoes Regulamentadas (Reducao de 30% a 60%)",
        "reducaoPct": 30.0,
        "fundamentacao": "LC 214/2025, Art. 127 e Art. 131",
        "ncmsPermitidos": set(),
        "nbsPermitidos": {"106011000", "114011100", "114021000"},
    },
    "410001": {
        "cst": "410",
        "nome": "Exportacao de bens e servicos / Imunidade",
        "reducaoPct": 100.0,
        "fundamentacao": "LC 214/2025, Art. 79 e CF/88 Art. 156-A §1o III",
        "ncmsPermitidos": None,
        "nbsPermitidos": None,
    },
}

# Anexos do Simples Nacional (LC 123/2006)
# Cada tupla: (limite_superior_rbt12, aliquota_nominal_pct, parcela_deduzir, peso_icms_iss_no_das)
SIMPLES_TABLES: dict[AnexoSimples, list[tuple[float, float, float, float]]] = {
    "I": [
        (180_000.0, 4.00, 0.0, 0.34),
        (360_000.0, 7.30, 5_940.0, 0.34),
        (720_000.0, 9.50, 13_860.0, 0.335),
        (1_800_000.0, 10.70, 22_500.0, 0.335),
        (3_600_000.0, 14.30, 87_300.0, 0.335),
        (4_800_000.0, 19.00, 378_000.0, 0.0),
    ],
    "II": [
        (180_000.0, 4.50, 0.0, 0.32),
        (360_000.0, 7.80, 5_940.0, 0.32),
        (720_000.0, 10.00, 13_860.0, 0.32),
        (1_800_000.0, 11.20, 22_500.0, 0.32),
        (3_600_000.0, 14.70, 85_500.0, 0.32),
        (4_800_000.0, 30.00, 720_000.0, 0.0),
    ],
    "III": [
        (180_000.0, 6.00, 0.0, 0.335),
        (360_000.0, 11.20, 9_360.0, 0.32),
        (720_000.0, 13.50, 17_640.0, 0.325),
        (1_800_000.0, 16.00, 35_640.0, 0.325),
        (3_600_000.0, 21.00, 125_640.0, 0.335),
        (4_800_000.0, 33.00, 648_000.0, 0.0),
    ],
    "IV": [
        (180_000.0, 4.50, 0.0, 0.445),
        (360_000.0, 9.00, 8_100.0, 0.40),
        (720_000.0, 10.20, 12_420.0, 0.40),
        (1_800_000.0, 14.00, 39_780.0, 0.40),
        (3_600_000.0, 22.00, 183_780.0, 0.40),
        (4_800_000.0, 33.00, 828_000.0, 0.0),
    ],
    "V": [
        (180_000.0, 15.50, 0.0, 0.14),
        (360_000.0, 18.00, 4_500.0, 0.17),
        (720_000.0, 19.50, 9_900.0, 0.19),
        (1_800_000.0, 20.50, 17_100.0, 0.21),
        (3_600_000.0, 23.00, 62_100.0, 0.235),
        (4_800_000.0, 30.50, 540_000.0, 0.0),
    ],
}

# Percentual aproximado de PIS/COFINS dentro do DAS (substituido pela CBS)
PIS_COFINS_WEIGHT_IN_DAS = 0.155


# ---------------------------------------------------------------------------
# Catalogo de Dados Abertos (LC 214/2025 & NT 2026.005)
# ---------------------------------------------------------------------------

DADOS_ABERTOS_CATALOG: dict[str, list[dict[str, Any]]] = {
    "ncm": [
        {"codigo": "10063021", "descricao": "Arroz semibranqueado ou branqueado, polido ou brunido", "cstSugerido": "200", "cClassTrib": "200003", "reducaoPct": 100, "incideIS": False, "categoria": "Cesta Basica Nacional", "baseLegal": "LC 214/2025, Anexo I"},
        {"codigo": "07133399", "descricao": "Feijao comum (Phaseolus vulgaris), seco, em grao", "cstSugerido": "200", "cClassTrib": "200003", "reducaoPct": 100, "incideIS": False, "categoria": "Cesta Basica Nacional", "baseLegal": "LC 214/2025, Anexo I"},
        {"codigo": "04011010", "descricao": "Leite fluido pasteurizado ou esterilizado UHT", "cstSugerido": "200", "cClassTrib": "200003", "reducaoPct": 100, "incideIS": False, "categoria": "Cesta Basica Nacional", "baseLegal": "LC 214/2025, Anexo I"},
        {"codigo": "02013000", "descricao": "Carnes de animais da especie bovina, desossadas, frescas ou refrigeradas", "cstSugerido": "200", "cClassTrib": "200003", "reducaoPct": 100, "incideIS": False, "categoria": "Cesta Basica Nacional (Proteinas)", "baseLegal": "LC 214/2025, Anexo I"},
        {"codigo": "09012100", "descricao": "Cafe torrado, nao descafeinado", "cstSugerido": "200", "cClassTrib": "200003", "reducaoPct": 100, "incideIS": False, "categoria": "Cesta Basica Nacional", "baseLegal": "LC 214/2025, Anexo I"},
        {"codigo": "07020000", "descricao": "Tomates frescos ou refrigerados", "cstSugerido": "200", "cClassTrib": "200035", "reducaoPct": 100, "incideIS": False, "categoria": "Hortifruti in natura", "baseLegal": "LC 214/2025, Anexo XV"},
        {"codigo": "08039000", "descricao": "Bananas frescas ou secas", "cstSugerido": "200", "cClassTrib": "200035", "reducaoPct": 100, "incideIS": False, "categoria": "Hortifruti in natura", "baseLegal": "LC 214/2025, Anexo XV"},
        {"codigo": "22030000", "descricao": "Cervejas de malte", "cstSugerido": "000", "cClassTrib": "000001", "reducaoPct": 0, "incideIS": True, "categoria": "Bebidas Alcoolicas (IS)", "baseLegal": "LC 214/2025, Art. 409 II"},
        {"codigo": "22021000", "descricao": "Aguas, incluindo minerais e gaseificadas, adicionadas de acucar", "cstSugerido": "000", "cClassTrib": "000001", "reducaoPct": 0, "incideIS": True, "categoria": "Bebidas Acucaradas (IS)", "baseLegal": "LC 214/2025, Art. 409 IV"},
        {"codigo": "24022000", "descricao": "Cigarros contendo tabaco", "cstSugerido": "000", "cClassTrib": "000001", "reducaoPct": 0, "incideIS": True, "categoria": "Fumigenos (IS)", "baseLegal": "LC 214/2025, Art. 409 III"},
        {"codigo": "87032310", "descricao": "Automoveis de passageiros com motor a explosao > 1500 cm3", "cstSugerido": "000", "cClassTrib": "000001", "reducaoPct": 0, "incideIS": True, "categoria": "Veiculos (IS Graduado)", "baseLegal": "LC 214/2025, Art. 409 I"},
        {"codigo": "30049099", "descricao": "Medicamentos de uso humano da lista RENAME / SUS", "cstSugerido": "200", "cClassTrib": "200029", "reducaoPct": 60, "incideIS": False, "categoria": "Saude & Medicamentos", "baseLegal": "LC 214/2025, Art. 133"},
        {"codigo": "90189099", "descricao": "Instrumentos e aparelhos medicos e cirurgicos", "cstSugerido": "200", "cClassTrib": "200029", "reducaoPct": 60, "incideIS": False, "categoria": "Dispositivos Medicos", "baseLegal": "LC 214/2025, Art. 132"},
        {"codigo": "84713012", "descricao": "Computadores portateis (notebooks) e equipamentos de TI", "cstSugerido": "000", "cClassTrib": "000001", "reducaoPct": 0, "incideIS": False, "categoria": "Tributacao Padrao", "baseLegal": "LC 214/2025, Art. 14"},
        {"codigo": "34025000", "descricao": "Preparacoes para lavagem e limpeza domestica", "cstSugerido": "000", "cClassTrib": "000001", "reducaoPct": 0, "incideIS": False, "categoria": "Tributacao Padrao", "baseLegal": "LC 214/2025, Art. 14"},
        {"codigo": "27101259", "descricao": "Gasolina automotiva (regime monofasico)", "cstSugerido": "620", "cClassTrib": "000001", "reducaoPct": 0, "incideIS": False, "categoria": "Combustiveis (Monofasico)", "baseLegal": "LC 214/2025, Art. 172"},
    ],
    "nbs": [
        {"codigo": "122011200", "descricao": "Servicos de educacao superior - graduacao e pos-graduacao", "cstSugerido": "200", "cClassTrib": "200028", "reducaoPct": 60, "anexoSimples": "III", "baseLegal": "LC 214/2025, Art. 130"},
        {"codigo": "122011100", "descricao": "Servicos de educacao basica (infantil, fundamental e medio)", "cstSugerido": "200", "cClassTrib": "200028", "reducaoPct": 60, "anexoSimples": "III", "baseLegal": "LC 214/2025, Art. 130"},
        {"codigo": "123011100", "descricao": "Servicos medicos e clinicos ambulatoriais", "cstSugerido": "200", "cClassTrib": "200029", "reducaoPct": 60, "anexoSimples": "V (Fator R -> III)", "baseLegal": "LC 214/2025, Art. 129"},
        {"codigo": "123012100", "descricao": "Servicos de exames laboratoriais e diagnostico por imagem", "cstSugerido": "200", "cClassTrib": "200029", "reducaoPct": 60, "anexoSimples": "V (Fator R -> III)", "baseLegal": "LC 214/2025, Art. 129"},
        {"codigo": "115021000", "descricao": "Licenciamento de software como servico (SaaS) e nuvem", "cstSugerido": "000", "cClassTrib": "000001", "reducaoPct": 0, "anexoSimples": "V (Fator R -> III)", "baseLegal": "LC 214/2025, Art. 14"},
        {"codigo": "115012000", "descricao": "Servicos de consultoria e desenvolvimento em tecnologia da informacao", "cstSugerido": "000", "cClassTrib": "000001", "reducaoPct": 0, "anexoSimples": "V (Fator R -> III)", "baseLegal": "LC 214/2025, Art. 14"},
        {"codigo": "114011100", "descricao": "Servicos juridicos e advocaticios", "cstSugerido": "200", "cClassTrib": "200038", "reducaoPct": 30, "anexoSimples": "IV", "baseLegal": "LC 214/2025, Art. 127"},
        {"codigo": "114021000", "descricao": "Servicos de contabilidade, auditoria e consultoria fiscal", "cstSugerido": "200", "cClassTrib": "200038", "reducaoPct": 30, "anexoSimples": "III", "baseLegal": "LC 214/2025, Art. 127"},
        {"codigo": "106011000", "descricao": "Transporte rodoviario coletivo de passageiros", "cstSugerido": "200", "cClassTrib": "200038", "reducaoPct": 60, "anexoSimples": "III", "baseLegal": "LC 214/2025, Art. 131"},
        {"codigo": "101011000", "descricao": "Servicos de construcao civil e incorporacao imobiliaria", "cstSugerido": "200", "cClassTrib": "000001", "reducaoPct": 50, "anexoSimples": "IV", "baseLegal": "LC 214/2025, Art. 251"},
    ],
    "cst": [
        {"cst": "000", "cClassTrib": "000001", "descricao": "Tributacao integral pelo IBS e pela CBS", "reducaoPct": 0, "regime": "Padrao", "baseLegal": "NT 2026.005 / LC 214/2025 Art. 14"},
        {"cst": "010", "cClassTrib": "010001", "descricao": "Tributacao com aliquotas uniformes em territorio nacional", "reducaoPct": 0, "regime": "Uniforme", "baseLegal": "LC 214/2025 Art. 17"},
        {"cst": "200", "cClassTrib": "200003", "descricao": "Reducao de 100% - Cesta Basica Nacional de Alimentos", "reducaoPct": 100, "regime": "Diferenciado", "baseLegal": "LC 214/2025 Art. 125"},
        {"cst": "200", "cClassTrib": "200028", "descricao": "Reducao de 60% - Servicos de Educacao", "reducaoPct": 60, "regime": "Diferenciado", "baseLegal": "LC 214/2025 Art. 130"},
        {"cst": "200", "cClassTrib": "200029", "descricao": "Reducao de 60% - Servicos de Saude e Dispositivos Medicos", "reducaoPct": 60, "regime": "Diferenciado", "baseLegal": "LC 214/2025 Art. 129"},
        {"cst": "200", "cClassTrib": "200035", "descricao": "Reducao de 100% - Hortifruti, Frutas e Ovos in natura", "reducaoPct": 100, "regime": "Diferenciado", "baseLegal": "LC 214/2025 Art. 148"},
        {"cst": "200", "cClassTrib": "200038", "descricao": "Reducao de 30% - Profissoes intelectuais regulamentadas", "reducaoPct": 30, "regime": "Diferenciado", "baseLegal": "LC 214/2025 Art. 127"},
        {"cst": "400", "cClassTrib": "400001", "descricao": "Isencao prevista em Lei Complementar", "reducaoPct": 100, "regime": "Desonerado", "baseLegal": "LC 214/2025 Art. 144"},
        {"cst": "410", "cClassTrib": "410001", "descricao": "Imunidade e nao incidencia (exportacoes, livros, templos)", "reducaoPct": 100, "regime": "Desonerado", "baseLegal": "LC 214/2025 Art. 79"},
        {"cst": "510", "cClassTrib": "510001", "descricao": "Diferimento de IBS e CBS", "reducaoPct": 0, "regime": "Diferido", "baseLegal": "LC 214/2025 Art. 138"},
        {"cst": "550", "cClassTrib": "550001", "descricao": "Suspensao (regimes aduaneiros / ZFM / exportacao indireta)", "reducaoPct": 0, "regime": "Suspenso", "baseLegal": "LC 214/2025 Art. 89"},
        {"cst": "620", "cClassTrib": "620001", "descricao": "Tributacao monofasica de combustiveis (ad rem)", "reducaoPct": 0, "regime": "Monofasico", "baseLegal": "LC 214/2025 Art. 172"},
    ],
    "aliquotas": [
        {"uf": "SP", "municipio": "Sao Paulo", "ibge": "3550308", "cbsRef": 8.80, "ibsUfRef": 10.70, "ibsMunRef": 7.00, "totalIvaDual": 26.50, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
        {"uf": "RJ", "municipio": "Rio de Janeiro", "ibge": "3304557", "cbsRef": 8.80, "ibsUfRef": 11.40, "ibsMunRef": 7.20, "totalIvaDual": 27.40, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
        {"uf": "MG", "municipio": "Belo Horizonte", "ibge": "3106200", "cbsRef": 8.80, "ibsUfRef": 10.80, "ibsMunRef": 6.90, "totalIvaDual": 26.50, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
        {"uf": "SC", "municipio": "Florianopolis", "ibge": "4205407", "cbsRef": 8.80, "ibsUfRef": 10.20, "ibsMunRef": 6.80, "totalIvaDual": 25.80, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
        {"uf": "PR", "municipio": "Curitiba", "ibge": "4106902", "cbsRef": 8.80, "ibsUfRef": 10.50, "ibsMunRef": 6.80, "totalIvaDual": 26.10, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
        {"uf": "RS", "municipio": "Porto Alegre", "ibge": "4314902", "cbsRef": 8.80, "ibsUfRef": 10.70, "ibsMunRef": 6.90, "totalIvaDual": 26.40, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
        {"uf": "BA", "municipio": "Salvador", "ibge": "2927408", "cbsRef": 8.80, "ibsUfRef": 11.20, "ibsMunRef": 7.00, "totalIvaDual": 27.00, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
        {"uf": "PE", "municipio": "Recife", "ibge": "2611606", "cbsRef": 8.80, "ibsUfRef": 11.10, "ibsMunRef": 7.00, "totalIvaDual": 26.90, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
        {"uf": "CE", "municipio": "Fortaleza", "ibge": "2304400", "cbsRef": 8.80, "ibsUfRef": 11.00, "ibsMunRef": 6.90, "totalIvaDual": 26.70, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
        {"uf": "DF", "municipio": "Brasilia", "ibge": "5300108", "cbsRef": 8.80, "ibsUfRef": 10.90, "ibsMunRef": 6.80, "totalIvaDual": 26.50, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
        {"uf": "GO", "municipio": "Goiania", "ibge": "5208707", "cbsRef": 8.80, "ibsUfRef": 10.60, "ibsMunRef": 6.80, "totalIvaDual": 26.20, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
        {"uf": "AM", "municipio": "Manaus", "ibge": "1302603", "cbsRef": 8.80, "ibsUfRef": 10.80, "ibsMunRef": 6.90, "totalIvaDual": 26.50, "cbs2026Teste": 0.90, "ibs2026Teste": 0.10},
    ],
    "atividades-simples": [
        {"cnae": "4711-3/02", "atividade": "Comercio varejista de mercadorias em geral (supermercados)", "anexo": "I", "sujeitoFatorR": False, "faixaInicialPct": 4.00, "faixaMaximaPct": 19.00, "observacao": "Sublimite estadual R$ 3,6M retira IBS/CBS do DAS"},
        {"cnae": "1091-1/01", "atividade": "Fabricacao de produtos de panificacao industrial", "anexo": "II", "sujeitoFatorR": False, "faixaInicialPct": 4.50, "faixaMaximaPct": 30.00, "observacao": "Industria sujeita a Anexo II LC 123/2006"},
        {"cnae": "8531-7/00", "atividade": "Educacao superior - graduacao e cursos livres", "anexo": "III", "sujeitoFatorR": False, "faixaInicialPct": 6.00, "faixaMaximaPct": 33.00, "observacao": "No Regime Geral possui reducao de 60%"},
        {"cnae": "6911-7/01", "atividade": "Servicos advocaticios", "anexo": "IV", "sujeitoFatorR": False, "faixaInicialPct": 4.50, "faixaMaximaPct": 33.00, "observacao": "CPP recolhida fora do DAS (20% sobre folha)"},
        {"cnae": "6202-3/00", "atividade": "Desenvolvimento e licenciamento de software customizavel / SaaS", "anexo": "V", "sujeitoFatorR": True, "faixaInicialPct": 15.50, "faixaMaximaPct": 30.50, "observacao": "Migra para Anexo III (6% a 33%) se Fator R >= 28%"},
        {"cnae": "6204-0/00", "atividade": "Consultoria em tecnologia da informacao", "anexo": "V", "sujeitoFatorR": True, "faixaInicialPct": 15.50, "faixaMaximaPct": 30.50, "observacao": "Migra para Anexo III se Folha/RBT12 >= 28%"},
        {"cnae": "8630-5/03", "atividade": "Atividade medica ambulatorial restrita a consultas", "anexo": "V", "sujeitoFatorR": True, "faixaInicialPct": 15.50, "faixaMaximaPct": 30.50, "observacao": "Comparar Anexo III/V com reducao de 60% no Regime Geral"},
        {"cnae": "6920-6/01", "atividade": "Atividades de contabilidade e consultoria tributaria", "anexo": "III", "sujeitoFatorR": False, "faixaInicialPct": 6.00, "faixaMaximaPct": 33.00, "observacao": "Elegivel a opcao de IBS/CBS por fora (Art. 41 LC 214/2025)"},
    ],
    "fundamentacoes": [
        {"norma": "EC 132/2023", "artigo": "Art. 156-A e Art. 195 V CF/88", "tema": "Instituicao do IVA Dual (IBS e CBS) e Imposto Seletivo", "resumo": "Cria o IBS de competencia compartilhada entre Estados/Municipios e a CBS federal com nao cumulatividade plena e cobranca no destino."},
        {"norma": "LC 214/2025", "artigo": "Art. 12, §1o e §2o", "tema": "Base de Calculo do IBS e da CBS (Calculo por Fora)", "resumo": "Define que o valor da operacao inclui frete, seguros e despesas acessorias, exclui descontos incondicionais e tributos antigos durante a transicao, e INCLUI o Imposto Seletivo na base."},
        {"norma": "LC 214/2025", "artigo": "Art. 41", "tema": "Simples Nacional - Regime Hibrido de IBS/CBS por Fora", "resumo": "Permite ao optante do Simples Nacional recolher IBS e CBS pelo regime regular, transferindo credito integral aos adquirentes B2B."},
        {"norma": "LC 214/2025", "artigo": "Art. 125 e Anexo I", "tema": "Cesta Basica Nacional de Alimentos (Aliquota Zero)", "resumo": "Reduz a zero (100% de reducao) as aliquotas de IBS e CBS sobre itens essenciais da Cesta Basica Nacional."},
        {"norma": "LC 214/2025", "artigo": "Art. 129 e Art. 130", "tema": "Reducao de 60% para Saude e Educacao", "resumo": "Concede reducao de 60% nas aliquotas de IBS e CBS para servicos de saude humana, dispositivos medicos e servicos de educacao."},
        {"norma": "LC 214/2025", "artigo": "Art. 409 a Art. 416", "tema": "Imposto Seletivo (IS) sobre Bens Prejudiciais", "resumo": "Estabelece incidencia monofasica ad valorem e/ou ad rem sobre bebidas alcoolicas, acucaradas, fumigenos e veiculos poluentes, inclusive para optantes do Simples Nacional."},
        {"norma": "LC 214/2025", "artigo": "Art. 342 a Art. 350", "tema": "Cronograma de Transicao (2026-2033)", "resumo": "2026: aliquotas-teste (CBS 0,9% / IBS 0,1%); 2027: extincao PIS/COFINS + vigencia plena CBS e IS; 2029-2032: reducao escalonada ICMS/ISS; 2033: vigencia plena IBS/CBS."},
        {"norma": "NT 2026.005", "artigo": "Leiaute DF-e <IBSCBS> e <IS>", "tema": "Especificacao XML NF-e, NFC-e e NFS-e Nacional", "resumo": "Padroniza grupos XML <IBSCBS>, <gIBSCBS>, <gIBSUF>, <gIBSMun>, <gCBS> e <IS> com codigos CST de 3 digitos e cClassTrib de 6 digitos."},
    ],
    "erros": [
        {"codigo": "REG-001", "motor": "Regime Regular", "severidade": "erro", "descricao": "CST IBS/CBS informado nao existe na tabela oficial da NT 2026.005."},
        {"codigo": "REG-004", "motor": "Regime Regular", "severidade": "erro", "descricao": "Base de calculo negativa ou invalida para apuracao de IBS/CBS."},
        {"codigo": "REG-011", "motor": "Regime Regular", "severidade": "erro", "descricao": "Inconsistencia de entrada: NCM ou NBS informado e incompativel com a classificacao tributaria (cClassTrib) declarada."},
        {"codigo": "REG-015", "motor": "Regime Regular", "severidade": "info", "descricao": "Imposto Seletivo incidente adicionado a base de calculo do IBS e da CBS (Art. 12 §1o V LC 214/2025)."},
        {"codigo": "VSN-001", "motor": "Simples Nacional", "severidade": "alerta", "descricao": "CRT informado indica Regime Normal (CRT=3) em simulacao do Simples Nacional."},
        {"codigo": "VSN-012", "motor": "Simples Nacional", "severidade": "info", "descricao": "Fator R >= 28% confirmado: atividade do Anexo V reenquadrada automaticamente no Anexo III (LC 123/2006 Art. 18 §5o-J)."},
        {"codigo": "VSN-013", "motor": "Simples Nacional", "severidade": "alerta", "descricao": "Fator R abaixo de 28%: tributacao mantida no Anexo V. Avaliar otimizacao de pro-labore/folha."},
        {"codigo": "VSN-021", "motor": "Simples Nacional", "severidade": "alerta", "descricao": "Sublimite estadual (R$ 3,6M) excedido ou impedido: IBS e CBS devem ser apurados fora do DAS."},
        {"codigo": "VSN-030", "motor": "Simples Nacional", "severidade": "info", "descricao": "Opcao pelo recolhimento regular de IBS/CBS por fora do DAS (Art. 41 LC 214/2025) ativa para transferencia integral de credito B2B."},
        {"codigo": "VSN-035", "motor": "Simples Nacional", "severidade": "alerta", "descricao": "Imposto Seletivo (IS) e devido tambem por empresas optantes do Simples Nacional (Art. 413 LC 214/2025)."},
    ],
}
DADOS_ABERTOS_CATALOG["cclasstrib"] = DADOS_ABERTOS_CATALOG["cst"]


# ---------------------------------------------------------------------------
# Servico Hibrido Principal
# ---------------------------------------------------------------------------


class RFBWorkbenchService:
    """Orquestrador hibrido auto|live|sandbox integrando os 3 repos oficiais RFB."""

    def __init__(self, cfg: Settings | None = None) -> None:
        self.cfg = cfg or default_settings
        self._last_probe_ts: float = 0.0
        self._cached_services: list[ServiceHealthStatus] = []
        self._cached_live_available: bool = False

    def _service_targets(self) -> list[tuple[str, str, str]]:
        targets: list[tuple[str, str, str]] = [
            ("calculadora-rtc-regime-regular", self.cfg.rfb_regime_regular_url, f"{self.cfg.rfb_regime_regular_url.rstrip('/')}/health"),
            ("calculadora-rtc-simples-nacional", self.cfg.rfb_simples_nacional_url, f"{self.cfg.rfb_simples_nacional_url.rstrip('/')}/health"),
            ("calculadora-rtc-gerador-danfse", self.cfg.rfb_danfse_url, f"{self.cfg.rfb_danfse_url.rstrip('/')}/health"),
        ]
        if self.cfg.rfb_gateway_url:
            targets.insert(
                0,
                ("rfb-rtc-gateway", self.cfg.rfb_gateway_url, f"{self.cfg.rfb_gateway_url.rstrip('/')}/health"),
            )
        return targets

    async def probe_live_services(self, force: bool = False) -> tuple[bool, list[ServiceHealthStatus]]:
        """Verifica rapidamente disponibilidade dos microservicos RFB com cache TTL."""
        if self.cfg.rfb_mode == "sandbox":
            services = [
                ServiceHealthStatus(
                    nome=name,
                    url=base_url,
                    disponivel=False,
                    detalhe="Ignorado (RFB_MODE=sandbox)",
                )
                for name, base_url, _ in self._service_targets()
            ]
            return False, services

        now = time.monotonic()
        if not force and self._cached_services and (now - self._last_probe_ts) < self.cfg.rfb_probe_cache_ttl:
            return self._cached_live_available, self._cached_services

        statuses: list[ServiceHealthStatus] = []
        any_live = False
        timeout = httpx.Timeout(connect=self.cfg.rfb_probe_timeout, read=self.cfg.rfb_probe_timeout, write=self.cfg.rfb_probe_timeout, pool=self.cfg.rfb_probe_timeout)
        async with httpx.AsyncClient(timeout=timeout) as client:
            for name, base_url, health_url in self._service_targets():
                t0 = time.perf_counter()
                try:
                    resp = await client.get(health_url)
                    elapsed_ms = round((time.perf_counter() - t0) * 1000, 1)
                    ok = resp.status_code < 500
                    if ok:
                        any_live = True
                    statuses.append(
                        ServiceHealthStatus(
                            nome=name,
                            url=base_url,
                            disponivel=ok,
                            latenciaMs=elapsed_ms,
                            detalhe=f"HTTP {resp.status_code}",
                        )
                    )
                except Exception:
                    statuses.append(
                        ServiceHealthStatus(
                            nome=name,
                            url=base_url,
                            disponivel=False,
                            latenciaMs=None,
                            detalhe="Offline (fallback sandbox ativo)",
                        )
                    )

        self._last_probe_ts = now
        self._cached_services = statuses
        self._cached_live_available = any_live
        return any_live, statuses

    async def get_health(self, force_probe: bool = False) -> HealthResponse:
        live_ok, services = await self.probe_live_services(force=force_probe)
        active_engine: EngineMode = "live" if (self.cfg.rfb_mode != "sandbox" and live_ok) else "sandbox"
        badge = "Motor: Live RFB" if active_engine == "live" else "Motor: Sandbox LC 214/2025"
        return HealthResponse(
            status="ok",
            versao="1.0.0",
            rfbModeConfig=self.cfg.rfb_mode,
            activeEngine=active_engine,
            engineBadge=badge,
            legislacao="LC 214/2025 & NT 2026.005",
            services=services,
        )

    async def _try_live_post_json(self, url: str, payload: dict[str, Any]) -> dict[str, Any] | None:
        if self.cfg.rfb_mode == "sandbox":
            return None
        if self.cfg.rfb_mode == "auto":
            live_ok, _ = await self.probe_live_services()
            if not live_ok:
                return None

        timeout = httpx.Timeout(self.cfg.rfb_http_timeout, connect=self.cfg.rfb_probe_timeout if self.cfg.rfb_mode == "auto" else self.cfg.rfb_http_timeout)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(url, json=payload)
                if resp.status_code == 200:
                    return resp.json()
                if self.cfg.rfb_mode == "live":
                    raise HTTPException(status_code=502, detail=f"Servico RFB retornou HTTP {resp.status_code} em {url}")
        except HTTPException:
            raise
        except Exception as exc:
            if self.cfg.rfb_mode == "live":
                raise HTTPException(status_code=503, detail=f"Servico RFB indisponivel em {url}: {exc}") from exc
        return None

    async def _try_live_post_xml_pdf(self, xml_str: str, stc: int, canhoto: bool) -> bytes | None:
        if self.cfg.rfb_mode == "sandbox":
            return None
        if self.cfg.rfb_mode == "auto":
            live_ok, _ = await self.probe_live_services()
            if not live_ok:
                return None

        base = self.cfg.rfb_gateway_url or self.cfg.rfb_danfse_url
        endpoint = f"{base.rstrip('/')}/v1/danfse/pdf" if self.cfg.rfb_gateway_url else f"{base.rstrip('/')}/danfse"
        timeout = httpx.Timeout(self.cfg.rfb_http_timeout, connect=self.cfg.rfb_probe_timeout if self.cfg.rfb_mode == "auto" else self.cfg.rfb_http_timeout)
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.post(
                    endpoint,
                    params={"stc": stc, "canhoto": str(canhoto).lower()},
                    content=xml_str.encode("utf-8"),
                    headers={"Content-Type": "application/xml"},
                )
                if resp.status_code == 200 and resp.content.startswith(b"%PDF-"):
                    return resp.content
                if self.cfg.rfb_mode == "live":
                    raise HTTPException(status_code=502, detail=f"Gerador DANFSe RFB retornou HTTP {resp.status_code}")
        except HTTPException:
            raise
        except Exception as exc:
            if self.cfg.rfb_mode == "live":
                raise HTTPException(status_code=503, detail=f"Gerador DANFSe RFB indisponivel: {exc}") from exc
        return None

    # -----------------------------------------------------------------------
    # 1. Motor Regime Geral (LC 214/2025 & NT 2026.005)
    # -----------------------------------------------------------------------

    async def calcular_regime_geral(self, req: ComparadorRequest) -> RegimeGeralResponse:
        if self.cfg.rfb_mode == "live":
            target_url = (
                f"{self.cfg.rfb_gateway_url.rstrip('/')}/v1/regime-geral/calcular"
                if self.cfg.rfb_gateway_url
                else f"{self.cfg.rfb_regime_regular_url.rstrip('/')}/regime-geral"
            )
            await self._try_live_post_json(target_url, req.model_dump())

        objetos: list[RegimeGeralObjeto] = []
        diagnosticos_globais: list[DiagnosticoRegra] = []

        total_base_orig = 0.0
        total_base_ibscbs = 0.0
        total_is = 0.0
        total_cbs = 0.0
        total_ibs_uf = 0.0
        total_ibs_mun = 0.0

        for idx, item in enumerate(req.itens, start=1):
            n_obj = item.numero or idx
            obj, item_diags = self._calcular_item_regime_geral(n_obj, item)
            objetos.append(obj)
            diagnosticos_globais.extend(item_diags)

            total_base_orig += obj.tribCalc.baseCalculoOriginal
            total_base_ibscbs += obj.tribCalc.baseCalculoIBSCBS
            total_is += obj.tribCalc.valorIS
            total_cbs += obj.tribCalc.valorCBS
            total_ibs_uf += obj.tribCalc.valorIBSUF
            total_ibs_mun += obj.tribCalc.valorIBSMun

        total_ibs = _r2(total_ibs_uf + total_ibs_mun)
        total_tributos = _r2(total_is + total_cbs + total_ibs)
        carga_efetiva = _r2((total_tributos / total_base_orig * 100.0) if total_base_orig > 0 else 0.0)

        return RegimeGeralResponse(
            id=req.id,
            versao=req.versao,
            dhFatoGerador=req.dhFatoGerador,
            uf=req.uf.upper(),
            municipio=req.municipio,
            objetos=objetos,
            total=TotaisRegimeGeral(
                baseCalculoTotal=_r2(total_base_orig),
                baseIBSCBSTotal=_r2(total_base_ibscbs),
                valorIS=_r2(total_is),
                valorCBS=_r2(total_cbs),
                valorIBSUF=_r2(total_ibs_uf),
                valorIBSMun=_r2(total_ibs_mun),
                valorIBSTotal=total_ibs,
                totalTributos=total_tributos,
                cargaEfetivaPct=carga_efetiva,
            ),
            diagnosticos=diagnosticos_globais,
            engineMode="sandbox",
        )

    def _calcular_item_regime_geral(
        self,
        n_obj: int,
        item: ItemSimulacaoInput,
    ) -> tuple[RegimeGeralObjeto, list[DiagnosticoRegra]]:
        erros: list[DiagnosticoRegra] = []
        memoria: list[MemoriaCalculoEntry] = []

        if item.cst not in VALID_CST_CODES:
            erros.append(
                DiagnosticoRegra(
                    codigo="REG-001",
                    severidade="erro",
                    item=n_obj,
                    campo="cst",
                    mensagem=f"CST '{item.cst}' invalido segundo tabela NT 2026.005.",
                    fundamentacao="NT 2026.005, Tabela CST IBS/CBS",
                )
            )

        rule = CCLASSTRIB_RULES.get(item.cClassTrib)
        inconsistencia = False
        reducao_pct = 0.0
        beneficio_nome: str | None = None
        fundamentacao = "LC 214/2025, Art. 14 e Art. 15"

        if rule is not None:
            ncms_ok = rule["ncmsPermitidos"]
            nbs_ok = rule["nbsPermitidos"]
            if ncms_ok is not None or nbs_ok is not None:
                match_ncm = bool(item.ncm and ncms_ok and item.ncm in ncms_ok)
                match_nbs = bool(item.nbs and nbs_ok and item.nbs in nbs_ok)
                if not (match_ncm or match_nbs):
                    inconsistencia = True
                    codigo_ref = item.ncm or item.nbs or "(ausente)"
                    erros.append(
                        DiagnosticoRegra(
                            codigo="REG-011",
                            severidade="erro",
                            item=n_obj,
                            campo="cClassTrib",
                            mensagem=(
                                f"Inconsistencia de entrada: NCM/NBS '{codigo_ref}' nao e compativel "
                                f"com cClassTrib '{item.cClassTrib}' ({rule['nome']}). Reducao bloqueada."
                            ),
                            fundamentacao=rule["fundamentacao"],
                        )
                    )
                else:
                    reducao_pct = float(rule["reducaoPct"])
                    beneficio_nome = rule["nome"] if reducao_pct > 0 else None
                    fundamentacao = rule["fundamentacao"]
            else:
                reducao_pct = float(rule["reducaoPct"])
                beneficio_nome = rule["nome"] if reducao_pct > 0 else None
                fundamentacao = rule["fundamentacao"]
        else:
            if item.cst in {"400", "410"}:
                reducao_pct = 100.0
                beneficio_nome = VALID_CST_CODES[item.cst]["descricao"]

        # Imposto Seletivo (IS)
        base_orig = _r2(item.baseCalculo)
        is_ativo = item.impostoSeletivo.habilitado or (
            item.impostoSeletivo.aliquotaAdValorem > 0 or item.impostoSeletivo.aliquotaAdRem > 0
        )
        base_is = _r2(item.impostoSeletivo.baseCalculoIS if item.impostoSeletivo.baseCalculoIS is not None else base_orig) if is_ativo else 0.0
        valor_is = 0.0

        if is_ativo:
            parcela_ad_valorem = base_is * (item.impostoSeletivo.aliquotaAdValorem / 100.0)
            parcela_ad_rem = item.quantidade * item.impostoSeletivo.aliquotaAdRem
            valor_is = _r2(parcela_ad_valorem + parcela_ad_rem)
            formula_parts = []
            if item.impostoSeletivo.aliquotaAdValorem > 0:
                formula_parts.append(f"{_fmt_brl(base_is)} x {item.impostoSeletivo.aliquotaAdValorem:.2f}%")
            if item.impostoSeletivo.aliquotaAdRem > 0:
                formula_parts.append(f"{item.quantidade:g} {item.unidade} x {_fmt_brl(item.impostoSeletivo.aliquotaAdRem)}")
            memoria.append(
                MemoriaCalculoEntry(
                    tributo="Imposto Seletivo (IS)",
                    formula=" + ".join(formula_parts) or "Base IS x 0%",
                    baseCalculo=base_is,
                    aliquotaNominal=_r2(item.impostoSeletivo.aliquotaAdValorem),
                    reducaoAliquotaPct=0.0,
                    aliquotaEfetiva=_r2((valor_is / base_is * 100.0) if base_is > 0 else 0.0),
                    valor=valor_is,
                    fundamentacaoLegal="LC 214/2025, Art. 409 e Art. 412",
                )
            )
            erros.append(
                DiagnosticoRegra(
                    codigo="REG-015",
                    severidade="info",
                    item=n_obj,
                    campo="impostoSeletivo",
                    mensagem=(
                        f"Imposto Seletivo de {_fmt_brl(valor_is)} somado a base de calculo "
                        f"do IBS e da CBS ({_fmt_brl(base_orig)} -> {_fmt_brl(base_orig + valor_is)})."
                    ),
                    fundamentacao="LC 214/2025, Art. 12 §1o V",
                )
            )

        # Base CBS/IBS = Base original + Imposto Seletivo (LC 214/2025 Art. 12 §1o V)
        base_ibscbs = _r2(base_orig + valor_is)
        fator_reducao = 1.0 - (reducao_pct / 100.0)

        aliq_cbs_ef = _r4(item.aliquotasNominais.cbs * fator_reducao)
        aliq_ibs_uf_ef = _r4(item.aliquotasNominais.ibsUf * fator_reducao)
        aliq_ibs_mun_ef = _r4(item.aliquotasNominais.ibsMun * fator_reducao)

        val_cbs = _r2(base_ibscbs * (aliq_cbs_ef / 100.0))
        val_ibs_uf = _r2(base_ibscbs * (aliq_ibs_uf_ef / 100.0))
        val_ibs_mun = _r2(base_ibscbs * (aliq_ibs_mun_ef / 100.0))
        val_ibs_total = _r2(val_ibs_uf + val_ibs_mun)
        total_item = _r2(valor_is + val_cbs + val_ibs_total)
        carga_item = _r2((total_item / base_orig * 100.0) if base_orig > 0 else 0.0)

        for label, nom, ef, val in [
            ("CBS (Federal)", item.aliquotasNominais.cbs, aliq_cbs_ef, val_cbs),
            ("IBS Estadual (UF)", item.aliquotasNominais.ibsUf, aliq_ibs_uf_ef, val_ibs_uf),
            ("IBS Municipal", item.aliquotasNominais.ibsMun, aliq_ibs_mun_ef, val_ibs_mun),
        ]:
            red_str = f" x (1 - {reducao_pct:.0f}%)" if reducao_pct > 0 else ""
            if inconsistencia:
                red_str = " [reducao bloqueada: REG-011]"
            memoria.append(
                MemoriaCalculoEntry(
                    tributo=label,
                    formula=f"{_fmt_brl(base_ibscbs)} x {nom:.2f}%{red_str} = {_fmt_brl(val)}",
                    baseCalculo=base_ibscbs,
                    aliquotaNominal=_r2(nom),
                    reducaoAliquotaPct=_r2(reducao_pct),
                    aliquotaEfetiva=_r2(ef),
                    valor=val,
                    fundamentacaoLegal=fundamentacao,
                )
            )

        estado: Any = "CALCULADO"
        if inconsistencia or any(d.severidade == "erro" for d in erros):
            estado = "INCONSISTENCIA_ENTRADA"
        elif reducao_pct >= 100.0 and valor_is == 0.0:
            estado = "ISENTO_ALIQUOTA_ZERO"

        objeto = RegimeGeralObjeto(
            nObj=n_obj,
            descricao=item.descricao,
            ncm=item.ncm,
            nbs=item.nbs,
            cst=item.cst,
            cClassTrib=item.cClassTrib,
            estadoItem=estado,
            tribCalc=TributosCalculadosItem(
                baseCalculoOriginal=base_orig,
                baseCalculoIS=base_is,
                valorIS=valor_is,
                baseCalculoIBSCBS=base_ibscbs,
                reducaoAplicadaPct=_r2(reducao_pct),
                aliquotaEfetivaCBS=_r2(aliq_cbs_ef),
                valorCBS=val_cbs,
                aliquotaEfetivaIBSUF=_r2(aliq_ibs_uf_ef),
                valorIBSUF=val_ibs_uf,
                aliquotaEfetivaIBSMun=_r2(aliq_ibs_mun_ef),
                valorIBSMun=val_ibs_mun,
                valorIBSTotal=val_ibs_total,
                totalTributosItem=total_item,
                cargaTributariaEfetivaPct=carga_item,
                beneficioAplicado=beneficio_nome,
            ),
            memoriaCalculo=memoria,
            erros=erros,
        )
        return objeto, erros

    # -----------------------------------------------------------------------
    # 2. Motor Simples Nacional (LC 123/2006 & LC 214/2025 Art. 41)
    # -----------------------------------------------------------------------

    def _lookup_faixa_simples(self, anexo: AnexoSimples, rbt12: float) -> tuple[int, float, float, float]:
        faixas = SIMPLES_TABLES[anexo]
        for idx, (limite, aliq_nom, pd, peso_icms_iss) in enumerate(faixas, start=1):
            if rbt12 <= limite:
                return idx, aliq_nom, pd, peso_icms_iss
        idx = len(faixas)
        _, aliq_nom, pd, peso_icms_iss = faixas[-1]
        return idx, aliq_nom, pd, peso_icms_iss

    def _aliquota_efetiva_simples(self, rbt12: float, aliq_nom: float, pd: float) -> float:
        if rbt12 <= 0:
            return aliq_nom
        efetiva = ((rbt12 * (aliq_nom / 100.0)) - pd) / rbt12 * 100.0
        return max(0.0, _r4(efetiva))

    async def calcular_simples_nacional(
        self,
        req: ComparadorRequest,
        regime_geral_ref: RegimeGeralResponse | None = None,
    ) -> SimplesNacionalResponse:
        if self.cfg.rfb_mode == "live":
            target_url = (
                f"{self.cfg.rfb_gateway_url.rstrip('/')}/v1/simples-nacional/observabilidade"
                if self.cfg.rfb_gateway_url
                else f"{self.cfg.rfb_simples_nacional_url.rstrip('/')}/observabilidade/simples-nacional"
            )
            await self._try_live_post_json(target_url, req.model_dump())

        rg = regime_geral_ref or await self.calcular_regime_geral(req)
        sc = req.simplesConfig
        diags: list[DiagnosticoRegra] = []

        if sc.crt == 3:
            diags.append(
                DiagnosticoRegra(
                    codigo="VSN-001",
                    severidade="alerta",
                    campo="simplesConfig.crt",
                    mensagem="CRT=3 (Regime Normal) informado no cenario de Simples Nacional. Assumido enquadramento ME/EPP para comparacao.",
                    fundamentacao="NT 2026.005 / LC 123/2006",
                )
            )

        anexo_original: AnexoSimples = sc.anexo
        anexo_aplicado: AnexoSimples = anexo_original
        migrado_fator_r = False

        if anexo_original == "V":
            if sc.aplicarFatorR and sc.fatorR >= 0.28:
                anexo_aplicado = "III"
                migrado_fator_r = True
                diags.append(
                    DiagnosticoRegra(
                        codigo="VSN-012",
                        severidade="info",
                        campo="simplesConfig.fatorR",
                        mensagem=(
                            f"Fator R de {sc.fatorR * 100:.1f}% (>= 28%) enquadrou a operacao "
                            "no Anexo III em vez do Anexo V, reduzindo a aliquota efetiva do DAS."
                        ),
                        fundamentacao="LC 123/2006, Art. 18 §5o-J",
                    )
                )
            else:
                diags.append(
                    DiagnosticoRegra(
                        codigo="VSN-013",
                        severidade="alerta",
                        campo="simplesConfig.fatorR",
                        mensagem=(
                            f"Fator R de {sc.fatorR * 100:.1f}% (< 28%) ou desabilitado: mantida tributacao "
                            "no Anexo V (aliquotas a partir de 15,5%)."
                        ),
                        fundamentacao="LC 123/2006, Art. 18 §5o-M",
                    )
                )

        sublimite_ativo = sc.impedimentoSublimite or sc.rbt12 > 3_600_000.0
        if sublimite_ativo:
            diags.append(
                DiagnosticoRegra(
                    codigo="VSN-021",
                    severidade="alerta",
                    campo="simplesConfig.impedimentoSublimite",
                    mensagem=(
                        "Impedimento por sublimite estadual (RBT12 > R$ 3,6M ou flag ativa): "
                        "IBS e CBS apurados fora do DAS pelo Regime Regular."
                    ),
                    fundamentacao="LC 123/2006 Art. 19 e LC 214/2025 Art. 41",
                )
            )

        recolhe_por_fora = sc.recolhePorFora or sublimite_ativo
        if sc.recolhePorFora and not sublimite_ativo:
            diags.append(
                DiagnosticoRegra(
                    codigo="VSN-030",
                    severidade="info",
                    campo="simplesConfig.recolhePorFora",
                    mensagem=(
                        "Opcao pelo regime hibrido (Art. 41 LC 214/2025): IBS e CBS recolhidos por fora "
                        "do DAS permitindo transferencia integral de credito aos clientes B2B."
                    ),
                    fundamentacao="LC 214/2025, Art. 41 §1o",
                )
            )

        faixa_num, aliq_nom, pd, peso_icms_iss_global = self._lookup_faixa_simples(anexo_aplicado, sc.rbt12)
        aliq_efetiva_das = self._aliquota_efetiva_simples(sc.rbt12, aliq_nom, pd)

        itens_sn: list[SimplesNacionalItemResult] = []
        tot_base = 0.0
        tot_das_res = 0.0
        tot_cbs = 0.0
        tot_ibs_uf = 0.0
        tot_ibs_mun = 0.0
        tot_is = 0.0
        tot_cred = 0.0
        tem_is = False

        for item_in, rg_obj in zip(req.itens, rg.objetos):
            item_anexo_orig: AnexoSimples = item_in.anexoSimples or anexo_original
            item_anexo_ef: AnexoSimples = "III" if (item_anexo_orig == "V" and sc.aplicarFatorR and sc.fatorR >= 0.28) else item_anexo_orig
            _, i_nom, i_pd, i_peso_icms_iss = self._lookup_faixa_simples(item_anexo_ef, sc.rbt12)
            i_aliq_das = self._aliquota_efetiva_simples(sc.rbt12, i_nom, i_pd)

            base_item = _r2(item_in.baseCalculo)
            val_is = rg_obj.tribCalc.valorIS
            if val_is > 0:
                tem_is = True

            memoria_sn: list[MemoriaCalculoEntry] = []

            if recolhe_por_fora:
                # Remove parcela de ICMS/ISS e PIS/COFINS do DAS e aplica IBS/CBS do Regime Regular
                fator_residual = max(0.20, 1.0 - i_peso_icms_iss - PIS_COFINS_WEIGHT_IN_DAS)
                aliq_das_residual = _r4(i_aliq_das * fator_residual)
                val_das_residual = _r2(base_item * (aliq_das_residual / 100.0))
                val_cbs = rg_obj.tribCalc.valorCBS
                val_ibs_uf = rg_obj.tribCalc.valorIBSUF
                val_ibs_mun = rg_obj.tribCalc.valorIBSMun
                credito_transf = _r2(val_cbs + val_ibs_uf + val_ibs_mun)

                memoria_sn.append(
                    MemoriaCalculoEntry(
                        tributo=f"DAS Residual (Anexo {item_anexo_ef} - IRPJ/CSLL/CPP)",
                        formula=f"{_fmt_brl(base_item)} x {aliq_das_residual:.2f}% (DAS sem IBS/CBS)",
                        baseCalculo=base_item,
                        aliquotaNominal=_r2(i_aliq_das),
                        reducaoAliquotaPct=_r2((1.0 - fator_residual) * 100.0),
                        aliquotaEfetiva=_r2(aliq_das_residual),
                        valor=val_das_residual,
                        fundamentacaoLegal="LC 123/2006 Art. 18 c/c LC 214/2025 Art. 41",
                    )
                )
                memoria_sn.append(
                    MemoriaCalculoEntry(
                        tributo="IBS + CBS por Fora (Regime Hibrido)",
                        formula=f"CBS {_fmt_brl(val_cbs)} + IBS UF {_fmt_brl(val_ibs_uf)} + IBS Mun {_fmt_brl(val_ibs_mun)}",
                        baseCalculo=rg_obj.tribCalc.baseCalculoIBSCBS,
                        aliquotaNominal=_r2(rg_obj.tribCalc.aliquotaEfetivaCBS + rg_obj.tribCalc.aliquotaEfetivaIBSUF + rg_obj.tribCalc.aliquotaEfetivaIBSMun),
                        reducaoAliquotaPct=rg_obj.tribCalc.reducaoAplicadaPct,
                        aliquotaEfetiva=_r2(rg_obj.tribCalc.aliquotaEfetivaCBS + rg_obj.tribCalc.aliquotaEfetivaIBSUF + rg_obj.tribCalc.aliquotaEfetivaIBSMun),
                        valor=credito_transf,
                        fundamentacaoLegal="LC 214/2025, Art. 41 §1o (credito integral B2B)",
                    )
                )
            else:
                # IBS e CBS recolhidos dentro do DAS unificado
                val_das_total = _r2(base_item * (i_aliq_das / 100.0))
                peso_ibs = i_peso_icms_iss if i_peso_icms_iss > 0 else 0.30
                peso_cbs = PIS_COFINS_WEIGHT_IN_DAS
                peso_residual = max(0.0, 1.0 - peso_ibs - peso_cbs)

                val_cbs = _r2(val_das_total * peso_cbs)
                val_ibs_total_item = _r2(val_das_total * peso_ibs)
                # Split proporcional entre IBS UF (60%) e IBS Mun (40%) dentro da guia DAS
                val_ibs_uf = _r2(val_ibs_total_item * 0.60)
                val_ibs_mun = _r2(val_ibs_total_item - val_ibs_uf)
                val_das_residual = _r2(val_das_total - val_cbs - val_ibs_uf - val_ibs_mun)
                credito_transf = _r2(val_cbs + val_ibs_uf + val_ibs_mun)

                memoria_sn.append(
                    MemoriaCalculoEntry(
                        tributo=f"DAS Unificado (Anexo {item_anexo_ef}, Faixa {faixa_num})",
                        formula=f"{_fmt_brl(base_item)} x {i_aliq_das:.2f}% = {_fmt_brl(val_das_total)} (inclui cota CBS/IBS)",
                        baseCalculo=base_item,
                        aliquotaNominal=_r2(i_nom),
                        reducaoAliquotaPct=0.0,
                        aliquotaEfetiva=_r2(i_aliq_das),
                        valor=val_das_total,
                        fundamentacaoLegal="LC 123/2006, Art. 18 (RBT12 x Aliq - PD) / RBT12",
                    )
                )

            if val_is > 0:
                memoria_sn.append(
                    MemoriaCalculoEntry(
                        tributo="Imposto Seletivo (IS - fora do DAS)",
                        formula=f"Incidencia cumulativa IS = {_fmt_brl(val_is)}",
                        baseCalculo=rg_obj.tribCalc.baseCalculoIS,
                        aliquotaNominal=_r2(item_in.impostoSeletivo.aliquotaAdValorem),
                        reducaoAliquotaPct=0.0,
                        aliquotaEfetiva=_r2((val_is / base_item * 100.0) if base_item > 0 else 0.0),
                        valor=val_is,
                        fundamentacaoLegal="LC 214/2025, Art. 413",
                    )
                )

            total_item_sn = _r2(val_das_residual + val_cbs + val_ibs_uf + val_ibs_mun + val_is)
            itens_sn.append(
                SimplesNacionalItemResult(
                    nObj=rg_obj.nObj,
                    descricao=item_in.descricao,
                    anexoAplicado=item_anexo_ef,
                    anexoOriginal=item_anexo_orig,
                    baseCalculo=base_item,
                    aliquotaEfetivaDAS=_r2(i_aliq_das),
                    valorDASResidual=val_das_residual,
                    valorCBS=val_cbs,
                    valorIBSUF=val_ibs_uf,
                    valorIBSMun=val_ibs_mun,
                    valorIS=val_is,
                    totalTributosItem=total_item_sn,
                    creditoTransferivelIBSCBS=credito_transf,
                    memoriaCalculo=memoria_sn,
                )
            )

            tot_base += base_item
            tot_das_res += val_das_residual
            tot_cbs += val_cbs
            tot_ibs_uf += val_ibs_uf
            tot_ibs_mun += val_ibs_mun
            tot_is += val_is
            tot_cred += credito_transf

        if tem_is:
            diags.append(
                DiagnosticoRegra(
                    codigo="VSN-035",
                    severidade="alerta",
                    campo="impostoSeletivo",
                    mensagem="Imposto Seletivo (IS) incide normalmente sobre operacoes do Simples Nacional, recolhido a parte do DAS.",
                    fundamentacao="LC 214/2025, Art. 413",
                )
            )

        tot_ibs = _r2(tot_ibs_uf + tot_ibs_mun)
        tot_tributos = _r2(tot_das_res + tot_cbs + tot_ibs + tot_is)
        carga_efetiva = _r2((tot_tributos / tot_base * 100.0) if tot_base > 0 else 0.0)

        return SimplesNacionalResponse(
            id=req.id,
            anexoOriginal=anexo_original,
            anexoAplicado=anexo_aplicado,
            faixaRbt12=faixa_num,
            rbt12=_r2(sc.rbt12),
            fatorR=_r4(sc.fatorR),
            migradoPorFatorR=migrado_fator_r,
            impedimentoSublimite=sublimite_ativo,
            recolhePorFora=recolhe_por_fora,
            aliquotaNominalAnexo=_r2(aliq_nom),
            parcelaDeduzir=_r2(pd),
            aliquotaEfetivaDAS=_r2(aliq_efetiva_das),
            itens=itens_sn,
            total=TotaisSimplesNacional(
                baseCalculoTotal=_r2(tot_base),
                valorDASResidual=_r2(tot_das_res),
                valorCBS=_r2(tot_cbs),
                valorIBSUF=_r2(tot_ibs_uf),
                valorIBSMun=_r2(tot_ibs_mun),
                valorIBSTotal=tot_ibs,
                valorIS=_r2(tot_is),
                totalTributos=tot_tributos,
                cargaEfetivaPct=carga_efetiva,
                creditoTransferivelTotal=_r2(tot_cred),
            ),
            diagnosticos=diags,
            engineMode="sandbox",
        )

    # -----------------------------------------------------------------------
    # 3. Comparador Lado a Lado
    # -----------------------------------------------------------------------

    async def simular_comparador(self, req: ComparadorRequest) -> ComparadorResponse:
        rg = await self.calcular_regime_geral(req)
        sn = await self.calcular_simples_nacional(req, regime_geral_ref=rg)

        tot_rg = rg.total.totalTributos
        tot_sn = sn.total.totalTributos
        diff_abs = _r2(abs(tot_rg - tot_sn))
        maior = max(tot_rg, tot_sn)
        diff_pct = _r2((diff_abs / maior * 100.0) if maior > 0 else 0.0)

        if abs(tot_rg - tot_sn) < 0.01:
            melhor: Any = "EMPATE"
            resumo = "Carga tributaria equivalente entre Regime Geral e Simples Nacional nesta operacao."
        elif tot_rg < tot_sn:
            melhor = "REGIME_GERAL"
            resumo = (
                f"Regime Geral economiza {_fmt_brl(diff_abs)} ({diff_pct:.1f}%) frente ao Simples Nacional, "
                "impulsionado por aliquotas reduzidas/aliquota zero ou menor carga efetiva sobre a operacao."
            )
        else:
            melhor = "SIMPLES_NACIONAL"
            resumo = (
                f"Simples Nacional (Anexo {sn.anexoAplicado}) economiza {_fmt_brl(diff_abs)} ({diff_pct:.1f}%) "
                f"frente ao Regime Geral. Avalie se clientes B2B exigem credito integral de IBS/CBS ({_fmt_brl(rg.total.valorCBS + rg.total.valorIBSTotal)})."
            )

        composicao = [
            ComparativoTributoChartItem(tributo="CBS", regimeGeral=rg.total.valorCBS, simplesNacional=sn.total.valorCBS),
            ComparativoTributoChartItem(tributo="IBS UF", regimeGeral=rg.total.valorIBSUF, simplesNacional=sn.total.valorIBSUF),
            ComparativoTributoChartItem(tributo="IBS Mun", regimeGeral=rg.total.valorIBSMun, simplesNacional=sn.total.valorIBSMun),
            ComparativoTributoChartItem(tributo="Imposto Seletivo", regimeGeral=rg.total.valorIS, simplesNacional=sn.total.valorIS),
            ComparativoTributoChartItem(tributo="DAS Residual", regimeGeral=0.0, simplesNacional=sn.total.valorDASResidual),
        ]

        return ComparadorResponse(
            regimeGeral=rg,
            simplesNacional=sn,
            economia=EconomiaComparativa(
                melhorRegime=melhor,
                diferencaAbsoluta=diff_abs,
                diferencaPercentual=diff_pct,
                totalRegimeGeral=tot_rg,
                totalSimplesNacional=tot_sn,
                resumoExecutivo=resumo,
            ),
            composicaoPorTributo=composicao,
            diagnosticosConsolidados=[*rg.diagnosticos, *sn.diagnosticos],
            engineMode=rg.engineMode,
        )

    # -----------------------------------------------------------------------
    # 4. Base de Calculo Unificada (Vigencia 2026-2033)
    # -----------------------------------------------------------------------

    async def calcular_base_unificada(self, req: BaseUnificadaRequest) -> BaseUnificadaResponse:
        if self.cfg.rfb_mode == "live" and self.cfg.rfb_gateway_url:
            await self._try_live_post_json(
                f"{self.cfg.rfb_gateway_url.rstrip('/')}/v1/base-calculo/unificada",
                req.model_dump(),
            )

        ano = req.anoFatoGerador
        bruto = _r2(max(0.0, req.vProd + req.vFrete + req.vSeg + req.vOutro - req.vDesc))
        avisos: list[AvisoVigencia] = []

        if req.natureza == "servico" and (req.vFrete > 0 or req.vSeg > 0):
            avisos.append(
                AvisoVigencia(
                    codigo="VIG-SERV-ACESS",
                    severidade="alerta",
                    mensagem="Operacao marcada como 'servico' possui valores de Frete/Seguro informados; verifique se compoem despesas acessorias do preco do servico.",
                    baseLegal="LC 214/2025, Art. 12 §1o",
                )
            )

        # Vigencia das deducoes de tributos por dentro
        deduz_pis_cofins = ano == 2026
        deduz_icms_fcp = ano <= 2032

        if ano == 2026:
            fase = "Ano-Teste (2026)"
            desc_fase = "Aliquotas-teste CBS (0,9%) e IBS (0,1%). PIS, COFINS, ICMS e FCP ainda existem e sao excluidos da base de IBS/CBS e IS."
            avisos.append(
                AvisoVigencia(
                    codigo="VIG-2026-TESTE",
                    severidade="info",
                    mensagem="Em 2026 vigoram aliquotas-teste (CBS 0,9% e IBS 0,1%) compensaveis com PIS/COFINS. Tributos 'por dentro' (PIS, COFINS, ICMS, FCP) sao deduzidos integralmente da base.",
                    baseLegal="LC 214/2025, Art. 343 e Art. 12 §2o",
                )
            )
        elif ano in (2027, 2028):
            fase = f"Extincao PIS/COFINS + Inicio CBS/IS ({ano})"
            desc_fase = "PIS e COFINS extintos (substituidos pela CBS plena). Apenas ICMS e FCP permanecem dedutiveis da base de calculo."
            if req.vPIS > 0 or req.vCOFINS > 0:
                avisos.append(
                    AvisoVigencia(
                        codigo="VIG-2027-PISCOFINS",
                        severidade="alerta",
                        mensagem=(
                            f"Em {ano}, PIS ({_fmt_brl(req.vPIS)}) e COFINS ({_fmt_brl(req.vCOFINS)}) ja estao extintos "
                            "e foram IGNORADOS na deducao da base de calculo."
                        ),
                        baseLegal="EC 132/2023 Art. 126 ADCT e LC 214/2025 Art. 344",
                    )
                )
        elif 2029 <= ano <= 2032:
            pct_red_icms = {2029: 10, 2030: 20, 2031: 30, 2032: 40}[ano]
            fase = f"Transicao Escalonada ICMS/ISS -{pct_red_icms}% ({ano})"
            desc_fase = f"PIS/COFINS extintos. ICMS/ISS sofrem reducao de {pct_red_icms}% com substituicao progressiva pelo IBS; valores remanescentes de ICMS/FCP ainda sao deduzidos."
            if req.vPIS > 0 or req.vCOFINS > 0:
                avisos.append(
                    AvisoVigencia(
                        codigo="VIG-2027-PISCOFINS",
                        severidade="alerta",
                        mensagem=f"Em {ano}, PIS/COFINS nao existem mais e foram ignorados na deducao da base.",
                        baseLegal="EC 132/2023 Art. 126 ADCT",
                    )
                )
            avisos.append(
                AvisoVigencia(
                    codigo="VIG-2029-TRANSICAO",
                    severidade="info",
                    mensagem=f"Ano de transicao {ano}: aliquotas de ICMS/ISS reduzidas em {pct_red_icms}% (equivalentes convertidos em IBS). ICMS/FCP efetivamente destacado continua dedutivel da base.",
                    baseLegal="EC 132/2023 Art. 128 ADCT",
                )
            )
        else:
            fase = "Plena Vigencia IVA Dual (2033+)"
            desc_fase = "Extincao definitiva de PIS, COFINS, ICMS, ISS e FCP. Nenhum tributo legado e deduzido da base de IBS/CBS/IS."
            if req.vPIS > 0 or req.vCOFINS > 0 or req.vICMS > 0 or req.vFCP > 0:
                avisos.append(
                    AvisoVigencia(
                        codigo="VIG-2033-PLENA",
                        severidade="alerta",
                        mensagem=(
                            f"Em 2033, PIS, COFINS, ICMS e FCP foram integralmente extintos. "
                            f"Total de {_fmt_brl(req.vPIS + req.vCOFINS + req.vICMS + req.vFCP)} informado foi IGNORADO na deducao."
                        ),
                        baseLegal="EC 132/2023 Art. 129 ADCT",
                    )
                )

        ded_pis = req.vPIS if deduz_pis_cofins else 0.0
        ded_cofins = req.vCOFINS if deduz_pis_cofins else 0.0
        ded_icms = req.vICMS if deduz_icms_fcp else 0.0
        ded_fcp = req.vFCP if deduz_icms_fcp else 0.0

        deducoes_aplicadas = _r2(ded_pis + ded_cofins + ded_icms + ded_fcp)
        tributos_ignorados = _r2((req.vPIS - ded_pis) + (req.vCOFINS - ded_cofins) + (req.vICMS - ded_icms) + (req.vFCP - ded_fcp))

        base_is = _r2(max(0.0, bruto - deducoes_aplicadas))
        base_rg = _r2(max(0.0, base_is + req.vIS))
        base_sn = _r2(max(0.0, bruto))

        composicao = [
            ComposicaoParcela(parcela="vProd (Produtos/Servicos)", valor=_r2(req.vProd), efeitoBaseRG="soma", efeitoBaseIS="soma", efeitoBaseSN="soma", observacao="Valor principal da operacao"),
            ComposicaoParcela(parcela="vFrete", valor=_r2(req.vFrete), efeitoBaseRG="soma", efeitoBaseIS="soma", efeitoBaseSN="soma", observacao="Integra valor da operacao (Art. 12 §1o)"),
            ComposicaoParcela(parcela="vSeg (Seguro)", valor=_r2(req.vSeg), efeitoBaseRG="soma", efeitoBaseIS="soma", efeitoBaseSN="soma", observacao="Integra valor da operacao"),
            ComposicaoParcela(parcela="vOutro (Outras despesas)", valor=_r2(req.vOutro), efeitoBaseRG="soma", efeitoBaseIS="soma", efeitoBaseSN="soma", observacao="Acessorias cobradas do adquirente"),
            ComposicaoParcela(parcela="vDesc (Desconto incond.)", valor=_r2(req.vDesc), efeitoBaseRG="deduz", efeitoBaseIS="deduz", efeitoBaseSN="deduz", observacao="Excluido da base (Art. 12 §2o)"),
            ComposicaoParcela(parcela="vIS (Imposto Seletivo)", valor=_r2(req.vIS), efeitoBaseRG="soma", efeitoBaseIS="ignorado", efeitoBaseSN="ignorado", observacao="Integra base IBS/CBS (Art. 12 §1o V), nao integra propria base IS"),
            ComposicaoParcela(parcela="vPIS", valor=_r2(req.vPIS), efeitoBaseRG="deduz" if deduz_pis_cofins else "ignorado", efeitoBaseIS="deduz" if deduz_pis_cofins else "ignorado", efeitoBaseSN="ignorado", observacao="Deduzido em 2026; extinto a partir de 2027"),
            ComposicaoParcela(parcela="vCOFINS", valor=_r2(req.vCOFINS), efeitoBaseRG="deduz" if deduz_pis_cofins else "ignorado", efeitoBaseIS="deduz" if deduz_pis_cofins else "ignorado", efeitoBaseSN="ignorado", observacao="Deduzido em 2026; extinto a partir de 2027"),
            ComposicaoParcela(parcela="vICMS", valor=_r2(req.vICMS), efeitoBaseRG="deduz" if deduz_icms_fcp else "ignorado", efeitoBaseIS="deduz" if deduz_icms_fcp else "ignorado", efeitoBaseSN="ignorado", observacao="Deduzido ate 2032; extinto em 2033"),
            ComposicaoParcela(parcela="vFCP", valor=_r2(req.vFCP), efeitoBaseRG="deduz" if deduz_icms_fcp else "ignorado", efeitoBaseIS="deduz" if deduz_icms_fcp else "ignorado", efeitoBaseSN="ignorado", observacao="Adicional ICMS deduzido ate 2032; extinto em 2033"),
        ]

        return BaseUnificadaResponse(
            anoFatoGerador=ano,
            tipoDocumento=req.tipoDocumento,
            natureza=req.natureza,
            valorBrutoOperacao=bruto,
            baseRG=base_rg,
            baseIS=base_is,
            baseSN=base_sn,
            deducoesAplicadasRG=deducoes_aplicadas,
            tributosIgnoradosPorVigencia=tributos_ignorados,
            faseTransicao=fase,
            descricaoTransicao=desc_fase,
            composicao=composicao,
            avisos=avisos,
            engineMode="sandbox",
        )

    # -----------------------------------------------------------------------
    # 5. Dados Abertos
    # -----------------------------------------------------------------------

    def resumo_dados_abertos(self) -> dict[str, Any]:
        return {
            "legislacao": "LC 214/2025 & NT 2026.005",
            "categorias": [
                {"id": "ncm", "titulo": "Tabela NCM (Bens & IS)", "total": len(DADOS_ABERTOS_CATALOG["ncm"])},
                {"id": "nbs", "titulo": "Tabela NBS (Servicos)", "total": len(DADOS_ABERTOS_CATALOG["nbs"])},
                {"id": "cst", "titulo": "CST & cClassTrib", "total": len(DADOS_ABERTOS_CATALOG["cst"])},
                {"id": "aliquotas", "titulo": "Aliquotas UF & Municipio", "total": len(DADOS_ABERTOS_CATALOG["aliquotas"])},
                {"id": "atividades-simples", "titulo": "Atividades Simples Nacional", "total": len(DADOS_ABERTOS_CATALOG["atividades-simples"])},
                {"id": "fundamentacoes", "titulo": "Fundamentacoes LC 214/2025", "total": len(DADOS_ABERTOS_CATALOG["fundamentacoes"])},
                {"id": "erros", "titulo": "Codigos REG-* e VSN-*", "total": len(DADOS_ABERTOS_CATALOG["erros"])},
            ],
        }

    def listar_dados_abertos(self, categoria: str, query: str | None = None) -> dict[str, Any]:
        key = categoria.lower().strip()
        if key not in DADOS_ABERTOS_CATALOG:
            raise HTTPException(
                status_code=404,
                detail=f"Categoria '{categoria}' nao encontrada. Disponiveis: {', '.join(sorted(DADOS_ABERTOS_CATALOG.keys()))}",
            )
        rows = DADOS_ABERTOS_CATALOG[key]
        if query and query.strip():
            needle = query.strip().lower()
            rows = [
                row
                for row in rows
                if any(needle in str(v).lower() for v in row.values())
            ]
        return {
            "categoria": key,
            "query": query or "",
            "total": len(rows),
            "itens": rows,
            "engineMode": "sandbox",
        }

    # -----------------------------------------------------------------------
    # 6. XML Studio (Geracao e Validacao NT 2026.005 com lxml)
    # -----------------------------------------------------------------------

    async def gerar_xml(self, req: XmlGenerateRequest) -> XmlGenerateResponse:
        sim_req = req.simulacao
        if sim_req is None:
            preset = PRESETS_BY_ID.get(req.presetId or "operacao_mista_rfb") or PRESETS_LIST[0]
            sim_req = preset.payload

        rg = await self.calcular_regime_geral(sim_req)

        def build_item_groups(obj: RegimeGeralObjeto) -> list[etree._Element]:
            nodes: list[etree._Element] = []
            if obj.tribCalc.valorIS > 0:
                is_el = etree.Element("IS")
                etree.SubElement(is_el, "CSTIS").text = "000"
                etree.SubElement(is_el, "cClassTribIS").text = "000001"
                etree.SubElement(is_el, "vBCIS").text = f"{obj.tribCalc.baseCalculoIS:.2f}"
                ad_val = next((m.aliquotaNominal for m in obj.memoriaCalculo if "Seletivo" in m.tributo), 0.0)
                etree.SubElement(is_el, "pIS").text = f"{ad_val:.2f}"
                etree.SubElement(is_el, "vIS").text = f"{obj.tribCalc.valorIS:.2f}"
                nodes.append(is_el)

            ibscbs_el = etree.Element("IBSCBS")
            etree.SubElement(ibscbs_el, "CST").text = obj.cst
            etree.SubElement(ibscbs_el, "cClassTrib").text = obj.cClassTrib
            g_ibscbs = etree.SubElement(ibscbs_el, "gIBSCBS")
            etree.SubElement(g_ibscbs, "vBC").text = f"{obj.tribCalc.baseCalculoIBSCBS:.2f}"

            g_uf = etree.SubElement(g_ibscbs, "gIBSUF")
            etree.SubElement(g_uf, "pIBSUF").text = f"{obj.tribCalc.aliquotaEfetivaIBSUF:.2f}"
            if obj.tribCalc.reducaoAplicadaPct > 0:
                g_red_uf = etree.SubElement(g_uf, "gRed")
                etree.SubElement(g_red_uf, "pRedAliq").text = f"{obj.tribCalc.reducaoAplicadaPct:.2f}"
                etree.SubElement(g_red_uf, "pAliqEfet").text = f"{obj.tribCalc.aliquotaEfetivaIBSUF:.2f}"
            etree.SubElement(g_uf, "vIBSUF").text = f"{obj.tribCalc.valorIBSUF:.2f}"

            g_mun = etree.SubElement(g_ibscbs, "gIBSMun")
            etree.SubElement(g_mun, "pIBSMun").text = f"{obj.tribCalc.aliquotaEfetivaIBSMun:.2f}"
            if obj.tribCalc.reducaoAplicadaPct > 0:
                g_red_mun = etree.SubElement(g_mun, "gRed")
                etree.SubElement(g_red_mun, "pRedAliq").text = f"{obj.tribCalc.reducaoAplicadaPct:.2f}"
                etree.SubElement(g_red_mun, "pAliqEfet").text = f"{obj.tribCalc.aliquotaEfetivaIBSMun:.2f}"
            etree.SubElement(g_mun, "vIBSMun").text = f"{obj.tribCalc.valorIBSMun:.2f}"

            g_cbs = etree.SubElement(g_ibscbs, "gCBS")
            etree.SubElement(g_cbs, "pCBS").text = f"{obj.tribCalc.aliquotaEfetivaCBS:.2f}"
            if obj.tribCalc.reducaoAplicadaPct > 0:
                g_red_cbs = etree.SubElement(g_cbs, "gRed")
                etree.SubElement(g_red_cbs, "pRedAliq").text = f"{obj.tribCalc.reducaoAplicadaPct:.2f}"
                etree.SubElement(g_red_cbs, "pAliqEfet").text = f"{obj.tribCalc.aliquotaEfetivaCBS:.2f}"
            etree.SubElement(g_cbs, "vCBS").text = f"{obj.tribCalc.valorCBS:.2f}"
            nodes.append(ibscbs_el)
            return nodes

        if req.subtipo == "grupo":
            first_obj = rg.objetos[0]
            if first_obj.tribCalc.valorIS > 0 or len(rg.objetos) > 1:
                # Se houver multiplos itens ou IS, envolve em <imposto> conforme leiaute NT 2026.005
                root = etree.Element("imposto")
                for obj in rg.objetos:
                    if len(rg.objetos) > 1:
                        det_el = etree.SubElement(root, "detImposto", nItem=str(obj.nObj))
                        for node in build_item_groups(obj):
                            det_el.append(node)
                    else:
                        for node in build_item_groups(obj):
                            root.append(node)
            else:
                root = build_item_groups(first_obj)[0]
        else:
            if req.tipo == "nfse":
                root = etree.Element("NFSe", versao="1.01")
                inf = etree.SubElement(root, "infNFSe", Id=f"NFS{sim_req.municipio}202600001")
                etree.SubElement(inf, "xLocEmi").text = sim_req.municipioNome
                etree.SubElement(inf, "cLocIncid").text = sim_req.municipio
                etree.SubElement(inf, "dhProc").text = sim_req.dhFatoGerador
                first_obj = rg.objetos[0]
                for node in build_item_groups(first_obj):
                    inf.append(node)
            else:
                mod = "55" if req.tipo == "nfe" else "65"
                root = etree.Element("NFe")
                inf = etree.SubElement(root, "infNFe", versao="4.00", Id=f"NFe35260712345678000199{mod}0010000001011000001019")
                ide = etree.SubElement(inf, "ide")
                etree.SubElement(ide, "cUF").text = sim_req.municipio[:2] if len(sim_req.municipio) >= 2 else "35"
                etree.SubElement(ide, "mod").text = mod
                etree.SubElement(ide, "dhEmi").text = sim_req.dhFatoGerador
                etree.SubElement(ide, "cMunFG").text = sim_req.municipio
                for obj in rg.objetos:
                    det = etree.SubElement(inf, "det", nItem=str(obj.nObj))
                    prod = etree.SubElement(det, "prod")
                    etree.SubElement(prod, "xProd").text = obj.descricao
                    if obj.ncm:
                        etree.SubElement(prod, "NCM").text = obj.ncm
                    if obj.nbs:
                        etree.SubElement(prod, "cNBS").text = obj.nbs
                    etree.SubElement(prod, "vProd").text = f"{obj.tribCalc.baseCalculoOriginal:.2f}"
                    imp = etree.SubElement(det, "imposto")
                    for node in build_item_groups(obj):
                        imp.append(node)
                total_el = etree.SubElement(inf, "total")
                tot_ibscbs = etree.SubElement(total_el, "IBSCBSTot")
                etree.SubElement(tot_ibscbs, "vBCIBSCBS").text = f"{rg.total.baseIBSCBSTotal:.2f}"
                etree.SubElement(tot_ibscbs, "vCBS").text = f"{rg.total.valorCBS:.2f}"
                etree.SubElement(tot_ibscbs, "vIBS").text = f"{rg.total.valorIBSTotal:.2f}"
                if rg.total.valorIS > 0:
                    etree.SubElement(tot_ibscbs, "vIS").text = f"{rg.total.valorIS:.2f}"

        xml_bytes = etree.tostring(root, pretty_print=True, xml_declaration=True, encoding="UTF-8")
        xml_text = xml_bytes.decode("utf-8")

        val_res = await self.validar_xml(XmlValidateRequest(xml=xml_text, tipo=req.tipo, subtipo=req.subtipo))
        return XmlGenerateResponse(
            xml=xml_text,
            tipo=req.tipo,
            subtipo=req.subtipo,
            valido=val_res.valido,
            resumoTributos={
                "itens": len(rg.objetos),
                "baseIBSCBSTotal": rg.total.baseIBSCBSTotal,
                "valorCBS": rg.total.valorCBS,
                "valorIBSUF": rg.total.valorIBSUF,
                "valorIBSMun": rg.total.valorIBSMun,
                "valorIS": rg.total.valorIS,
                "totalTributos": rg.total.totalTributos,
            },
            engineMode=rg.engineMode,
        )

    @staticmethod
    def _local_name(tag: str) -> str:
        return tag.split("}", 1)[-1] if "}" in tag else tag

    @classmethod
    def _find_descendants(cls, elem: etree._Element, name: str) -> list[etree._Element]:
        return [el for el in elem.iter() if isinstance(el.tag, str) and cls._local_name(el.tag) == name]

    @classmethod
    def _find_child(cls, elem: etree._Element, name: str) -> etree._Element | None:
        for child in elem:
            if isinstance(child.tag, str) and cls._local_name(child.tag) == name:
                return child
        return None

    async def validar_xml(self, req: XmlValidateRequest) -> XmlValidateResponse:
        erros: list[XmlValidationErrorItem] = []
        resumo: dict[str, Any] = {
            "raiz": None,
            "gruposIBSCBS": 0,
            "gruposIS": 0,
            "totalCBS": 0.0,
            "totalIBSUF": 0.0,
            "totalIBSMun": 0.0,
            "totalIS": 0.0,
            "cstsEncontrados": [],
        }

        raw = req.xml.strip()
        if not raw:
            return XmlValidateResponse(
                valido=False,
                tipo=req.tipo,
                subtipo=req.subtipo,
                erros=[
                    XmlValidationErrorItem(
                        linha=1,
                        coluna=1,
                        codigo="XML-001",
                        severidade="erro",
                        mensagem="Documento XML vazio.",
                    )
                ],
                resumoTags=resumo,
                engineMode="sandbox",
            )

        parser = etree.XMLParser(resolve_entities=False, no_network=True, remove_comments=False)
        try:
            root = etree.fromstring(raw.encode("utf-8"), parser=parser)
        except etree.XMLSyntaxError as exc:
            line, col = exc.position if exc.position else (1, 1)
            erros.append(
                XmlValidationErrorItem(
                    linha=line,
                    coluna=col,
                    codigo="XML-SYNTAX",
                    severidade="erro",
                    mensagem=f"Erro de sintaxe XML na linha {line}, coluna {col}: {exc.msg}",
                )
            )
            return XmlValidateResponse(
                valido=False,
                tipo=req.tipo,
                subtipo=req.subtipo,
                erros=erros,
                resumoTags=resumo,
                engineMode="sandbox",
            )

        root_name = self._local_name(root.tag)
        resumo["raiz"] = root_name

        # Verifica envelope esperado quando subtipo == nota
        if req.subtipo == "nota":
            expected_roots = {"nfse": {"NFSe", "infNFSe"}, "nfe": {"NFe", "nfeProc", "infNFe"}, "nfce": {"NFe", "nfeProc", "infNFe"}}[req.tipo]
            if root_name not in expected_roots:
                erros.append(
                    XmlValidationErrorItem(
                        linha=root.sourceline or 1,
                        coluna=1,
                        codigo="NT-ROOT",
                        severidade="erro",
                        mensagem=f"Raiz '<{root_name}>' incompativel com tipo='{req.tipo}' subtipo='nota'. Esperado: {', '.join(sorted(expected_roots))}.",
                    )
                )

        ibscbs_nodes = self._find_descendants(root, "IBSCBS")
        is_nodes = self._find_descendants(root, "IS")
        resumo["gruposIBSCBS"] = len(ibscbs_nodes)
        resumo["gruposIS"] = len(is_nodes)

        if not ibscbs_nodes:
            erros.append(
                XmlValidationErrorItem(
                    linha=root.sourceline or 1,
                    coluna=1,
                    codigo="NT-001",
                    severidade="erro",
                    mensagem="Grupo obrigatorio <IBSCBS> nao encontrado no XML (NT 2026.005).",
                )
            )

        csts_found: list[str] = []
        tot_cbs = 0.0
        tot_ibs_uf = 0.0
        tot_ibs_mun = 0.0
        tot_is = 0.0

        def parse_float_field(parent: etree._Element, tag_name: str, required: bool = True) -> float | None:
            child = self._find_child(parent, tag_name)
            if child is None or child.text is None or not child.text.strip():
                if required:
                    erros.append(
                        XmlValidationErrorItem(
                            linha=parent.sourceline or 1,
                            coluna=1,
                            codigo=f"NT-MISS-{tag_name}",
                            severidade="erro",
                            mensagem=f"Tag obrigatoria <{tag_name}> ausente em <{self._local_name(parent.tag)}>.",
                        )
                    )
                return None
            try:
                val = float(child.text.strip())
                if val < 0:
                    erros.append(
                        XmlValidationErrorItem(
                            linha=child.sourceline or 1,
                            coluna=1,
                            codigo=f"NT-NEG-{tag_name}",
                            severidade="erro",
                            mensagem=f"Valor negativo nao permitido em <{tag_name}>: {val}.",
                        )
                    )
                return val
            except ValueError:
                erros.append(
                    XmlValidationErrorItem(
                        linha=child.sourceline or 1,
                        coluna=1,
                        codigo=f"NT-NUM-{tag_name}",
                        severidade="erro",
                        mensagem=f"Valor numerico invalido em <{tag_name}>: '{child.text.strip()}'.",
                    )
                )
                return None

        for node in ibscbs_nodes:
            cst_el = self._find_child(node, "CST")
            cclass_el = self._find_child(node, "cClassTrib")
            if cst_el is None or not (cst_el.text and cst_el.text.strip()):
                erros.append(
                    XmlValidationErrorItem(
                        linha=node.sourceline or 1,
                        coluna=1,
                        codigo="NT-CST",
                        severidade="erro",
                        mensagem="Tag obrigatoria <CST> ausente dentro de <IBSCBS>.",
                    )
                )
            else:
                cst_val = cst_el.text.strip()
                csts_found.append(cst_val)
                if len(cst_val) != 3 or not cst_val.isdigit() or cst_val not in VALID_CST_CODES:
                    erros.append(
                        XmlValidationErrorItem(
                            linha=cst_el.sourceline or 1,
                            coluna=1,
                            codigo="NT-CST-INV",
                            severidade="erro",
                            mensagem=f"CST '{cst_val}' invalido na NT 2026.005 (esperado codigo de 3 digitos valido).",
                        )
                    )

            if cclass_el is None or not (cclass_el.text and cclass_el.text.strip()):
                erros.append(
                    XmlValidationErrorItem(
                        linha=node.sourceline or 1,
                        coluna=1,
                        codigo="NT-CCLASS",
                        severidade="erro",
                        mensagem="Tag obrigatoria <cClassTrib> ausente dentro de <IBSCBS>.",
                    )
                )
            else:
                cc_val = cclass_el.text.strip()
                if len(cc_val) != 6 or not cc_val.isdigit():
                    erros.append(
                        XmlValidationErrorItem(
                            linha=cclass_el.sourceline or 1,
                            coluna=1,
                            codigo="NT-CCLASS-FMT",
                            severidade="erro",
                            mensagem=f"cClassTrib '{cc_val}' deve conter exatamente 6 digitos numericos.",
                        )
                    )

            g_ibscbs = self._find_child(node, "gIBSCBS")
            if g_ibscbs is None:
                erros.append(
                    XmlValidationErrorItem(
                        linha=node.sourceline or 1,
                        coluna=1,
                        codigo="NT-GIBSCBS",
                        severidade="erro",
                        mensagem="Subgrupo obrigatorio <gIBSCBS> ausente dentro de <IBSCBS>.",
                    )
                )
                continue

            vbc = parse_float_field(g_ibscbs, "vBC")

            for grp_name, p_tag, v_tag in [
                ("gIBSUF", "pIBSUF", "vIBSUF"),
                ("gIBSMun", "pIBSMun", "vIBSMun"),
                ("gCBS", "pCBS", "vCBS"),
            ]:
                grp = self._find_child(g_ibscbs, grp_name)
                if grp is None:
                    erros.append(
                        XmlValidationErrorItem(
                            linha=g_ibscbs.sourceline or 1,
                            coluna=1,
                            codigo=f"NT-MISS-{grp_name}",
                            severidade="erro",
                            mensagem=f"Subgrupo obrigatorio <{grp_name}> ausente em <gIBSCBS>.",
                        )
                    )
                    continue
                p_val = parse_float_field(grp, p_tag)
                v_val = parse_float_field(grp, v_tag)
                if v_val is not None:
                    if v_tag == "vCBS":
                        tot_cbs += v_val
                    elif v_tag == "vIBSUF":
                        tot_ibs_uf += v_val
                    elif v_tag == "vIBSMun":
                        tot_ibs_mun += v_val
                if vbc is not None and p_val is not None and v_val is not None:
                    esperado = _r2(vbc * p_val / 100.0)
                    if abs(esperado - v_val) > 0.05:
                        erros.append(
                            XmlValidationErrorItem(
                                linha=grp.sourceline or 1,
                                coluna=1,
                                codigo=f"NT-CALC-{v_tag}",
                                severidade="alerta",
                                mensagem=(
                                    f"Divergencia aritmetica em <{v_tag}>: informado {v_val:.2f}, "
                                    f"esperado {esperado:.2f} (vBC {vbc:.2f} x {p_val:.2f}%)."
                                ),
                            )
                        )

        for is_node in is_nodes:
            parse_float_field(is_node, "vBCIS")
            v_is = parse_float_field(is_node, "vIS")
            if v_is is not None:
                tot_is += v_is

        resumo["totalCBS"] = _r2(tot_cbs)
        resumo["totalIBSUF"] = _r2(tot_ibs_uf)
        resumo["totalIBSMun"] = _r2(tot_ibs_mun)
        resumo["totalIS"] = _r2(tot_is)
        resumo["cstsEncontrados"] = sorted(set(csts_found))

        has_errors = any(e.severidade == "erro" for e in erros)
        return XmlValidateResponse(
            valido=not has_errors,
            tipo=req.tipo,
            subtipo=req.subtipo,
            erros=erros,
            resumoTags=resumo,
            engineMode="sandbox",
        )

    # -----------------------------------------------------------------------
    # 7. Gerador DANFSe PDF Real (fpdf2) com stc=0|1|2 e canhoto
    # -----------------------------------------------------------------------

    async def gerar_danfse_pdf(self, xml_str: str, stc: int = 0, canhoto: bool = False) -> tuple[bytes, EngineMode]:
        live_pdf = await self._try_live_post_xml_pdf(xml_str, stc=stc, canhoto=canhoto)
        if live_pdf is not None:
            return live_pdf, "live"

        raw = xml_str.strip()
        if not raw:
            raise HTTPException(status_code=422, detail="XML da NFS-e nao pode estar vazio.")

        parser = etree.XMLParser(resolve_entities=False, no_network=True)
        try:
            root = etree.fromstring(raw.encode("utf-8"), parser=parser)
        except etree.XMLSyntaxError as exc:
            line, col = exc.position if exc.position else (1, 1)
            raise HTTPException(
                status_code=422,
                detail=f"XML NFS-e malformado na linha {line}, coluna {col}: {exc.msg}",
            ) from exc

        def get_text(tag: str, default: str = "-") -> str:
            nodes = self._find_descendants(root, tag)
            for n in nodes:
                if n.text and n.text.strip():
                    return _latin1_safe(n.text.strip())
            return _latin1_safe(default)

        def get_nested_text(parent_tag: str, child_tag: str, default: str = "-") -> str:
            for p in self._find_descendants(root, parent_tag):
                for c in self._find_descendants(p, child_tag):
                    if c.text and c.text.strip():
                        return _latin1_safe(c.text.strip())
            return _latin1_safe(default)

        def get_float(tag: str) -> float:
            txt = get_text(tag, "0")
            try:
                return float(txt.replace(",", "."))
            except ValueError:
                return 0.0

        inf_nodes = self._find_descendants(root, "infNFSe")
        chave_acesso = _latin1_safe(inf_nodes[0].attrib.get("Id", "NFS3550308202600000000000000000000000000000001")) if inf_nodes else "NFS-NAO-INFORMADA"
        numero_nfse = get_text("nNFSe", get_text("nDFSe", "000001"))
        dh_proc = get_text("dhProc", get_text("dhEmi", "2026-07-15T10:30:00-03:00"))
        competencia = get_text("dCompet", dh_proc[:10])
        loc_emi = get_text("xLocEmi", "Sao Paulo")
        loc_incid = get_text("xLocIncid", loc_emi)

        emit_cnpj = get_nested_text("emit", "CNPJ", "00.000.000/0001-00")
        emit_nome = get_nested_text("emit", "xNome", "PRESTADOR NAO INFORMADO")
        emit_im = get_nested_text("emit", "IM", "-")
        emit_end = f"{get_nested_text('emit', 'xLgr', '')}, {get_nested_text('emit', 'nro', '')} - {get_nested_text('emit', 'xBairro', '')} / {get_nested_text('emit', 'UF', '')}".strip(" ,-/")

        toma_doc = get_nested_text("toma", "CNPJ", get_nested_text("toma", "CPF", "-"))
        toma_nome = get_nested_text("toma", "xNome", "TOMADOR NAO INFORMADO")
        toma_email = get_nested_text("toma", "email", "-")
        toma_end = f"{get_nested_text('toma', 'xLgr', '')}, {get_nested_text('toma', 'nro', '')} - {get_nested_text('toma', 'xBairro', '')} / {get_nested_text('toma', 'UF', '')}".strip(" ,-/")

        trib_nac = get_text("xTribNac", get_text("cTribNac", "-"))
        nbs_txt = get_text("xNBS", get_text("cNBS", "-"))
        desc_serv = get_text("xDescServ", "Prestacao de servicos conforme contrato.")

        v_serv = get_float("vServ") or get_float("vBC")
        v_bc = get_float("vBC") or v_serv
        v_iss = get_float("vISSQN")
        v_liq = get_float("vLiq") or v_serv
        v_cbs = get_float("vCBS")
        p_cbs = get_float("pCBS")
        v_ibs_uf = get_float("vIBSUF")
        p_ibs_uf = get_float("pIBSUF")
        v_ibs_mun = get_float("vIBSMun")
        p_ibs_mun = get_float("pIBSMun")
        cst_ibscbs = get_text("CST", "000")
        cclass_ibscbs = get_text("cClassTrib", "000001")

        pdf = FPDF(orientation="P", unit="mm", format="A4")
        pdf.set_auto_page_break(auto=True, margin=12)
        pdf.add_page()
        pdf.set_margins(10, 10, 10)

        # Canhoto destacavel opcional no topo
        if canhoto:
            pdf.set_fill_color(245, 247, 250)
            pdf.set_draw_color(100, 116, 139)
            pdf.set_font("Helvetica", "B", 7.5)
            pdf.cell(145, 6, _latin1_safe(f"RECEBEMOS DE {emit_nome[:48]} OS SERVICOS CONSTANTES NA NFS-e INDICADA AO LADO"), border="LTR", fill=True)
            pdf.cell(45, 6, _latin1_safe("NFS-e / PADRAO NACIONAL"), border="LTR", align="C", fill=True, new_x="LMARGIN", new_y="NEXT")

            pdf.set_font("Helvetica", "", 7)
            pdf.cell(45, 9, _latin1_safe("DATA DE RECEBIMENTO: ____/____/______"), border="LBR")
            pdf.cell(100, 9, _latin1_safe("IDENTIFICACAO E ASSINATURA DO RECEBEDOR:"), border="LBR")
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(45, 9, _latin1_safe(f"No {numero_nfse}"), border="LBR", align="C", new_x="LMARGIN", new_y="NEXT")

            pdf.ln(2)
            y_cut = pdf.get_y()
            pdf.set_dash_pattern(dash=2, gap=1.5)
            pdf.line(10, y_cut, 200, y_cut)
            pdf.set_dash_pattern()
            pdf.ln(3)

        # Cabecalho oficial DANFSe
        pdf.set_fill_color(15, 23, 42)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Helvetica", "B", 12)
        pdf.cell(140, 11, _latin1_safe("  DANFSe - DOCUMENTO AUXILIAR DA NFS-e"), border=1, fill=True)
        pdf.set_font("Helvetica", "B", 8.5)
        stc_label = {0: "NORMAL", 1: "CANCELADA", 2: "SUBSTITUIDA"}.get(stc, "NORMAL")
        pdf.cell(50, 11, _latin1_safe(f"SITUACAO: {stc_label}"), border=1, align="C", fill=True, new_x="LMARGIN", new_y="NEXT")

        pdf.set_text_color(15, 23, 42)
        pdf.set_fill_color(241, 245, 249)
        pdf.set_font("Helvetica", "B", 7.5)
        pdf.cell(190, 5.5, _latin1_safe(f"  CHAVE DE ACESSO DA NFS-e: {chave_acesso}"), border=1, fill=True, new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 8)
        pdf.cell(48, 7, _latin1_safe(f"  Numero NFS-e: {numero_nfse}"), border=1)
        pdf.cell(52, 7, _latin1_safe(f"  Data/Hora Emissao: {dh_proc[:19]}"), border=1)
        pdf.cell(40, 7, _latin1_safe(f"  Competencia: {competencia}"), border=1)
        pdf.cell(50, 7, _latin1_safe(f"  Municipio: {loc_emi[:20]}"), border=1, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2.5)

        def section_title(title: str) -> None:
            pdf.set_fill_color(226, 232, 240)
            pdf.set_text_color(15, 23, 42)
            pdf.set_font("Helvetica", "B", 8.5)
            pdf.cell(190, 6, _latin1_safe(f"  {title}"), border=1, fill=True, new_x="LMARGIN", new_y="NEXT")

        # Prestador
        section_title("PRESTADOR DE SERVICOS (EMITENTE)")
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.cell(125, 6.5, _latin1_safe(f"  Razao Social: {emit_nome[:58]}"), border="LR")
        pdf.set_font("Helvetica", "", 8)
        pdf.cell(65, 6.5, _latin1_safe(f"  CNPJ: {emit_cnpj} | IM: {emit_im}"), border="LR", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(190, 6, _latin1_safe(f"  Endereco: {emit_end[:95]}"), border="LBR", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2.5)

        # Tomador
        section_title("TOMADOR DE SERVICOS")
        pdf.set_font("Helvetica", "B", 8.5)
        pdf.cell(125, 6.5, _latin1_safe(f"  Razao Social / Nome: {toma_nome[:55]}"), border="LR")
        pdf.set_font("Helvetica", "", 8)
        pdf.cell(65, 6.5, _latin1_safe(f"  CNPJ/CPF: {toma_doc}"), border="LR", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(125, 6, _latin1_safe(f"  Endereco: {toma_end[:62]}"), border="LBR")
        pdf.cell(65, 6, _latin1_safe(f"  E-mail: {toma_email[:30]}"), border="LBR", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2.5)

        # Servico
        section_title("DISCRIMINACAO DOS SERVICOS E CLASSIFICACAO NBS")
        pdf.set_font("Helvetica", "", 8)
        pdf.cell(190, 6, _latin1_safe(f"  Tributacao Nacional: {trib_nac[:92]}"), border="LR", new_x="LMARGIN", new_y="NEXT")
        pdf.cell(120, 6, _latin1_safe(f"  NBS: {nbs_txt[:60]}"), border="LBR")
        pdf.cell(70, 6, _latin1_safe(f"  Local Incidencia: {loc_incid[:30]}"), border="LBR", new_x="LMARGIN", new_y="NEXT")
        pdf.multi_cell(190, 5.2, _latin1_safe(f"  Descricao: {desc_serv}"), border="LBR")
        pdf.ln(2.5)

        # Quadro de Valores - Reforma Tributaria (LC 214/2025)
        section_title("APURACAO REFORMA TRIBUTARIA - IBS / CBS (LC 214/2025 & NT 2026.005)")
        pdf.set_font("Helvetica", "B", 7.5)
        pdf.set_fill_color(248, 250, 252)
        headers = [("CST / cClassTrib", 35), ("Base IBS/CBS", 32), ("CBS (Federal)", 41), ("IBS Estadual (UF)", 41), ("IBS Municipal", 41)]
        for h_txt, w in headers:
            pdf.cell(w, 6, _latin1_safe(h_txt), border=1, align="C", fill=True)
        pdf.ln()

        pdf.set_font("Helvetica", "", 8)
        pdf.cell(35, 7, _latin1_safe(f"{cst_ibscbs} / {cclass_ibscbs}"), border=1, align="C")
        pdf.cell(32, 7, _latin1_safe(_fmt_brl(v_bc)), border=1, align="R")
        pdf.cell(41, 7, _latin1_safe(f"{p_cbs:.2f}% | {_fmt_brl(v_cbs)}"), border=1, align="R")
        pdf.cell(41, 7, _latin1_safe(f"{p_ibs_uf:.2f}% | {_fmt_brl(v_ibs_uf)}"), border=1, align="R")
        pdf.cell(41, 7, _latin1_safe(f"{p_ibs_mun:.2f}% | {_fmt_brl(v_ibs_mun)}"), border=1, align="R", new_x="LMARGIN", new_y="NEXT")
        pdf.ln(2.5)

        # Totais da NFS-e
        section_title("TOTAIS DA NOTA FISCAL DE SERVICOS")
        pdf.set_font("Helvetica", "", 8.5)
        pdf.cell(47.5, 8, _latin1_safe(f"  Valor Servicos: {_fmt_brl(v_serv)}"), border=1)
        pdf.cell(47.5, 8, _latin1_safe(f"  ISSQN: {_fmt_brl(v_iss)}"), border=1)
        pdf.cell(47.5, 8, _latin1_safe(f"  Total IBS+CBS: {_fmt_brl(v_cbs + v_ibs_uf + v_ibs_mun)}"), border=1)
        pdf.set_font("Helvetica", "B", 9)
        pdf.cell(47.5, 8, _latin1_safe(f"  Liquido: {_fmt_brl(v_liq)}"), border=1, new_x="LMARGIN", new_y="NEXT")
        pdf.ln(3)

        pdf.set_font("Helvetica", "I", 7)
        pdf.set_text_color(100, 116, 139)
        pdf.multi_cell(
            190,
            4.5,
            _latin1_safe(
                "Documento gerado pelo RFB RTC Workbench (Padrao Nacional NFS-e / LC 214/2025 & NT 2026.005). "
                "Em modo sandbox destina-se a simulacao, homologacao e auditoria tecnica de leiautes fiscais."
            ),
        )

        # Marca d'agua diagonal para stc=1 (Cancelada) ou stc=2 (Substituida)
        if stc in (1, 2):
            watermark_text = "NFS-e CANCELADA - SEM VALOR FISCAL" if stc == 1 else "NFS-e SUBSTITUIDA"
            if stc == 1:
                pdf.set_text_color(220, 38, 38)
            else:
                pdf.set_text_color(217, 119, 6)
            pdf.set_font("Helvetica", "B", 26)
            with pdf.rotation(angle=35, x=105, y=145):
                pdf.text(30, 150, _latin1_safe(watermark_text))

        pdf_bytes = bytes(pdf.output())
        return pdf_bytes, "sandbox"


rfb_service = RFBWorkbenchService()
