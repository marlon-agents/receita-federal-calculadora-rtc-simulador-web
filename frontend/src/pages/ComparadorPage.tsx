import { useEffect, useState } from "react";
import {
  AlertCircle,
  AlertTriangle,
  ArrowRight,
  ChevronDown,
  ChevronUp,
  Code2,
  Info,
  Play,
  Plus,
  Sparkles,
  Trash2,
  TrendingDown,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../lib/api";
import { formatBRL, formatPct } from "../lib/format";
import type {
  AnexoSimples,
  ComparadorRequest,
  ComparadorResponse,
  ItemSimulacaoInput,
  PresetSummary,
} from "../types/rfb";

interface ComparadorPageProps {
  darkMode: boolean;
  onSendToXml: (sim: ComparadorRequest) => void;
}

const ANEXOS: AnexoSimples[] = ["I", "II", "III", "IV", "V"];
const UFS = ["SP", "RJ", "MG", "SC", "PR", "RS", "BA", "PE", "CE", "DF", "GO", "AM"];

export default function ComparadorPage({ darkMode, onSendToXml }: ComparadorPageProps) {
  const [presets, setPresets] = useState<PresetSummary[]>([]);
  const [activePresetId, setActivePresetId] = useState<string>("operacao_mista_rfb");
  const [form, setForm] = useState<ComparadorRequest | null>(null);
  const [result, setResult] = useState<ComparadorResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [expandedItems, setExpandedItems] = useState<Record<number, boolean>>({ 1: true });

  const runSimulation = async (payload: ComparadorRequest) => {
    setLoading(true);
    setError(null);
    try {
      const data = await api.simularComparador(payload);
      setResult(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao simular operacao");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    let mounted = true;
    const init = async () => {
      try {
        const list = await api.getPresets();
        if (!mounted) return;
        setPresets(list);
        const first = list.find((p) => p.id === "operacao_mista_rfb") ?? list[0];
        if (first) {
          setActivePresetId(first.id);
          const clone = structuredClone(first.payload);
          setForm(clone);
          await runSimulation(clone);
        }
      } catch (err) {
        if (mounted) {
          setError(err instanceof Error ? err.message : "Erro ao carregar presets");
        }
      }
    };
    void init();
    return () => {
      mounted = false;
    };
  }, []);

  const selectPreset = (preset: PresetSummary) => {
    setActivePresetId(preset.id);
    const clone = structuredClone(preset.payload);
    setForm(clone);
    setExpandedItems({ 1: true });
    void runSimulation(clone);
  };

  const updateItem = (idx: number, patch: Partial<ItemSimulacaoInput>) => {
    if (!form) return;
    const nextItens = form.itens.map((it, i) => (i === idx ? { ...it, ...patch } : it));
    setForm({ ...form, itens: nextItens });
  };

  const addItem = () => {
    if (!form) return;
    const nextNum = form.itens.reduce((acc, it) => Math.max(acc, it.numero), 0) + 1;
    const newItem: ItemSimulacaoInput = {
      numero: nextNum,
      descricao: `Novo item fiscal #${nextNum}`,
      ncm: "84713012",
      nbs: null,
      cst: "000",
      cClassTrib: "000001",
      baseCalculo: 2500,
      quantidade: 1,
      unidade: "UN",
      aliquotasNominais: { cbs: 8.8, ibsUf: 10.7, ibsMun: 7.0 },
      impostoSeletivo: {
        habilitado: false,
        cstIS: "000",
        cClassTribIS: "000001",
        aliquotaAdValorem: 0,
        aliquotaAdRem: 0,
      },
      anexoSimples: form.simplesConfig.anexo,
    };
    setForm({ ...form, itens: [...form.itens, newItem] });
  };

  const removeItem = (idx: number) => {
    if (!form || form.itens.length <= 1) return;
    const nextItens = form.itens
      .filter((_, i) => i !== idx)
      .map((it, newIdx) => ({ ...it, numero: newIdx + 1 }));
    setForm({ ...form, itens: nextItens });
  };

  const toggleExpand = (nObj: number) => {
    setExpandedItems((prev) => ({ ...prev, [nObj]: !prev[nObj] }));
  };

  const axisColor = darkMode ? "#94a3b8" : "#475569";
  const gridColor = darkMode ? "#1e293b" : "#e2e8f0";

  return (
    <div className="space-y-6">
      {/* 1-click Presets */}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-emerald-500" />
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">
              Cenários Brasileiros Pré-Configurados (1-Clique)
            </h2>
          </div>
          <span className="text-xs text-slate-500 dark:text-slate-400">
            Inclui exemplo oficial RFB (docs/exemplos.md)
          </span>
        </div>

        <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-5">
          {presets.map((preset) => {
            const active = activePresetId === preset.id;
            return (
              <button
                key={preset.id}
                type="button"
                onClick={() => selectPreset(preset)}
                className={`flex flex-col justify-between rounded-xl border p-3 text-left transition-all ${
                  active
                    ? "border-emerald-500 bg-emerald-50/70 ring-1 ring-emerald-500/40 dark:border-emerald-500/70 dark:bg-emerald-500/10"
                    : "border-slate-200 bg-slate-50/60 hover:border-slate-300 hover:bg-slate-100/70 dark:border-slate-800 dark:bg-slate-950/60 dark:hover:border-slate-700"
                }`}
              >
                <div>
                  <div className="text-[10px] font-semibold uppercase tracking-wider text-emerald-600 dark:text-emerald-400">
                    {preset.categoria}
                  </div>
                  <div className="mt-0.5 text-xs font-bold text-slate-900 dark:text-white">
                    {preset.titulo}
                  </div>
                </div>
                <div className="mt-2 flex flex-wrap gap-1">
                  {preset.destaques.slice(0, 2).map((tag) => (
                    <span
                      key={tag}
                      className="rounded-md bg-white/80 px-1.5 py-0.5 text-[10px] font-medium text-slate-600 ring-1 ring-slate-200 dark:bg-slate-900 dark:text-slate-300 dark:ring-slate-700"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
              </button>
            );
          })}
        </div>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Savings Banner & Side-by-side KPI Cards */}
      {result && (
        <section className="space-y-4">
          {/* Savings Banner */}
          <div
            className={`flex flex-col justify-between gap-4 rounded-2xl border p-5 sm:flex-row sm:items-center ${
              result.economia.melhorRegime === "REGIME_GERAL"
                ? "border-emerald-200 bg-gradient-to-r from-emerald-50 via-teal-50/60 to-white dark:border-emerald-500/30 dark:from-emerald-950/50 dark:via-slate-900 dark:to-slate-900"
                : "border-sky-200 bg-gradient-to-r from-sky-50 via-indigo-50/60 to-white dark:border-sky-500/30 dark:from-sky-950/50 dark:via-slate-900 dark:to-slate-900"
            }`}
          >
            <div className="flex items-start gap-3.5">
              <div
                className={`flex h-11 w-11 shrink-0 items-center justify-center rounded-xl ${
                  result.economia.melhorRegime === "REGIME_GERAL"
                    ? "bg-emerald-600 text-white"
                    : "bg-sky-600 text-white"
                }`}
              >
                <TrendingDown className="h-6 w-6" />
              </div>
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <span className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                    Regime Mais Econômico nesta Operação
                  </span>
                  <span className="rounded-full bg-slate-900 px-2.5 py-0.5 text-[11px] font-bold text-white dark:bg-white dark:text-slate-900">
                    {result.economia.melhorRegime === "REGIME_GERAL"
                      ? "REGIME GERAL (IBS/CBS)"
                      : result.economia.melhorRegime === "SIMPLES_NACIONAL"
                        ? `SIMPLES NACIONAL (ANEXO ${result.simplesNacional.anexoAplicado})`
                        : "EMPATE TÉCNICO"}
                  </span>
                </div>
                <p className="mt-1 text-sm text-slate-700 dark:text-slate-300">
                  {result.economia.resumoExecutivo}
                </p>
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-4 border-t border-slate-200 pt-3 dark:border-slate-800 sm:border-l sm:border-t-0 sm:pl-5 sm:pt-0">
              <div className="text-right">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500 dark:text-slate-400">
                  Economia Estimada
                </div>
                <div className="tabular-nums text-2xl font-bold text-emerald-600 dark:text-emerald-400">
                  {formatBRL(result.economia.diferencaAbsoluta)}
                </div>
                <div className="tabular-nums text-xs font-semibold text-slate-500 dark:text-slate-400">
                  -{formatPct(result.economia.diferencaPercentual)} sobre o regime mais oneroso
                </div>
              </div>
            </div>
          </div>

          {/* Side-by-Side Regime Geral vs Simples Nacional */}
          <div className="grid gap-4 lg:grid-cols-2">
            {/* Regime Geral Card */}
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <span className="inline-flex items-center rounded-md bg-emerald-100 px-2 py-0.5 text-[11px] font-bold text-emerald-800 dark:bg-emerald-500/20 dark:text-emerald-300">
                    REGIME GERAL · IVA DUAL
                  </span>
                  <h3 className="mt-1.5 text-base font-bold text-slate-900 dark:text-white">
                    Apuração IBS + CBS + Imposto Seletivo
                  </h3>
                </div>
                <div className="text-right">
                  <div className="text-[11px] text-slate-500 dark:text-slate-400">Carga Efetiva</div>
                  <div className="tabular-nums text-lg font-bold text-emerald-600 dark:text-emerald-400">
                    {formatPct(result.regimeGeral.total.cargaEfetivaPct)}
                  </div>
                </div>
              </div>

              <div className="mt-4 flex items-baseline justify-between border-y border-slate-100 py-3 dark:border-slate-800">
                <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  Total de Tributos (Base {formatBRL(result.regimeGeral.total.baseCalculoTotal)})
                </span>
                <span className="tabular-nums text-2xl font-bold text-slate-900 dark:text-white">
                  {formatBRL(result.regimeGeral.total.totalTributos)}
                </span>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl bg-slate-50 p-2.5 dark:bg-slate-950/70">
                  <div className="text-[11px] text-slate-500 dark:text-slate-400">CBS Federal</div>
                  <div className="tabular-nums mt-0.5 text-sm font-bold text-slate-900 dark:text-white">
                    {formatBRL(result.regimeGeral.total.valorCBS)}
                  </div>
                </div>
                <div className="rounded-xl bg-slate-50 p-2.5 dark:bg-slate-950/70">
                  <div className="text-[11px] text-slate-500 dark:text-slate-400">IBS UF</div>
                  <div className="tabular-nums mt-0.5 text-sm font-bold text-slate-900 dark:text-white">
                    {formatBRL(result.regimeGeral.total.valorIBSUF)}
                  </div>
                </div>
                <div className="rounded-xl bg-slate-50 p-2.5 dark:bg-slate-950/70">
                  <div className="text-[11px] text-slate-500 dark:text-slate-400">IBS Municipal</div>
                  <div className="tabular-nums mt-0.5 text-sm font-bold text-slate-900 dark:text-white">
                    {formatBRL(result.regimeGeral.total.valorIBSMun)}
                  </div>
                </div>
                <div className="rounded-xl bg-amber-50/70 p-2.5 dark:bg-amber-500/10">
                  <div className="text-[11px] text-amber-700 dark:text-amber-300">Imp. Seletivo</div>
                  <div className="tabular-nums mt-0.5 text-sm font-bold text-amber-800 dark:text-amber-200">
                    {formatBRL(result.regimeGeral.total.valorIS)}
                  </div>
                </div>
              </div>
            </div>

            {/* Simples Nacional Card */}
            <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-start justify-between gap-2">
                <div>
                  <div className="flex flex-wrap items-center gap-1.5">
                    <span className="inline-flex items-center rounded-md bg-sky-100 px-2 py-0.5 text-[11px] font-bold text-sky-800 dark:bg-sky-500/20 dark:text-sky-300">
                      SIMPLES NACIONAL · ANEXO {result.simplesNacional.anexoAplicado}
                    </span>
                    {result.simplesNacional.migradoPorFatorR && (
                      <span className="rounded-md bg-emerald-100 px-2 py-0.5 text-[10px] font-bold text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300">
                        Fator R: V → III
                      </span>
                    )}
                    {result.simplesNacional.recolhePorFora && (
                      <span className="rounded-md bg-violet-100 px-2 py-0.5 text-[10px] font-bold text-violet-700 dark:bg-violet-500/20 dark:text-violet-300">
                        IBS/CBS por Fora
                      </span>
                    )}
                  </div>
                  <h3 className="mt-1.5 text-base font-bold text-slate-900 dark:text-white">
                    Faixa {result.simplesNacional.faixaRbt12} · Alíquota Efetiva DAS{" "}
                    <span className="tabular-nums">{formatPct(result.simplesNacional.aliquotaEfetivaDAS)}</span>
                  </h3>
                </div>
                <div className="text-right">
                  <div className="text-[11px] text-slate-500 dark:text-slate-400">Carga Efetiva</div>
                  <div className="tabular-nums text-lg font-bold text-sky-600 dark:text-sky-400">
                    {formatPct(result.simplesNacional.total.cargaEfetivaPct)}
                  </div>
                </div>
              </div>

              <div className="mt-4 flex items-baseline justify-between border-y border-slate-100 py-3 dark:border-slate-800">
                <span className="text-xs font-medium text-slate-500 dark:text-slate-400">
                  Total Tributos (Crédito B2B: {formatBRL(result.simplesNacional.total.creditoTransferivelTotal)})
                </span>
                <span className="tabular-nums text-2xl font-bold text-slate-900 dark:text-white">
                  {formatBRL(result.simplesNacional.total.totalTributos)}
                </span>
              </div>

              <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
                <div className="rounded-xl bg-slate-50 p-2.5 dark:bg-slate-950/70">
                  <div className="text-[11px] text-slate-500 dark:text-slate-400">DAS Residual</div>
                  <div className="tabular-nums mt-0.5 text-sm font-bold text-slate-900 dark:text-white">
                    {formatBRL(result.simplesNacional.total.valorDASResidual)}
                  </div>
                </div>
                <div className="rounded-xl bg-slate-50 p-2.5 dark:bg-slate-950/70">
                  <div className="text-[11px] text-slate-500 dark:text-slate-400">CBS (DAS/Fora)</div>
                  <div className="tabular-nums mt-0.5 text-sm font-bold text-slate-900 dark:text-white">
                    {formatBRL(result.simplesNacional.total.valorCBS)}
                  </div>
                </div>
                <div className="rounded-xl bg-slate-50 p-2.5 dark:bg-slate-950/70">
                  <div className="text-[11px] text-slate-500 dark:text-slate-400">IBS Total</div>
                  <div className="tabular-nums mt-0.5 text-sm font-bold text-slate-900 dark:text-white">
                    {formatBRL(result.simplesNacional.total.valorIBSTotal)}
                  </div>
                </div>
                <div className="rounded-xl bg-amber-50/70 p-2.5 dark:bg-amber-500/10">
                  <div className="text-[11px] text-amber-700 dark:text-amber-300">Imp. Seletivo</div>
                  <div className="tabular-nums mt-0.5 text-sm font-bold text-amber-800 dark:text-amber-200">
                    {formatBRL(result.simplesNacional.total.valorIS)}
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>
      )}

      {/* Interactive Editor + Simples Parameters */}
      {form && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                Editor Interativo da Operação & Parâmetros do Simples Nacional
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Ajuste NCM/NBS, CST, cClassTrib, alíquotas, Imposto Seletivo e regras de Fator R / Sublimite
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <button
                type="button"
                onClick={() => onSendToXml(form)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
              >
                <Code2 className="h-3.5 w-3.5" />
                Enviar para Estúdio XML
                <ArrowRight className="h-3 w-3" />
              </button>
              <button
                type="button"
                onClick={() => void runSimulation(form)}
                disabled={loading}
                className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white shadow-sm transition hover:bg-emerald-700 disabled:opacity-60"
              >
                <Play className="h-3.5 w-3.5" />
                {loading ? "Calculando..." : "Recalcular Simulação"}
              </button>
            </div>
          </div>

          {/* Simples & Context Controls */}
          <div className="mb-5 grid gap-3 rounded-xl border border-slate-200 bg-slate-50/70 p-3.5 dark:border-slate-800 dark:bg-slate-950/60 sm:grid-cols-2 lg:grid-cols-6">
            <div>
              <label className="block text-[11px] font-semibold text-slate-600 dark:text-slate-400">UF Destino</label>
              <select
                value={form.uf}
                onChange={(e) => setForm({ ...form, uf: e.target.value })}
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium dark:border-slate-700 dark:bg-slate-900"
              >
                {UFS.map((u) => (
                  <option key={u} value={u}>
                    {u}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-600 dark:text-slate-400">
                Anexo Simples
              </label>
              <select
                value={form.simplesConfig.anexo}
                onChange={(e) =>
                  setForm({
                    ...form,
                    simplesConfig: { ...form.simplesConfig, anexo: e.target.value as AnexoSimples },
                  })
                }
                className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium dark:border-slate-700 dark:bg-slate-900"
              >
                {ANEXOS.map((ax) => (
                  <option key={ax} value={ax}>
                    Anexo {ax}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-600 dark:text-slate-400">
                RBT12 (R$)
              </label>
              <input
                type="number"
                step="50000"
                min={0}
                max={4800000}
                value={form.simplesConfig.rbt12}
                onChange={(e) =>
                  setForm({
                    ...form,
                    simplesConfig: { ...form.simplesConfig, rbt12: Number(e.target.value) || 0 },
                  })
                }
                className="tabular-nums mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-medium dark:border-slate-700 dark:bg-slate-900"
              />
            </div>

            <div>
              <label className="block text-[11px] font-semibold text-slate-600 dark:text-slate-400">
                Fator R ({(form.simplesConfig.fatorR * 100).toFixed(0)}%)
              </label>
              <input
                type="range"
                min={0}
                max={0.6}
                step={0.01}
                value={form.simplesConfig.fatorR}
                onChange={(e) =>
                  setForm({
                    ...form,
                    simplesConfig: { ...form.simplesConfig, fatorR: Number(e.target.value) },
                  })
                }
                className="mt-2.5 w-full accent-emerald-600"
              />
            </div>

            <div className="flex flex-col justify-center gap-1.5">
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={form.simplesConfig.aplicarFatorR}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      simplesConfig: { ...form.simplesConfig, aplicarFatorR: e.target.checked },
                    })
                  }
                  className="h-3.5 w-3.5 rounded accent-emerald-600"
                />
                Aplicar Fator R (≥28%)
              </label>
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={form.simplesConfig.impedimentoSublimite}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      simplesConfig: { ...form.simplesConfig, impedimentoSublimite: e.target.checked },
                    })
                  }
                  className="h-3.5 w-3.5 rounded accent-amber-600"
                />
                Sublimite R$ 3,6M
              </label>
            </div>

            <div className="flex flex-col justify-center gap-1.5">
              <label className="inline-flex cursor-pointer items-center gap-2 text-xs font-medium text-slate-700 dark:text-slate-300">
                <input
                  type="checkbox"
                  checked={form.simplesConfig.recolhePorFora}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      simplesConfig: { ...form.simplesConfig, recolhePorFora: e.target.checked },
                    })
                  }
                  className="h-3.5 w-3.5 rounded accent-violet-600"
                />
                IBS/CBS por Fora (Art. 41)
              </label>
              <button
                type="button"
                onClick={addItem}
                className="inline-flex items-center justify-center gap-1 rounded-lg border border-dashed border-emerald-400 px-2.5 py-1 text-xs font-semibold text-emerald-700 hover:bg-emerald-50 dark:border-emerald-600 dark:text-emerald-400 dark:hover:bg-emerald-500/10"
              >
                <Plus className="h-3.5 w-3.5" /> Adicionar Item
              </button>
            </div>
          </div>

          {/* Multi-item Editable Rows */}
          <div className="space-y-3">
            {form.itens.map((item, idx) => (
              <div
                key={`${item.numero}-${idx}`}
                className="rounded-xl border border-slate-200 bg-slate-50/40 p-3.5 dark:border-slate-800 dark:bg-slate-950/40"
              >
                <div className="grid gap-3 md:grid-cols-12">
                  <div className="md:col-span-3">
                    <label className="text-[10px] font-semibold uppercase text-slate-500">
                      Item #{item.numero} · Descrição
                    </label>
                    <input
                      type="text"
                      value={item.descricao}
                      onChange={(e) => updateItem(idx, { descricao: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                    />
                  </div>

                  <div className="md:col-span-2">
                    <label className="text-[10px] font-semibold uppercase text-slate-500">NCM / NBS</label>
                    <input
                      type="text"
                      value={item.ncm || item.nbs || ""}
                      onChange={(e) => {
                        const val = e.target.value.trim();
                        if (val.length === 9) {
                          updateItem(idx, { nbs: val, ncm: null });
                        } else {
                          updateItem(idx, { ncm: val || null, nbs: null });
                        }
                      }}
                      placeholder="10063021 ou 122011200"
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs dark:border-slate-700 dark:bg-slate-900"
                    />
                  </div>

                  <div className="md:col-span-1">
                    <label className="text-[10px] font-semibold uppercase text-slate-500">CST</label>
                    <input
                      type="text"
                      value={item.cst}
                      onChange={(e) => updateItem(idx, { cst: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 font-mono text-xs dark:border-slate-700 dark:bg-slate-900"
                    />
                  </div>

                  <div className="md:col-span-2">
                    <label className="text-[10px] font-semibold uppercase text-slate-500">cClassTrib</label>
                    <input
                      type="text"
                      value={item.cClassTrib}
                      onChange={(e) => updateItem(idx, { cClassTrib: e.target.value })}
                      className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 font-mono text-xs dark:border-slate-700 dark:bg-slate-900"
                    />
                  </div>

                  <div className="md:col-span-2">
                    <label className="text-[10px] font-semibold uppercase text-slate-500">Base (R$)</label>
                    <input
                      type="number"
                      step="100"
                      min={0}
                      value={item.baseCalculo}
                      onChange={(e) => updateItem(idx, { baseCalculo: Number(e.target.value) || 0 })}
                      className="tabular-nums mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold dark:border-slate-700 dark:bg-slate-900"
                    />
                  </div>

                  <div className="flex items-end justify-between gap-1 md:col-span-2">
                    <div className="flex-1">
                      <label className="text-[10px] font-semibold uppercase text-slate-500">Anexo SN</label>
                      <select
                        value={item.anexoSimples || form.simplesConfig.anexo}
                        onChange={(e) =>
                          updateItem(idx, { anexoSimples: e.target.value as AnexoSimples })
                        }
                        className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                      >
                        {ANEXOS.map((a) => (
                          <option key={a} value={a}>
                            Anexo {a}
                          </option>
                        ))}
                      </select>
                    </div>
                    <button
                      type="button"
                      onClick={() => removeItem(idx)}
                      disabled={form.itens.length <= 1}
                      className="rounded-lg p-2 text-slate-400 hover:bg-rose-50 hover:text-rose-600 disabled:opacity-30 dark:hover:bg-rose-500/10"
                      title="Remover item"
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>

                {/* Alíquotas + Imposto Seletivo */}
                <div className="mt-2.5 flex flex-wrap items-center gap-3 border-t border-slate-200/70 pt-2.5 text-xs dark:border-slate-800">
                  <div className="flex items-center gap-1.5">
                    <span className="text-[11px] text-slate-500">CBS %</span>
                    <input
                      type="number"
                      step="0.1"
                      value={item.aliquotasNominais.cbs}
                      onChange={(e) =>
                        updateItem(idx, {
                          aliquotasNominais: { ...item.aliquotasNominais, cbs: Number(e.target.value) || 0 },
                        })
                      }
                      className="tabular-nums w-16 rounded border border-slate-300 bg-white px-1.5 py-0.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                    />
                  </div>
                  <div className="flex items-center gap-1.5">
                    <span className="text-[11px] text-slate-500">IBS UF %</span>
                    <input
                      type="number"
                      step="0.1"
                      value={item.aliquotasNominais.ibsUf}
                      onChange={(e) =>
                        updateItem(idx, {
                          aliquotasNominais: { ...item.aliquotasNominais, ibsUf: Number(e.target.value) || 0 },
                        })
                      }
                      className="tabular-nums w-16 rounded border border-slate-300 bg-white px-1.5 py-0.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                    />
                  </div>
                  <div className="flex items-center gap-1.5">
                    <span className="text-[11px] text-slate-500">IBS Mun %</span>
                    <input
                      type="number"
                      step="0.1"
                      value={item.aliquotasNominais.ibsMun}
                      onChange={(e) =>
                        updateItem(idx, {
                          aliquotasNominais: { ...item.aliquotasNominais, ibsMun: Number(e.target.value) || 0 },
                        })
                      }
                      className="tabular-nums w-16 rounded border border-slate-300 bg-white px-1.5 py-0.5 text-xs dark:border-slate-700 dark:bg-slate-900"
                    />
                  </div>

                  <label className="ml-2 inline-flex cursor-pointer items-center gap-1.5 font-semibold text-amber-700 dark:text-amber-400">
                    <input
                      type="checkbox"
                      checked={item.impostoSeletivo.habilitado}
                      onChange={(e) =>
                        updateItem(idx, {
                          impostoSeletivo: { ...item.impostoSeletivo, habilitado: e.target.checked },
                        })
                      }
                      className="h-3.5 w-3.5 rounded accent-amber-500"
                    />
                    Imposto Seletivo (IS)
                  </label>

                  {item.impostoSeletivo.habilitado && (
                    <>
                      <div className="flex items-center gap-1">
                        <span className="text-[11px] text-amber-600 dark:text-amber-400">Ad Valorem %</span>
                        <input
                          type="number"
                          step="0.5"
                          value={item.impostoSeletivo.aliquotaAdValorem}
                          onChange={(e) =>
                            updateItem(idx, {
                              impostoSeletivo: {
                                ...item.impostoSeletivo,
                                aliquotaAdValorem: Number(e.target.value) || 0,
                              },
                            })
                          }
                          className="tabular-nums w-16 rounded border border-amber-300 bg-white px-1.5 py-0.5 text-xs dark:border-amber-700 dark:bg-slate-900"
                        />
                      </div>
                      <div className="flex items-center gap-1">
                        <span className="text-[11px] text-amber-600 dark:text-amber-400">Ad Rem R$</span>
                        <input
                          type="number"
                          step="0.05"
                          value={item.impostoSeletivo.aliquotaAdRem}
                          onChange={(e) =>
                            updateItem(idx, {
                              impostoSeletivo: {
                                ...item.impostoSeletivo,
                                aliquotaAdRem: Number(e.target.value) || 0,
                              },
                            })
                          }
                          className="tabular-nums w-16 rounded border border-amber-300 bg-white px-1.5 py-0.5 text-xs dark:border-amber-700 dark:bg-slate-900"
                        />
                      </div>
                      <div className="flex items-center gap-1">
                        <span className="text-[11px] text-amber-600 dark:text-amber-400">Qtd</span>
                        <input
                          type="number"
                          min={1}
                          value={item.quantidade}
                          onChange={(e) => updateItem(idx, { quantidade: Math.max(1, Number(e.target.value) || 1) })}
                          className="tabular-nums w-16 rounded border border-amber-300 bg-white px-1.5 py-0.5 text-xs dark:border-amber-700 dark:bg-slate-900"
                        />
                      </div>
                    </>
                  )}
                </div>
              </div>
            ))}
          </div>
        </section>
      )}

      {/* Chart + Diagnostics Inspector */}
      {result && (
        <section className="grid gap-6 lg:grid-cols-12">
          {/* Recharts BarChart */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-7">
            <h3 className="text-sm font-bold text-slate-900 dark:text-white">
              Decomposição por Tributo · Regime Geral vs Simples Nacional
            </h3>
            <p className="mb-4 text-xs text-slate-500 dark:text-slate-400">
              Valores em R$ comparando CBS, IBS UF, IBS Municipal, Imposto Seletivo e DAS Residual
            </p>
            <div className="h-72 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={result.composicaoPorTributo} margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
                  <XAxis dataKey="tributo" tick={{ fill: axisColor, fontSize: 11 }} />
                  <YAxis
                    tick={{ fill: axisColor, fontSize: 11 }}
                    tickFormatter={(v: number) => `R$ ${v}`}
                  />
                  <Tooltip
                    formatter={(val: number) => formatBRL(val)}
                    contentStyle={{
                      backgroundColor: darkMode ? "#0f172a" : "#ffffff",
                      borderColor: darkMode ? "#334155" : "#e2e8f0",
                      borderRadius: "12px",
                      fontSize: "12px",
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                  <Bar dataKey="regimeGeral" name="Regime Geral" fill="#10b981" radius={[6, 6, 0, 0]} />
                  <Bar dataKey="simplesNacional" name="Simples Nacional" fill="#0ea5e9" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* REG-* / VSN-* Diagnostics Inspector */}
          <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-5">
            <div className="mb-3 flex items-center justify-between">
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Inspetor de Regras (REG-* & VSN-*)
              </h3>
              <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-mono text-xs font-semibold text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                {result.diagnosticosConsolidados.length} ocorrência(s)
              </span>
            </div>

            {result.diagnosticosConsolidados.length === 0 ? (
              <div className="rounded-xl border border-emerald-200 bg-emerald-50/60 p-4 text-xs text-emerald-800 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300">
                Nenhuma inconsistência ou alerta de validação encontrado nesta operação.
              </div>
            ) : (
              <div className="max-h-72 space-y-2.5 overflow-y-auto pr-1">
                {result.diagnosticosConsolidados.map((diag, i) => {
                  const style =
                    diag.severidade === "erro"
                      ? "border-rose-200 bg-rose-50/70 text-rose-900 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-200"
                      : diag.severidade === "alerta"
                        ? "border-amber-200 bg-amber-50/70 text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200"
                        : "border-sky-200 bg-sky-50/70 text-sky-900 dark:border-sky-500/30 dark:bg-sky-500/10 dark:text-sky-200";
                  const Icon =
                    diag.severidade === "erro"
                      ? AlertCircle
                      : diag.severidade === "alerta"
                        ? AlertTriangle
                        : Info;
                  return (
                    <div key={`${diag.codigo}-${i}`} className={`rounded-xl border p-3 text-xs ${style}`}>
                      <div className="flex items-center justify-between gap-2">
                        <div className="flex items-center gap-1.5 font-bold">
                          <Icon className="h-3.5 w-3.5 shrink-0" />
                          <span className="font-mono">{diag.codigo}</span>
                          {diag.item ? <span className="opacity-75">· Item #{diag.item}</span> : null}
                        </div>
                        <span className="uppercase opacity-75">{diag.severidade}</span>
                      </div>
                      <p className="mt-1 leading-relaxed">{diag.mensagem}</p>
                      {diag.fundamentacao && (
                        <div className="mt-1 font-mono text-[10px] opacity-75">{diag.fundamentacao}</div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </section>
      )}

      {/* Expandable Memória de Cálculo per item */}
      {result && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                Memória de Cálculo Auditável por Item (LC 214/2025)
              </h3>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Clique em cada item para expandir fórmulas, reduções, incidência de IS na base e artigos legais
              </p>
            </div>
          </div>

          <div className="space-y-2.5">
            {result.regimeGeral.objetos.map((obj) => {
              const isOpen = !!expandedItems[obj.nObj];
              const statusBadge =
                obj.estadoItem === "INCONSISTENCIA_ENTRADA"
                  ? "bg-rose-100 text-rose-700 dark:bg-rose-500/20 dark:text-rose-300"
                  : obj.estadoItem === "ISENTO_ALIQUOTA_ZERO"
                    ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300"
                    : "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300";

              return (
                <div
                  key={obj.nObj}
                  className="overflow-hidden rounded-xl border border-slate-200 dark:border-slate-800"
                >
                  <button
                    type="button"
                    onClick={() => toggleExpand(obj.nObj)}
                    className="flex w-full flex-wrap items-center justify-between gap-3 bg-slate-50/80 px-4 py-3 text-left transition hover:bg-slate-100/80 dark:bg-slate-950/60 dark:hover:bg-slate-800/60"
                  >
                    <div className="flex flex-wrap items-center gap-2.5">
                      <span className="flex h-6 w-6 items-center justify-center rounded-md bg-slate-900 font-mono text-xs font-bold text-white dark:bg-slate-700">
                        {obj.nObj}
                      </span>
                      <span className="text-sm font-semibold text-slate-900 dark:text-white">
                        {obj.descricao}
                      </span>
                      <span className="font-mono text-xs text-slate-500">
                        {obj.ncm ? `NCM ${obj.ncm}` : `NBS ${obj.nbs}`} · CST {obj.cst} · {obj.cClassTrib}
                      </span>
                      <span className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${statusBadge}`}>
                        {obj.estadoItem}
                      </span>
                    </div>

                    <div className="flex items-center gap-3">
                      <div className="text-right">
                        <div className="tabular-nums text-sm font-bold text-slate-900 dark:text-white">
                          {formatBRL(obj.tribCalc.totalTributosItem)}
                        </div>
                        <div className="tabular-nums text-[11px] text-slate-500">
                          Base IBS/CBS: {formatBRL(obj.tribCalc.baseCalculoIBSCBS)}
                        </div>
                      </div>
                      {isOpen ? <ChevronUp className="h-4 w-4 text-slate-400" /> : <ChevronDown className="h-4 w-4 text-slate-400" />}
                    </div>
                  </button>

                  {isOpen && (
                    <div className="overflow-x-auto bg-white p-4 dark:bg-slate-900">
                      <table className="w-full min-w-[680px] text-left text-xs">
                        <thead>
                          <tr className="border-b border-slate-200 text-[11px] uppercase text-slate-500 dark:border-slate-800">
                            <th className="pb-2 font-semibold">Tributo</th>
                            <th className="pb-2 font-semibold">Fórmula Aplicada</th>
                            <th className="pb-2 text-right font-semibold">Alíq. Nom.</th>
                            <th className="pb-2 text-right font-semibold">Redução</th>
                            <th className="pb-2 text-right font-semibold">Alíq. Efet.</th>
                            <th className="pb-2 text-right font-semibold">Valor</th>
                            <th className="pb-2 pl-4 font-semibold">Fundamentação</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                          {obj.memoriaCalculo.map((m, idx) => (
                            <tr key={`${m.tributo}-${idx}`}>
                              <td className="py-2 font-semibold text-slate-900 dark:text-slate-100">{m.tributo}</td>
                              <td className="py-2 font-mono text-[11px] text-slate-600 dark:text-slate-300">
                                {m.formula}
                              </td>
                              <td className="tabular-nums py-2 text-right">{formatPct(m.aliquotaNominal)}</td>
                              <td className="tabular-nums py-2 text-right text-emerald-600 dark:text-emerald-400">
                                {m.reducaoAliquotaPct > 0 ? `-${formatPct(m.reducaoAliquotaPct)}` : "—"}
                              </td>
                              <td className="tabular-nums py-2 text-right font-semibold">
                                {formatPct(m.aliquotaEfetiva)}
                              </td>
                              <td className="tabular-nums py-2 text-right font-bold text-slate-900 dark:text-white">
                                {formatBRL(m.valor)}
                              </td>
                              <td className="py-2 pl-4 text-[11px] text-slate-500 dark:text-slate-400">
                                {m.fundamentacaoLegal}
                              </td>
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </section>
      )}
    </div>
  );
}
