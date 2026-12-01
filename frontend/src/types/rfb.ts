export type EngineMode = "live" | "sandbox";
export type AnexoSimples = "I" | "II" | "III" | "IV" | "V";
export type Severidade = "erro" | "alerta" | "info";
export type WorkspaceTab =
  | "comparador"
  | "base-unificada"
  | "dados-abertos"
  | "xml-studio"
  | "danfse-studio";

export interface ImpostoSeletivoInput {
  habilitado: boolean;
  cstIS: string;
  cClassTribIS: string;
  aliquotaAdValorem: number;
  aliquotaAdRem: number;
  baseCalculoIS?: number | null;
}

export interface AliquotasNominaisInput {
  cbs: number;
  ibsUf: number;
  ibsMun: number;
}

export interface ItemSimulacaoInput {
  numero: number;
  descricao: string;
  ncm?: string | null;
  nbs?: string | null;
  cst: string;
  cClassTrib: string;
  baseCalculo: number;
  quantidade: number;
  unidade: string;
  aliquotasNominais: AliquotasNominaisInput;
  impostoSeletivo: ImpostoSeletivoInput;
  anexoSimples?: AnexoSimples | null;
}

export interface SimplesConfigInput {
  anexo: AnexoSimples;
  rbt12: number;
  fatorR: number;
  aplicarFatorR: boolean;
  impedimentoSublimite: boolean;
  recolhePorFora: boolean;
  crt: number;
  opSimpNac: number;
}

export interface ComparadorRequest {
  id: string;
  versao: string;
  dhFatoGerador: string;
  anoVigencia: number;
  uf: string;
  municipio: string;
  municipioNome: string;
  tpDoc: number;
  tpRegimeIBSCBS: number;
  tpEnteGov: number;
  simplesConfig: SimplesConfigInput;
  itens: ItemSimulacaoInput[];
}

export interface MemoriaCalculoEntry {
  tributo: string;
  formula: string;
  baseCalculo: number;
  aliquotaNominal: number;
  reducaoAliquotaPct: number;
  aliquotaEfetiva: number;
  valor: number;
  fundamentacaoLegal: string;
}

export interface DiagnosticoRegra {
  codigo: string;
  severidade: Severidade;
  item?: number | null;
  campo?: string | null;
  mensagem: string;
  fundamentacao?: string | null;
}

export interface TributosCalculadosItem {
  baseCalculoOriginal: number;
  baseCalculoIS: number;
  valorIS: number;
  baseCalculoIBSCBS: number;
  reducaoAplicadaPct: number;
  aliquotaEfetivaCBS: number;
  valorCBS: number;
  aliquotaEfetivaIBSUF: number;
  valorIBSUF: number;
  aliquotaEfetivaIBSMun: number;
  valorIBSMun: number;
  valorIBSTotal: number;
  totalTributosItem: number;
  cargaTributariaEfetivaPct: number;
  beneficioAplicado?: string | null;
}

export interface RegimeGeralObjeto {
  nObj: number;
  descricao: string;
  ncm?: string | null;
  nbs?: string | null;
  cst: string;
  cClassTrib: string;
  estadoItem: "CALCULADO" | "INCONSISTENCIA_ENTRADA" | "ISENTO_ALIQUOTA_ZERO";
  tribCalc: TributosCalculadosItem;
  memoriaCalculo: MemoriaCalculoEntry[];
  erros: DiagnosticoRegra[];
}

export interface TotaisRegimeGeral {
  baseCalculoTotal: number;
  baseIBSCBSTotal: number;
  valorIS: number;
  valorCBS: number;
  valorIBSUF: number;
  valorIBSMun: number;
  valorIBSTotal: number;
  totalTributos: number;
  cargaEfetivaPct: number;
}

export interface RegimeGeralResponse {
  id: string;
  versao: string;
  dhFatoGerador: string;
  uf: string;
  municipio: string;
  objetos: RegimeGeralObjeto[];
  total: TotaisRegimeGeral;
  diagnosticos: DiagnosticoRegra[];
  engineMode: EngineMode;
}

export interface SimplesNacionalItemResult {
  nObj: number;
  descricao: string;
  anexoAplicado: AnexoSimples;
  anexoOriginal: AnexoSimples;
  baseCalculo: number;
  aliquotaEfetivaDAS: number;
  valorDASResidual: number;
  valorCBS: number;
  valorIBSUF: number;
  valorIBSMun: number;
  valorIS: number;
  totalTributosItem: number;
  creditoTransferivelIBSCBS: number;
  memoriaCalculo: MemoriaCalculoEntry[];
}

export interface TotaisSimplesNacional {
  baseCalculoTotal: number;
  valorDASResidual: number;
  valorCBS: number;
  valorIBSUF: number;
  valorIBSMun: number;
  valorIBSTotal: number;
  valorIS: number;
  totalTributos: number;
  cargaEfetivaPct: number;
  creditoTransferivelTotal: number;
}

