import { useEffect, useMemo, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  Bug,
  Check,
  CheckCircle2,
  Code2,
  Copy,
  Download,
  RefreshCw,
  ShieldCheck,
  Wand2,
} from "lucide-react";
import { api } from "../lib/api";
import { downloadTextFile, formatBRL } from "../lib/format";
import type { ComparadorRequest, PresetSummary, XmlValidateResponse } from "../types/rfb";

interface XmlStudioPageProps {
  initialSimulation: ComparadorRequest | null;
}

export default function XmlStudioPage({ initialSimulation }: XmlStudioPageProps) {
  const [tipo, setTipo] = useState<"nfe" | "nfce" | "nfse">("nfe");
  const [subtipo, setSubtipo] = useState<"grupo" | "nota">("nota");
  const [presets, setPresets] = useState<PresetSummary[]>([]);
  const [selectedPreset, setSelectedPreset] = useState<string>("bebidas_imposto_seletivo");
  const [xml, setXml] = useState<string>("");
  const [validation, setValidation] = useState<XmlValidateResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [validating, setValidating] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runValidate = async (
    xmlContent: string,
    targetTipo = tipo,
    targetSubtipo = subtipo,
  ) => {
    setValidating(true);
    setError(null);
    try {
      const res = await api.validateXml({
        xml: xmlContent,
        tipo: targetTipo,
        subtipo: targetSubtipo,
      });
      setValidation(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Falha na validacao XML");
    } finally {
      setValidating(false);
    }
  };

  const runGenerate = async (
    opts?: {
      nextTipo?: "nfe" | "nfce" | "nfse";
      nextSubtipo?: "grupo" | "nota";
      useSim?: ComparadorRequest | null;
      presetId?: string;
    },
  ) => {
    const t = opts?.nextTipo ?? tipo;
    const s = opts?.nextSubtipo ?? subtipo;
    const sim = opts?.useSim !== undefined ? opts.useSim : initialSimulation;
    const pid = opts?.presetId ?? selectedPreset;

    setLoading(true);
    setError(null);
    try {
      const res = await api.generateXml({
        tipo: t,
        subtipo: s,
        simulacao: sim ?? undefined,
        presetId: sim ? undefined : pid,
      });
      setXml(res.xml);
      await runValidate(res.xml, t, s);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao gerar XML");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void api.getPresets().then(setPresets).catch(() => {});
    void runGenerate({ useSim: initialSimulation });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [initialSimulation]);

  const handleTipoChange = (next: "nfe" | "nfce" | "nfse") => {
    setTipo(next);
    void runGenerate({ nextTipo: next, nextSubtipo: subtipo });
  };

  const handleSubtipoChange = (next: "grupo" | "nota") => {
    setSubtipo(next);
    void runGenerate({ nextTipo: tipo, nextSubtipo: next });
  };

  const injectSampleError = () => {
    const broken = `<?xml version="1.0" encoding="UTF-8"?>
<IBSCBS>
  <CST>99</CST>
  <cClassTrib>123</cClassTrib>
  <gIBSCBS>
    <vBC>1500.00</vBC>
    <gIBSUF>
      <pIBSUF>10.70</pIBSUF>
      <vIBSUF>99.99</vIBSUF>
    </gIBSUF>
    <gIBSMun>
      <pIBSMun>7.00</pIBSMun>
      <vIBSMun>105.00</vIBSMun>
    </gIBSMun>
  </gIBSCBS>
</IBSCBS>`;
    setSubtipo("grupo");
    setXml(broken);
    void runValidate(broken, tipo, "grupo");
  };

  const copyXml = async () => {
    try {
      await navigator.clipboard.writeText(xml);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // ignore
    }
  };

  const lineCount = useMemo(() => Math.max(1, xml.split("\n").length), [xml]);

  return (
    <div className="space-y-5">
      {/* Toolbar */}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div className="flex flex-wrap items-center gap-3">
            <div>
              <div className="text-[10px] font-semibold uppercase text-slate-500">Documento</div>
              <div className="mt-1 inline-flex rounded-xl border border-slate-200 bg-slate-50 p-0.5 dark:border-slate-700 dark:bg-slate-950">
                {(["nfe", "nfce", "nfse"] as const).map((t) => (
                  <button
                    key={t}
                    type="button"
                    onClick={() => handleTipoChange(t)}
                    className={`rounded-lg px-3 py-1 text-xs font-bold uppercase transition ${
                      tipo === t
                        ? "bg-emerald-600 text-white shadow-sm"
                        : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
                    }`}
                  >
                    {t === "nfe" ? "NF-e" : t === "nfce" ? "NFC-e" : "NFS-e"}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <div className="text-[10px] font-semibold uppercase text-slate-500">Escopo XML</div>
              <div className="mt-1 inline-flex rounded-xl border border-slate-200 bg-slate-50 p-0.5 dark:border-slate-700 dark:bg-slate-950">
                {(["grupo", "nota"] as const).map((s) => (
                  <button
                    key={s}
                    type="button"
                    onClick={() => handleSubtipoChange(s)}
                    className={`rounded-lg px-3 py-1 text-xs font-bold transition ${
                      subtipo === s
                        ? "bg-emerald-600 text-white shadow-sm"
                        : "text-slate-600 hover:text-slate-900 dark:text-slate-400 dark:hover:text-white"
                    }`}
                  >
                    {s === "grupo" ? "Grupo <IBSCBS>/<IS>" : "Nota Completa"}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <div className="text-[10px] font-semibold uppercase text-slate-500">Origem dos Dados</div>
              <select
                value={selectedPreset}
                onChange={(e) => {
                  const val = e.target.value;
                  setSelectedPreset(val);
                  void runGenerate({ useSim: null, presetId: val });
                }}
                className="mt-1 rounded-xl border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold dark:border-slate-700 dark:bg-slate-950"
              >
                {presets.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.titulo}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void runGenerate({ useSim: null, presetId: selectedPreset })}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-3.5 py-2 text-xs font-bold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-60"
            >
              <Wand2 className="h-3.5 w-3.5" />
              {loading ? "Gerando..." : "Gerar XML"}
            </button>

            <button
              type="button"
              onClick={() => void runValidate(xml)}
              disabled={validating}
              className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/40 bg-emerald-50 px-3.5 py-2 text-xs font-bold text-emerald-700 hover:bg-emerald-100 dark:bg-emerald-500/10 dark:text-emerald-300 dark:hover:bg-emerald-500/20"
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              {validating ? "Validando..." : "Validar XML"}
            </button>

            <button
              type="button"
              onClick={injectSampleError}
              className="inline-flex items-center gap-1.5 rounded-xl border border-amber-300 bg-amber-50 px-3 py-2 text-xs font-semibold text-amber-800 hover:bg-amber-100 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-300"
              title="Injeta XML com erros semânticos para testar o validador"
            >
              <Bug className="h-3.5 w-3.5" />
              Testar Erros
            </button>

            <button
              type="button"
              onClick={() => void copyXml()}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
            >
              {copied ? <Check className="h-3.5 w-3.5 text-emerald-500" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? "Copiado" : "Copiar"}
            </button>

            <button
              type="button"
              onClick={() => downloadTextFile(xml, `rfb-rtc-${tipo}-${subtipo}.xml`)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
            >
              <Download className="h-3.5 w-3.5" />
              Baixar .xml
            </button>
          </div>
        </div>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          <AlertCircle className="h-4 w-4" />
          <span>{error}</span>
        </div>
      )}

      {/* Split Editor + Live Validation Panel */}
      <section className="grid gap-6 lg:grid-cols-12">
        {/* XML Editor with Line Numbers */}
        <div className="flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-7">
          <div className="flex items-center justify-between border-b border-slate-200 px-4 py-2.5 dark:border-slate-800">
            <div className="flex items-center gap-2 text-xs font-bold text-slate-800 dark:text-slate-200">
              <Code2 className="h-4 w-4 text-emerald-500" />
              <span>Editor XML NT 2026.005</span>
            </div>
            <span className="font-mono text-[11px] text-slate-400">
              {lineCount} linha(s) · UTF-8
            </span>
          </div>

          <div className="flex h-[520px] overflow-auto bg-slate-950 font-mono text-xs text-slate-100">
            <div
              aria-hidden="true"
              className="select-none border-r border-slate-800 bg-slate-900/80 px-3 py-3 text-right leading-5 text-slate-500"
            >
              {Array.from({ length: lineCount }, (_, idx) => (
                <div key={idx}>{idx + 1}</div>
              ))}
            </div>
            <textarea
              value={xml}
              onChange={(e) => setXml(e.target.value)}
              spellCheck={false}
              className="min-h-full w-full flex-1 resize-none bg-transparent p-3 leading-5 text-emerald-200 focus:outline-none"
              placeholder="Cole ou gere aqui seu XML contendo os grupos <IBSCBS> e <IS>..."
            />
          </div>
        </div>

        {/* Live Validation Panel */}
        <div className="space-y-4 lg:col-span-5">
          {/* Status Card */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Resultado da Validação (lxml + NT 2026.005)
              </h3>
              <button
                type="button"
                onClick={() => void runValidate(xml)}
                className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 dark:hover:bg-slate-800"
                title="Revalidar agora"
              >
                <RefreshCw className={`h-4 w-4 ${validating ? "animate-spin" : ""}`} />
              </button>
            </div>

            {validation && (
              <div className="mt-3">
                <div
                  className={`flex items-center gap-2.5 rounded-xl border p-3.5 ${
                    validation.valido
                      ? "border-emerald-200 bg-emerald-50 text-emerald-800 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300"
                      : "border-rose-200 bg-rose-50 text-rose-800 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300"
                  }`}
                >
                  {validation.valido ? (
                    <CheckCircle2 className="h-5 w-5 shrink-0" />
                  ) : (
                    <AlertCircle className="h-5 w-5 shrink-0" />
                  )}
                  <div>
                    <div className="text-sm font-bold">
                      {validation.valido ? "XML Válido conforme NT 2026.005" : "XML com Inconsistências"}
                    </div>
                    <div className="text-xs opacity-80">
                      Raiz: <span className="font-mono">&lt;{validation.resumoTags.raiz ?? "—"}&gt;</span> ·{" "}
                      {validation.erros.length} diagnóstico(s)
                    </div>
                  </div>
                </div>

                {/* Extracted Tax Tags Summary */}
                <div className="mt-4 grid grid-cols-2 gap-2.5">
                  <div className="rounded-xl bg-slate-50 p-2.5 dark:bg-slate-950/70">
                    <div className="text-[10px] font-semibold uppercase text-slate-500">Grupos &lt;IBSCBS&gt;</div>
                    <div className="tabular-nums mt-0.5 text-sm font-bold text-slate-900 dark:text-white">
                      {validation.resumoTags.gruposIBSCBS} (IS: {validation.resumoTags.gruposIS})
                    </div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-2.5 dark:bg-slate-950/70">
                    <div className="text-[10px] font-semibold uppercase text-slate-500">CSTs Detectados</div>
                    <div className="mt-0.5 font-mono text-sm font-bold text-slate-900 dark:text-white">
                      {validation.resumoTags.cstsEncontrados.length > 0
                        ? validation.resumoTags.cstsEncontrados.join(", ")
                        : "—"}
                    </div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-2.5 dark:bg-slate-950/70">
                    <div className="text-[10px] font-semibold uppercase text-slate-500">Total CBS</div>
                    <div className="tabular-nums mt-0.5 text-sm font-bold text-emerald-600 dark:text-emerald-400">
                      {formatBRL(validation.resumoTags.totalCBS)}
                    </div>
                  </div>
                  <div className="rounded-xl bg-slate-50 p-2.5 dark:bg-slate-950/70">
                    <div className="text-[10px] font-semibold uppercase text-slate-500">Total IBS (UF + Mun)</div>
                    <div className="tabular-nums mt-0.5 text-sm font-bold text-sky-600 dark:text-sky-400">
                      {formatBRL(validation.resumoTags.totalIBSUF + validation.resumoTags.totalIBSMun)}
                    </div>
                  </div>
                </div>
              </div>
            )}
          </div>

          {/* Line/Col Errors List */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <h4 className="mb-3 text-xs font-bold uppercase tracking-wider text-slate-500">
              Diagnósticos por Linha & Coluna
            </h4>
            {!validation || validation.erros.length === 0 ? (
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Nenhum erro de sintaxe, schema ou divergência aritmética detectada.
              </p>
            ) : (
              <div className="max-h-72 space-y-2 overflow-y-auto pr-1">
                {validation.erros.map((err, idx) => {
                  const isErr = err.severidade === "erro";
                  return (
                    <div
                      key={`${err.codigo}-${idx}`}
                      className={`rounded-xl border p-3 text-xs ${
                        isErr
                          ? "border-rose-200 bg-rose-50/70 text-rose-900 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-200"
                          : "border-amber-200 bg-amber-50/70 text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200"
                      }`}
                    >
                      <div className="flex items-center justify-between gap-2 font-mono font-bold">
                        <span className="flex items-center gap-1.5">
                          {isErr ? <AlertCircle className="h-3.5 w-3.5" /> : <AlertTriangle className="h-3.5 w-3.5" />}
                          {err.codigo}
                        </span>
                        <span className="rounded bg-black/10 px-1.5 py-0.5 text-[10px] dark:bg-white/10">
                          Ln {err.linha ?? "-"} : Col {err.coluna ?? "-"}
                        </span>
                      </div>
                      <p className="mt-1">{err.mensagem}</p>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
