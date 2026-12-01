import type {
  BaseUnificadaRequest,
  BaseUnificadaResponse,
  ComparadorRequest,
  ComparadorResponse,
  DadosAbertosResponse,
  DadosAbertosResumo,
  HealthResponse,
  PresetSummary,
  XmlGenerateResponse,
  XmlValidateResponse,
} from "../types/rfb";

async function handleJson<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Erro HTTP ${res.status}`;
    try {
      const errBody = await res.json();
      if (errBody?.detail) {
        detail = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // ignore non-json error body
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export const api = {
  async getHealth(force = false): Promise<HealthResponse> {
    const res = await fetch(`/api/health${force ? "?force=true" : ""}`);
    return handleJson<HealthResponse>(res);
  },

  async getPresets(): Promise<PresetSummary[]> {
    const res = await fetch("/api/presets");
    return handleJson<PresetSummary[]>(res);
  },

  async simularComparador(payload: ComparadorRequest): Promise<ComparadorResponse> {
    const res = await fetch("/api/comparador/simular", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    return handleJson<ComparadorResponse>(res);
  },

  async calcularBaseUnificada(payload: BaseUnificadaRequest): Promise<BaseUnificadaResponse> {
    const res = await fetch("/api/base-unificada/calcular", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    return handleJson<BaseUnificadaResponse>(res);
  },

  async getDadosAbertosResumo(): Promise<DadosAbertosResumo> {
    const res = await fetch("/api/dados-abertos/resumo");
    return handleJson<DadosAbertosResumo>(res);
  },

  async getDadosAbertosCategoria(categoria: string, query = ""): Promise<DadosAbertosResponse> {
    const params = query.trim() ? `?q=${encodeURIComponent(query.trim())}` : "";
    const res = await fetch(`/api/dados-abertos/${encodeURIComponent(categoria)}${params}`);
    return handleJson<DadosAbertosResponse>(res);
  },

  async generateXml(params: {
    tipo: "nfe" | "nfce" | "nfse";
    subtipo: "grupo" | "nota";
    simulacao?: ComparadorRequest | null;
    presetId?: string;
  }): Promise<XmlGenerateResponse> {
    const res = await fetch("/api/xml-studio/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(params),
    });
    return handleJson<XmlGenerateResponse>(res);
  },

  async validateXml(params: {
    xml: string;
    tipo: "nfe" | "nfce" | "nfse";
    subtipo: "grupo" | "nota";
  }): Promise<XmlValidateResponse> {
    const res = await fetch("/api/xml-studio/validate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(params),
    });
    return handleJson<XmlValidateResponse>(res);
  },

  async getSampleNfseXml(): Promise<{ filename: string; xml: string }> {
    const res = await fetch("/api/danfse/sample");
    return handleJson<{ filename: string; xml: string }>(res);
  },

  async generateDanfsePdf(params: {
    xml: string;
    stc: 0 | 1 | 2;
    canhoto: boolean;
  }): Promise<{ blob: Blob; engineMode: string; filename: string }> {
    const res = await fetch(
      `/api/danfse/pdf?stc=${params.stc}&canhoto=${params.canhoto ? "true" : "false"}`,
      {
        method: "POST",
        headers: { "Content-Type": "application/xml" },
        body: params.xml,
      },
    );
    if (!res.ok) {
      let detail = `Falha ao gerar PDF (HTTP ${res.status})`;
      try {
        const data = await res.json();
        if (data?.detail) detail = String(data.detail);
      } catch {
        // ignore
      }
      throw new Error(detail);
    }
    const blob = await res.blob();
    const engineMode = res.headers.get("X-RFB-Engine-Mode") || "sandbox";
    const filename = `danfse-stc${params.stc}${params.canhoto ? "-canhoto" : ""}.pdf`;
    return { blob, engineMode, filename };
  },
};