export interface SimplesNacionalResponse {
  id: string;
  anexoOriginal: AnexoSimples;
  anexoAplicado: AnexoSimples;
  faixaRbt12: number;
  rbt12: number;
  fatorR: number;
  migradoPorFatorR: boolean;
  impedimentoSublimite: boolean;
  recolhePorFora: boolean;
  aliquotaNominalAnexo: number;
  parcelaDeduzir: number;
  aliquotaEfetivaDAS: number;
  itens: SimplesNacionalItemResult[];
  total: TotaisSimplesNacional;
  diagnosticos: DiagnosticoRegra[];
  engineMode: EngineMode;
}

export interface EconomiaComparativa {
  melhorRegime: "REGIME_GERAL" | "SIMPLES_NACIONAL" | "EMPATE";
  diferencaAbsoluta: number;
  diferencaPercentual: number;
  totalRegimeGeral: number;
  totalSimplesNacional: number;
  resumoExecutivo: string;
}

export interface ComparativoTributoChartItem {
  tributo: string;
  regimeGeral: number;
  simplesNacional: number;
}

export interface ComparadorResponse {
  regimeGeral: RegimeGeralResponse;
  simplesNacional: SimplesNacionalResponse;
  economia: EconomiaComparativa;
  composicaoPorTributo: ComparativoTributoChartItem[];
  diagnosticosConsolidados: DiagnosticoRegra[];
  versaoLegislacao: string;
  engineMode: EngineMode;
}

export interface PresetSummary {
  id: string;
  titulo: string;
  subtitulo: string;
  categoria: string;
  destaques: string[];
  payload: ComparadorRequest;
}

export interface BaseUnificadaRequest {
  anoFatoGerador: number;
  tipoDocumento: 55 | 65;
  natureza: "bem" | "servico";
  vProd: number;
  vFrete: number;
  vSeg: number;
  vOutro: number;
  vDesc: number;
  vIS: number;
  vPIS: number;
  vCOFINS: number;
  vICMS: number;
  vFCP: number;
}

export interface AvisoVigencia {
  codigo: string;
  severidade: Severidade;
  mensagem: string;
  baseLegal: string;
}

export interface ComposicaoParcela {
  parcela: string;
  valor: number;
  efeitoBaseRG: "soma" | "deduz" | "ignorado";
  efeitoBaseIS: "soma" | "deduz" | "ignorado";
  efeitoBaseSN: "soma" | "deduz" | "ignorado";
  observacao: string;
}

export interface BaseUnificadaResponse {
  anoFatoGerador: number;
  tipoDocumento: 55 | 65;
  natureza: "bem" | "servico";
  valorBrutoOperacao: number;
  baseRG: number;
  baseIS: number;
  baseSN: number;
  deducoesAplicadasRG: number;
  tributosIgnoradosPorVigencia: number;
  faseTransicao: string;
  descricaoTransicao: string;
  composicao: ComposicaoParcela[];
  avisos: AvisoVigencia[];
  engineMode: EngineMode;
}

export interface DadosAbertosResumo {
  legislacao: string;
  categorias: Array<{
    id: string;
    titulo: string;
    total: number;
  }>;
}

export interface DadosAbertosResponse {
  categoria: string;
  query: string;
  total: number;
  itens: Array<Record<string, unknown>>;
  engineMode: EngineMode;
}

export interface XmlGenerateResponse {
  xml: string;
  tipo: "nfe" | "nfce" | "nfse";
  subtipo: "grupo" | "nota";
  valido: boolean;
  resumoTributos: Record<string, number>;
  engineMode: EngineMode;
}

export interface XmlValidationErrorItem {
  linha?: number | null;
  coluna?: number | null;
  codigo: string;
  severidade: Severidade;
  mensagem: string;
}

export interface XmlValidateResponse {
  valido: boolean;
  tipo: "nfe" | "nfce" | "nfse";
  subtipo: "grupo" | "nota";
  erros: XmlValidationErrorItem[];
  resumoTags: {
    raiz: string | null;
    gruposIBSCBS: number;
    gruposIS: number;
    totalCBS: number;
    totalIBSUF: number;
    totalIBSMun: number;
    totalIS: number;
    cstsEncontrados: string[];
  };
  engineMode: EngineMode;
}

export interface ServiceHealthStatus {
  nome: string;
  url: string;
  disponivel: boolean;
  latenciaMs?: number | null;
  detalhe?: string | null;
}

export interface HealthResponse {
  status: "ok";
  versao: string;
  rfbModeConfig: "auto" | "live" | "sandbox";
  activeEngine: EngineMode;
  engineBadge: string;
  legislacao: string;
  services: ServiceHealthStatus[];
}
