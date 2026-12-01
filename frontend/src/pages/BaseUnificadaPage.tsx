import { useEffect, useState } from "react";
import { AlertCircle, AlertTriangle, Calendar, Info, Layers, RotateCcw } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../lib/api";
import { formatBRL } from "../lib/format";
import type { BaseUnificadaRequest, BaseUnificadaResponse } from "../types/rfb";

interface BaseUnificadaPageProps {
  darkMode: boolean;
}

const ANOS = [2026, 2027, 2028, 2029, 2030, 2031, 2032, 2033];

const INITIAL_REQUEST: BaseUnificadaRequest = {
  anoFatoGerador: 2026,
  tipoDocumento: 55,
  natureza: "bem",
  vProd: 10000,
  vFrete: 450,
  vSeg: 120,
  vOutro: 80,
  vDesc: 250,
  vIS: 500,
  vPIS: 165,
  vCOFINS: 760,
  vICMS: 1800,
  vFCP: 200,
};

const QUICK_SCENARIOS: Array<{ label: string; data: Partial<BaseUnificadaRequest> }> = [
  {
    label: "Indústria c/ IS (2026)",
    data: INITIAL_REQUEST,
  },
  {
    label: "Extinção PIS/COFINS (2027)",
    data: { ...INITIAL_REQUEST, anoFatoGerador: 2027 },
  },
  {
    label: "Transição ICMS -20% (2030)",
    data: { ...INITIAL_REQUEST, anoFatoGerador: 2030, vICMS: 1440, vFCP: 160 },
  },
  {
    label: "Plena Vigência IVA (2033)",
    data: { ...INITIAL_REQUEST, anoFatoGerador: 2033 },
  },
];

const FIELD_CONFIG: Array<{
  key: keyof Pick<
    BaseUnificadaRequest,
    "vProd" | "vFrete" | "vSeg" | "vOutro" | "vDesc" | "vIS" | "vPIS" | "vCOFINS" | "vICMS" | "vFCP"
  >;
  label: string;
  tag: string;
  group: "operacao" | "tributos";
}> = [
  { key: "vProd", label: "Produtos / Serviços", tag: "vProd", group: "operacao" },
  { key: "vFrete", label: "Frete Cobrado", tag: "vFrete", group: "operacao" },
  { key: "vSeg", label: "Seguro", tag: "vSeg", group: "operacao" },
  { key: "vOutro", label: "Outras Despesas", tag: "vOutro", group: "operacao" },
  { key: "vDesc", label: "Desconto Incondicional", tag: "vDesc", group: "operacao" },
  { key: "vIS", label: "Imposto Seletivo", tag: "vIS", group: "tributos" },
  { key: "vPIS", label: "PIS (por dentro)", tag: "vPIS", group: "tributos" },
  { key: "vCOFINS", label: "COFINS (por dentro)", tag: "vCOFINS", group: "tributos" },
  { key: "vICMS", label: "ICMS (por dentro)", tag: "vICMS", group: "tributos" },
  { key: "vFCP", label: "FCP (Adicional ICMS)", tag: "vFCP", group: "tributos" },
];

