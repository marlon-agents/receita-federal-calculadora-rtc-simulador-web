"""Modelos Pydantic v2 alinhados aos contratos oficiais RFB (LC 214/2025 & NT 2026.005)."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


EngineMode = Literal["live", "sandbox"]
AnexoSimples = Literal["I", "II", "III", "IV", "V"]
Severidade = Literal["erro", "alerta", "info"]


# ---------------------------------------------------------------------------
# Regime Geral & Simples Nacional / Comparador
# ---------------------------------------------------------------------------


class ImpostoSeletivoInput(BaseModel):
    """Configuracao opcional de Imposto Seletivo (IS) para um item."""

    habilitado: bool = False
    cstIS: str = Field(default="000", description="CST do Imposto Seletivo")
    cClassTribIS: str = Field(default="000001", description="Classificacao tributaria IS")
    aliquotaAdValorem: float = Field(default=0.0, ge=0.0, le=200.0, description="Aliquota ad valorem (%)")
    aliquotaAdRem: float = Field(default=0.0, ge=0.0, description="Aliquota ad rem (R$ por unidade)")
    baseCalculoIS: float | None = Field(default=None, ge=0.0, description="Base especifica do IS (opcional)")


class AliquotasNominaisInput(BaseModel):
    """Aliquotas nominais de referencia (em %)."""

    cbs: float = Field(default=8.80, ge=0.0, le=100.0)
    ibsUf: float = Field(default=10.70, ge=0.0, le=100.0)
    ibsMun: float = Field(default=7.00, ge=0.0, le=100.0)


class ItemSimulacaoInput(BaseModel):
    """Item individual de operacao fiscal (mercadoria ou servico)."""

    numero: int = Field(default=1, ge=1)
    descricao: str = Field(default="Item da operacao")
    ncm: str | None = Field(default=None, description="Codigo NCM (8 digitos) para bens")
    nbs: str | None = Field(default=None, description="Codigo NBS (9 digitos) para servicos")
    cst: str = Field(default="000", description="CST IBS/CBS conforme NT 2026.005")
    cClassTrib: str = Field(default="000001", description="Codigo de classificacao tributaria (6 digitos)")
    baseCalculo: float = Field(default=1000.0, ge=0.0, description="Valor base da operacao (R$)")
    quantidade: float = Field(default=1.0, gt=0.0)
    unidade: str = Field(default="UN")
    aliquotasNominais: AliquotasNominaisInput = Field(default_factory=AliquotasNominaisInput)
    impostoSeletivo: ImpostoSeletivoInput = Field(default_factory=ImpostoSeletivoInput)
    anexoSimples: AnexoSimples | None = Field(
        default=None,
        description="Sobrescrita opcional de Anexo do Simples para o item",
    )


class SimplesConfigInput(BaseModel):
    """Parametros do contribuinte optante pelo Simples Nacional (LC 123/2006 & LC 214/2025)."""

    anexo: AnexoSimples = Field(default="I")
    rbt12: float = Field(default=1_200_000.0, ge=0.0, le=4_800_000.0, description="Receita Bruta 12 meses (R$)")
    fatorR: float = Field(default=0.30, ge=0.0, le=1.0, description="Razao Folha/RBT12 (0.28 = 28%)")
    aplicarFatorR: bool = Field(default=True, description="Aplicar migracao Anexo V -> Anexo III quando Fator R >= 28%")
    impedimentoSublimite: bool = Field(
        default=False,
        description="Indica impedimento por sublimite estadual (R$ 3,6M) para IBS/CBS no DAS",
    )
    recolhePorFora: bool = Field(
        default=False,
        description="Opcao Art. 41 LC 214/2025: recolher IBS/CBS pelo regime regular para transferir credito integral",
    )
    crt: int = Field(default=1, ge=1, le=4, description="Codigo de Regime Tributario (1=SN, 2=SN excesso, 3=Normal, 4=MEI)")
    opSimpNac: int = Field(default=3, ge=1, le=3, description="Opcao Simples Nacional (1=Nao optante, 2=MEI, 3=ME/EPP)")


class ComparadorRequest(BaseModel):
    """Requisicao completa para simulacao Regime Geral, Simples Nacional ou Comparador."""

    id: str = Field(default="SIM-RFB-2026-001")
    versao: str = Field(default="1.0.0")
    dhFatoGerador: str = Field(default="2026-07-15T10:30:00-03:00")
    anoVigencia: int = Field(default=2026, ge=2026, le=2033)
    uf: str = Field(default="SP", min_length=2, max_length=2)
    municipio: str = Field(default="3550308", description="Codigo IBGE do municipio")
    municipioNome: str = Field(default="Sao Paulo")
    tpDoc: int = Field(default=55, description="55=NF-e, 65=NFC-e, 91=NFS-e/Nao Assistido")
    tpRegimeIBSCBS: int = Field(default=1)
    tpEnteGov: int = Field(default=0)
    simplesConfig: SimplesConfigInput = Field(default_factory=SimplesConfigInput)
    itens: list[ItemSimulacaoInput] = Field(min_length=1)


class MemoriaCalculoEntry(BaseModel):
    """Detalhamento auditavel de memoria de calculo por tributo."""

    tributo: str
    formula: str
    baseCalculo: float
    aliquotaNominal: float
    reducaoAliquotaPct: float
    aliquotaEfetiva: float
    valor: float
    fundamentacaoLegal: str


class DiagnosticoRegra(BaseModel):
    """Alerta ou erro diagnostico emitido pelos motores REG-* ou VSN-*."""

    codigo: str
    severidade: Severidade
    item: int | None = None
    campo: str | None = None
    mensagem: str
    fundamentacao: str | None = None


class TributosCalculadosItem(BaseModel):
    """Valores calculados para um objeto no Regime Geral."""

    baseCalculoOriginal: float
    baseCalculoIS: float
    valorIS: float
    baseCalculoIBSCBS: float
    reducaoAplicadaPct: float
    aliquotaEfetivaCBS: float
    valorCBS: float
    aliquotaEfetivaIBSUF: float
    valorIBSUF: float
    aliquotaEfetivaIBSMun: float
    valorIBSMun: float
    valorIBSTotal: float
    totalTributosItem: float
    cargaTributariaEfetivaPct: float
    beneficioAplicado: str | None = None


class RegimeGeralObjeto(BaseModel):
    """Objeto de retorno no contrato oficial da Calculadora RTC Regime Regular."""

    nObj: int
    descricao: str
    ncm: str | None = None
    nbs: str | None = None
    cst: str
    cClassTrib: str
    estadoItem: Literal["CALCULADO", "INCONSISTENCIA_ENTRADA", "ISENTO_ALIQUOTA_ZERO"]
    tribCalc: TributosCalculadosItem
    memoriaCalculo: list[MemoriaCalculoEntry]
    erros: list[DiagnosticoRegra] = Field(default_factory=list)


class TotaisRegimeGeral(BaseModel):
    """Totalizacao da operacao no Regime Geral."""

    baseCalculoTotal: float
    baseIBSCBSTotal: float
    valorIS: float
    valorCBS: float
    valorIBSUF: float
    valorIBSMun: float
    valorIBSTotal: float
    totalTributos: float
    cargaEfetivaPct: float


class RegimeGeralResponse(BaseModel):
    """Resposta completa do motor Regime Regular (LC 214/2025)."""

    id: str
    versao: str
    dhFatoGerador: str
    uf: str
    municipio: str
    objetos: list[RegimeGeralObjeto]
    total: TotaisRegimeGeral
    diagnosticos: list[DiagnosticoRegra]
    engineMode: EngineMode = "sandbox"


class SimplesNacionalItemResult(BaseModel):
    """Detalhamento por item no Simples Nacional."""

    nObj: int
    descricao: str
    anexoAplicado: AnexoSimples
    anexoOriginal: AnexoSimples
    baseCalculo: float
    aliquotaEfetivaDAS: float
    valorDASResidual: float
    valorCBS: float
    valorIBSUF: float
    valorIBSMun: float
    valorIS: float
    totalTributosItem: float
    creditoTransferivelIBSCBS: float
    memoriaCalculo: list[MemoriaCalculoEntry]


class TotaisSimplesNacional(BaseModel):
    """Totalizacao da operacao no Simples Nacional."""

    baseCalculoTotal: float
    valorDASResidual: float
    valorCBS: float
    valorIBSUF: float
    valorIBSMun: float
    valorIBSTotal: float
    valorIS: float
    totalTributos: float
    cargaEfetivaPct: float
    creditoTransferivelTotal: float


class SimplesNacionalResponse(BaseModel):
    """Resposta completa do motor Simples Nacional (LC 123/2006 & LC 214/2025)."""

    id: str
    anexoOriginal: AnexoSimples
    anexoAplicado: AnexoSimples
    faixaRbt12: int
    rbt12: float
    fatorR: float
    migradoPorFatorR: bool
    impedimentoSublimite: bool
    recolhePorFora: bool
    aliquotaNominalAnexo: float
    parcelaDeduzir: float
    aliquotaEfetivaDAS: float
    itens: list[SimplesNacionalItemResult]
    total: TotaisSimplesNacional
    diagnosticos: list[DiagnosticoRegra]
    engineMode: EngineMode = "sandbox"


class EconomiaComparativa(BaseModel):
    """Sumario de economia entre Regime Geral e Simples Nacional."""

    melhorRegime: Literal["REGIME_GERAL", "SIMPLES_NACIONAL", "EMPATE"]
    diferencaAbsoluta: float
    diferencaPercentual: float
    totalRegimeGeral: float
    totalSimplesNacional: float
    resumoExecutivo: str


class ComparativoTributoChartItem(BaseModel):
    """Ponto de dados pronto para graficos comparativos no frontend."""

    tributo: str
    regimeGeral: float
    simplesNacional: float


class ComparadorResponse(BaseModel):
    """Resposta unificada lado a lado Regime Geral vs Simples Nacional."""

    regimeGeral: RegimeGeralResponse
    simplesNacional: SimplesNacionalResponse
    economia: EconomiaComparativa
    composicaoPorTributo: list[ComparativoTributoChartItem]
    diagnosticosConsolidados: list[DiagnosticoRegra]
    versaoLegislacao: str = "LC 214/2025 & NT 2026.005"
    engineMode: EngineMode = "sandbox"


# ---------------------------------------------------------------------------
# Base Unificada (2026-2033)
# ---------------------------------------------------------------------------


class BaseUnificadaRequest(BaseModel):
    """Entrada para o calculador da Base de Calculo Unificada (2026-2033)."""

    anoFatoGerador: int = Field(default=2026, ge=2026, le=2033)
    tipoDocumento: Literal[55, 65] = Field(default=55)
    natureza: Literal["bem", "servico"] = Field(default="bem")
    vProd: float = Field(default=10000.0, ge=0.0)
    vFrete: float = Field(default=450.0, ge=0.0)
    vSeg: float = Field(default=120.0, ge=0.0)
    vOutro: float = Field(default=80.0, ge=0.0)
    vDesc: float = Field(default=250.0, ge=0.0)
    vIS: float = Field(default=500.0, ge=0.0)
    vPIS: float = Field(default=165.0, ge=0.0)
    vCOFINS: float = Field(default=760.0, ge=0.0)
    vICMS: float = Field(default=1800.0, ge=0.0)
    vFCP: float = Field(default=200.0, ge=0.0)


class AvisoVigencia(BaseModel):
    """Aviso de regra de vigencia/transicao (2026-2033)."""

    codigo: str
    severidade: Severidade
    mensagem: str
    baseLegal: str


class ComposicaoParcela(BaseModel):
    """Detalhamento de cada parcela na formacao das bases."""

    parcela: str
    valor: float
    efeitoBaseRG: Literal["soma", "deduz", "ignorado"]
    efeitoBaseIS: Literal["soma", "deduz", "ignorado"]
    efeitoBaseSN: Literal["soma", "deduz", "ignorado"]
    observacao: str


class BaseUnificadaResponse(BaseModel):
    """Resultado do calculo de Base Unificada com regras de vigencia 2026-2033."""

    anoFatoGerador: int
    tipoDocumento: Literal[55, 65]
    natureza: Literal["bem", "servico"]
    valorBrutoOperacao: float
    baseRG: float
    baseIS: float
    baseSN: float
    deducoesAplicadasRG: float
    tributosIgnoradosPorVigencia: float
    faseTransicao: str
    descricaoTransicao: str
    composicao: list[ComposicaoParcela]
    avisos: list[AvisoVigencia]
    engineMode: EngineMode = "sandbox"


# ---------------------------------------------------------------------------
# XML Studio
# ---------------------------------------------------------------------------


class XmlGenerateRequest(BaseModel):
    """Requisicao para gerar XML NT 2026.005."""

    tipo: Literal["nfe", "nfce", "nfse"] = Field(default="nfe")
    subtipo: Literal["grupo", "nota"] = Field(default="grupo")
    simulacao: ComparadorRequest | None = None
    presetId: str | None = Field(default="operacao_mista_rfb")


class XmlGenerateResponse(BaseModel):
    """Resposta da geracao de XML."""

    xml: str
    tipo: Literal["nfe", "nfce", "nfse"]
    subtipo: Literal["grupo", "nota"]
    valido: bool
    resumoTributos: dict[str, Any]
    engineMode: EngineMode = "sandbox"


class XmlValidateRequest(BaseModel):
    """Requisicao para validar XML conforme regras NT 2026.005."""

    xml: str
    tipo: Literal["nfe", "nfce", "nfse"] = Field(default="nfe")
    subtipo: Literal["grupo", "nota"] = Field(default="grupo")


class XmlValidationErrorItem(BaseModel):
    """Erro ou alerta com linha e coluna exatas no XML."""

    linha: int | None = None
    coluna: int | None = None
    codigo: str
    severidade: Severidade
    mensagem: str


class XmlValidateResponse(BaseModel):
    """Resultado da validacao XML NT 2026.005."""

    valido: bool
    tipo: Literal["nfe", "nfce", "nfse"]
    subtipo: Literal["grupo", "nota"]
    erros: list[XmlValidationErrorItem]
    resumoTags: dict[str, Any]
    engineMode: EngineMode = "sandbox"


# ---------------------------------------------------------------------------
# DANFSe & Presets & Health
# ---------------------------------------------------------------------------


class DanfseJsonRequest(BaseModel):
    """Alternativa JSON para envio de XML NFS-e ao gerador DANFSe."""

    xml: str
    stc: int = Field(default=0, ge=0, le=2)
    canhoto: bool = False


class PresetSummary(BaseModel):
    """Resumo de um preset brasileiro para selecao em 1 clique."""

    id: str
    titulo: str
    subtitulo: str
    categoria: str
    destaques: list[str]
    payload: ComparadorRequest


class ServiceHealthStatus(BaseModel):
    """Estado de conectividade de cada microservico RFB."""

    nome: str
    url: str
    disponivel: bool
    latenciaMs: float | None = None
    detalhe: str | None = None


class HealthResponse(BaseModel):
    """Resposta de status do BFF e do motor hibrido."""

    status: Literal["ok"]
    versao: str
    rfbModeConfig: Literal["auto", "live", "sandbox"]
    activeEngine: EngineMode
    engineBadge: str
    legislacao: str
    services: list[ServiceHealthStatus]