export default function BaseUnificadaPage({ darkMode }: BaseUnificadaPageProps) {
  const [form, setForm] = useState<BaseUnificadaRequest>(INITIAL_REQUEST);
  const [result, setResult] = useState<BaseUnificadaResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const timer = setTimeout(async () => {
      try {
        setError(null);
        const data = await api.calcularBaseUnificada(form);
        setResult(data);
      } catch (err) {
        setError(err instanceof Error ? err.message : "Erro ao calcular base unificada");
      }
    }, 120);
    return () => clearTimeout(timer);
  }, [form]);

  const chartData = result
    ? [
        { nome: "Valor Bruto", valor: result.valorBrutoOperacao, cor: "#64748b" },
        { nome: "Base RG (IBS/CBS)", valor: result.baseRG, cor: "#10b981" },
        { nome: "Base IS", valor: result.baseIS, cor: "#f59e0b" },
        { nome: "Base Simples (SN)", valor: result.baseSN, cor: "#0ea5e9" },
      ]
    : [];

  const axisColor = darkMode ? "#94a3b8" : "#475569";
  const gridColor = darkMode ? "#1e293b" : "#e2e8f0";

  const efeitoBadge = (efeito: "soma" | "deduz" | "ignorado") => {
    if (efeito === "soma") {
      return "bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300";
    }
    if (efeito === "deduz") {
      return "bg-sky-100 text-sky-700 dark:bg-sky-500/20 dark:text-sky-300";
    }
    return "bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-400";
  };

  return (
    <div className="space-y-6">
      {/* Year & Transition Selector */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Calendar className="h-4 w-4 text-emerald-500" />
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">
              Cronograma de Vigência e Transição Tributária (2026–2033)
            </h2>
          </div>
          <div className="flex flex-wrap gap-1.5">
            {QUICK_SCENARIOS.map((sc) => (
              <button
                key={sc.label}
                type="button"
                onClick={() => setForm((prev) => ({ ...prev, ...sc.data }))}
                className="rounded-lg border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-300 dark:hover:bg-slate-700"
              >
                {sc.label}
              </button>
            ))}
            <button
              type="button"
              onClick={() => setForm(INITIAL_REQUEST)}
              className="inline-flex items-center gap-1 rounded-lg border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-600 hover:bg-slate-100 dark:border-slate-700 dark:text-slate-300 dark:hover:bg-slate-800"
            >
              <RotateCcw className="h-3 w-3" /> Resetar
            </button>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-4 gap-2 sm:grid-cols-8">
          {ANOS.map((ano) => {
            const active = form.anoFatoGerador === ano;
            const subtitle =
              ano === 2026
                ? "Teste"
                : ano <= 2028
                  ? "Sem PIS/COF"
                  : ano <= 2032
                    ? `ICMS -${(ano - 2028) * 10}%`
                    : "Pleno IVA";
            return (
              <button
                key={ano}
                type="button"
                onClick={() => setForm({ ...form, anoFatoGerador: ano })}
                className={`rounded-xl border px-2 py-2.5 text-center transition-all ${
                  active
                    ? "border-emerald-500 bg-emerald-600 text-white shadow-sm"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:border-slate-300 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300"
                }`}
              >
                <div className="tabular-nums text-sm font-bold">{ano}</div>
                <div className={`text-[10px] ${active ? "text-emerald-100" : "text-slate-400"}`}>
                  {subtitle}
                </div>
              </button>
            );
          })}
        </div>

        <div className="mt-4 grid gap-4 border-t border-slate-100 pt-4 dark:border-slate-800 sm:grid-cols-2 lg:grid-cols-4">
          <div>
            <label className="block text-[11px] font-semibold uppercase text-slate-500">
              Tipo de Documento
            </label>
            <div className="mt-1.5 grid grid-cols-2 gap-2">
              {([55, 65] as const).map((doc) => (
                <button
                  key={doc}
                  type="button"
                  onClick={() => setForm({ ...form, tipoDocumento: doc })}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-semibold ${
                    form.tipoDocumento === doc
                      ? "border-emerald-500 bg-emerald-50 text-emerald-800 dark:bg-emerald-500/15 dark:text-emerald-300"
                      : "border-slate-200 text-slate-600 dark:border-slate-700 dark:text-slate-400"
                  }`}
                >
                  {doc === 55 ? "55 · NF-e" : "65 · NFC-e"}
                </button>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-[11px] font-semibold uppercase text-slate-500">
              Natureza da Operação
            </label>
            <div className="mt-1.5 grid grid-cols-2 gap-2">
              {(["bem", "servico"] as const).map((nat) => (
                <button
                  key={nat}
                  type="button"
                  onClick={() => setForm({ ...form, natureza: nat })}
                  className={`rounded-lg border px-3 py-1.5 text-xs font-semibold capitalize ${
                    form.natureza === nat
                      ? "border-emerald-500 bg-emerald-50 text-emerald-800 dark:bg-emerald-500/15 dark:text-emerald-300"
                      : "border-slate-200 text-slate-600 dark:border-slate-700 dark:text-slate-400"
                  }`}
                >
                  {nat === "bem" ? "Bem / Mercadoria" : "Serviço"}
                </button>
              ))}
            </div>
          </div>

          {result && (
            <div className="rounded-xl bg-slate-50 px-3.5 py-2.5 dark:bg-slate-950/70 sm:col-span-2">
              <div className="text-[11px] font-bold uppercase tracking-wide text-emerald-600 dark:text-emerald-400">
                {result.faseTransicao}
              </div>
              <p className="mt-0.5 text-xs leading-relaxed text-slate-600 dark:text-slate-300">
                {result.descricaoTransicao}
              </p>
            </div>
          )}
        </div>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          <AlertCircle className="h-4 w-4" />
          <span>{error}</span>
        </div>
      )}

      {/* Result Cards: baseRG / baseIS / baseSN */}
      {result && (
        <section className="grid gap-4 md:grid-cols-3">
          <div className="rounded-2xl border border-emerald-200 bg-white p-5 shadow-sm dark:border-emerald-500/30 dark:bg-slate-900">
            <div className="flex items-center justify-between">
              <span className="rounded-md bg-emerald-100 px-2 py-0.5 font-mono text-[11px] font-bold text-emerald-800 dark:bg-emerald-500/20 dark:text-emerald-300">
                baseRG · IBS / CBS
              </span>
              <Layers className="h-4 w-4 text-emerald-500" />
            </div>
            <div className="tabular-nums mt-3 text-3xl font-bold text-slate-900 dark:text-white">
              {formatBRL(result.baseRG)}
            </div>
            <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">
              Bruto ({formatBRL(result.valorBrutoOperacao)}) − Deduções ({formatBRL(result.deducoesAplicadasRG)}) + IS (
              {formatBRL(form.vIS)})
            </p>
          </div>

          <div className="rounded-2xl border border-amber-200 bg-white p-5 shadow-sm dark:border-amber-500/30 dark:bg-slate-900">
            <div className="flex items-center justify-between">
              <span className="rounded-md bg-amber-100 px-2 py-0.5 font-mono text-[11px] font-bold text-amber-800 dark:bg-amber-500/20 dark:text-amber-300">
                baseIS · Imposto Seletivo
              </span>
              <Layers className="h-4 w-4 text-amber-500" />
            </div>
            <div className="tabular-nums mt-3 text-3xl font-bold text-slate-900 dark:text-white">
              {formatBRL(result.baseIS)}
            </div>
            <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">
              Não inclui o próprio vIS; exclui tributos legados vigentes no ano {result.anoFatoGerador}
            </p>
          </div>

          <div className="rounded-2xl border border-sky-200 bg-white p-5 shadow-sm dark:border-sky-500/30 dark:bg-slate-900">
            <div className="flex items-center justify-between">
              <span className="rounded-md bg-sky-100 px-2 py-0.5 font-mono text-[11px] font-bold text-sky-800 dark:bg-sky-500/20 dark:text-sky-300">
                baseSN · Simples Nacional
              </span>
              <Layers className="h-4 w-4 text-sky-500" />
            </div>
            <div className="tabular-nums mt-3 text-3xl font-bold text-slate-900 dark:text-white">
              {formatBRL(result.baseSN)}
            </div>
            <p className="mt-1.5 text-xs text-slate-500 dark:text-slate-400">
              Receita Bruta da operação (LC 123/2006) · Ignorados por vigência:{" "}
              <span className="tabular-nums font-semibold">{formatBRL(result.tributosIgnoradosPorVigencia)}</span>
            </p>
          </div>
        </section>
      )}

      {/* Inputs + Chart + Warnings */}
      <section className="grid gap-6 lg:grid-cols-12">
        {/* Component Inputs */}
        <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-5">
          <h3 className="text-sm font-bold text-slate-900 dark:text-white">
            Parcelas Componentes da Nota (R$)
          </h3>
          <p className="mb-4 text-xs text-slate-500 dark:text-slate-400">
            Recálculo automático em tempo real conforme regras do Art. 12 da LC 214/2025
          </p>

          <div className="grid grid-cols-2 gap-3">
            {FIELD_CONFIG.map((f) => (
              <div key={f.key}>
                <label className="flex items-center justify-between text-[11px] font-semibold text-slate-600 dark:text-slate-300">
                  <span>{f.label}</span>
                  <span className="font-mono text-[10px] text-slate-400">{f.tag}</span>
                </label>
                <input
                  type="number"
                  min={0}
                  step="50"
                  value={form[f.key]}
                  onChange={(e) => setForm({ ...form, [f.key]: Math.max(0, Number(e.target.value) || 0) })}
                  className="tabular-nums mt-1 w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs font-semibold text-slate-900 focus:border-emerald-500 focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-white"
                />
              </div>
            ))}
          </div>
        </div>

        {/* Chart & Avisos */}
        <div className="space-y-6 lg:col-span-7">
          {result && (
            <>
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
                <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                  Comparativo Visual das Bases Calculadas ({result.anoFatoGerador})
                </h3>
                <div className="mt-3 h-56 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={chartData} margin={{ top: 8, right: 16, left: 4, bottom: 4 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke={gridColor} />
                      <XAxis dataKey="nome" tick={{ fill: axisColor, fontSize: 11 }} />
                      <YAxis tick={{ fill: axisColor, fontSize: 11 }} tickFormatter={(v: number) => `R$ ${v}`} />
                      <Tooltip
                        formatter={(v: number) => formatBRL(v)}
                        contentStyle={{
                          backgroundColor: darkMode ? "#0f172a" : "#ffffff",
                          borderColor: darkMode ? "#334155" : "#e2e8f0",
                          borderRadius: "12px",
                          fontSize: "12px",
                        }}
                      />
                      <Bar dataKey="valor" name="Valor da Base" radius={[8, 8, 0, 0]}>
                        {chartData.map((entry) => (
                          <Cell key={entry.nome} fill={entry.cor} />
                        ))}
                      </Bar>
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              {/* Avisos de Vigência */}
              <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
                <div className="mb-3 flex items-center justify-between">
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                    Avisos de Vigência & Regras de Transição
                  </h3>
                  <span className="rounded-full bg-slate-100 px-2 py-0.5 font-mono text-xs text-slate-600 dark:bg-slate-800 dark:text-slate-300">
                    {result.avisos.length} aviso(s)
                  </span>
                </div>
                {result.avisos.length === 0 ? (
                  <p className="text-xs text-slate-500">Nenhum alerta para os valores informados em {result.anoFatoGerador}.</p>
                ) : (
                  <div className="space-y-2">
                    {result.avisos.map((av, idx) => {
                      const isAlert = av.severidade === "alerta";
                      return (
                        <div
                          key={`${av.codigo}-${idx}`}
                          className={`rounded-xl border p-3 text-xs ${
                            isAlert
                              ? "border-amber-200 bg-amber-50/70 text-amber-900 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-200"
                              : "border-sky-200 bg-sky-50/70 text-sky-900 dark:border-sky-500/30 dark:bg-sky-500/10 dark:text-sky-200"
                          }`}
                        >
                          <div className="flex items-center justify-between font-bold">
                            <span className="flex items-center gap-1.5 font-mono">
                              {isAlert ? <AlertTriangle className="h-3.5 w-3.5" /> : <Info className="h-3.5 w-3.5" />}
                              {av.codigo}
                            </span>
                            <span className="font-mono text-[10px] opacity-75">{av.baseLegal}</span>
                          </div>
                          <p className="mt-1">{av.mensagem}</p>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </section>

      {/* Matrix table of parcels */}
      {result && (
        <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
          <h3 className="mb-3 text-sm font-bold text-slate-900 dark:text-white">
            Matriz de Composição das Bases ({result.anoFatoGerador})
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-[11px] uppercase text-slate-500 dark:border-slate-800">
                  <th className="pb-2">Parcela</th>
                  <th className="pb-2 text-right">Valor</th>
                  <th className="pb-2 text-center">Base RG</th>
                  <th className="pb-2 text-center">Base IS</th>
                  <th className="pb-2 text-center">Base SN</th>
                  <th className="pb-2 pl-4">Regra Legal</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                {result.composicao.map((row) => (
                  <tr key={row.parcela}>
                    <td className="py-2 font-semibold text-slate-800 dark:text-slate-200">{row.parcela}</td>
                    <td className="tabular-nums py-2 text-right font-mono">{formatBRL(row.valor)}</td>
                    <td className="py-2 text-center">
                      <span className={`rounded-md px-2 py-0.5 font-mono text-[10px] font-bold uppercase ${efeitoBadge(row.efeitoBaseRG)}`}>
                        {row.efeitoBaseRG}
                      </span>
                    </td>
                    <td className="py-2 text-center">
                      <span className={`rounded-md px-2 py-0.5 font-mono text-[10px] font-bold uppercase ${efeitoBadge(row.efeitoBaseIS)}`}>
                        {row.efeitoBaseIS}
                      </span>
                    </td>
                    <td className="py-2 text-center">
                      <span className={`rounded-md px-2 py-0.5 font-mono text-[10px] font-bold uppercase ${efeitoBadge(row.efeitoBaseSN)}`}>
                        {row.efeitoBaseSN}
                      </span>
                    </td>
                    <td className="py-2 pl-4 text-slate-500 dark:text-slate-400">{row.observacao}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </div>
  );
}
