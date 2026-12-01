import { useEffect, useState } from "react";
import { Check, Copy, Database, Search } from "lucide-react";
import { api } from "../lib/api";
import type { DadosAbertosResponse, DadosAbertosResumo } from "../types/rfb";

const COLUMN_LABELS: Record<string, string> = {
  codigo: "Código",
  descricao: "Descrição",
  cst: "CST",
  cstSugerido: "CST",
  cClassTrib: "cClassTrib",
  reducaoPct: "Redução %",
  incideIS: "Incide IS",
  categoria: "Categoria",
  baseLegal: "Base Legal",
  anexoSimples: "Anexo SN",
  regime: "Regime",
  uf: "UF",
  municipio: "Município",
  ibge: "IBGE",
  cbsRef: "CBS Ref %",
  ibsUfRef: "IBS UF %",
  ibsMunRef: "IBS Mun %",
  totalIvaDual: "IVA Dual %",
  cbs2026Teste: "CBS 2026",
  ibs2026Teste: "IBS 2026",
  cnae: "CNAE",
  atividade: "Atividade Econômica",
  anexo: "Anexo",
  sujeitoFatorR: "Fator R",
  faixaInicialPct: "Alíq. Min %",
  faixaMaximaPct: "Alíq. Máx %",
  observacao: "Observação",
  norma: "Norma",
  artigo: "Artigo / Dispositivo",
  tema: "Tema",
  resumo: "Resumo Normativo",
  motor: "Motor",
  severidade: "Severidade",
};

export default function DadosAbertosPage() {
  const [resumo, setResumo] = useState<DadosAbertosResumo | null>(null);
  const [activeCat, setActiveCat] = useState<string>("ncm");
  const [query, setQuery] = useState<string>("");
  const [data, setData] = useState<DadosAbertosResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [copiedKey, setCopiedKey] = useState<string | null>(null);

  useEffect(() => {
    void api.getDadosAbertosResumo().then(setResumo).catch(() => {});
  }, []);

  useEffect(() => {
    const timer = setTimeout(async () => {
      setLoading(true);
      try {
        const res = await api.getDadosAbertosCategoria(activeCat, query);
        setData(res);
      } finally {
        setLoading(false);
      }
    }, 150);
    return () => clearTimeout(timer);
  }, [activeCat, query]);

  const copyCode = async (val: string) => {
    try {
      await navigator.clipboard.writeText(val);
      setCopiedKey(val);
      setTimeout(() => setCopiedKey(null), 1500);
    } catch {
      // ignore clipboard restrictions
    }
  };

  const columns = data?.itens?.[0] ? Object.keys(data.itens[0]) : [];

  const renderCell = (col: string, val: unknown) => {
    if (typeof val === "boolean") {
      return val ? (
        <span className="rounded-md bg-amber-100 px-2 py-0.5 text-[10px] font-bold text-amber-800 dark:bg-amber-500/20 dark:text-amber-300">
          SIM
        </span>
      ) : (
        <span className="text-slate-400">Não</span>
      );
    }
    if (col === "reducaoPct" && typeof val === "number") {
      return val > 0 ? (
        <span className="tabular-nums rounded-md bg-emerald-100 px-2 py-0.5 font-mono text-[11px] font-bold text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300">
          -{val}%
        </span>
      ) : (
        <span className="tabular-nums text-slate-400">0%</span>
      );
    }
    if (col === "severidade" && typeof val === "string") {
      const cls =
        val === "erro"
          ? "bg-rose-100 text-rose-700 dark:bg-rose-500/20 dark:text-rose-300"
          : val === "alerta"
            ? "bg-amber-100 text-amber-700 dark:bg-amber-500/20 dark:text-amber-300"
            : "bg-sky-100 text-sky-700 dark:bg-sky-500/20 dark:text-sky-300";
      return <span className={`rounded-md px-2 py-0.5 text-[10px] font-bold uppercase ${cls}`}>{val}</span>;
    }
    if (col === "codigo" || col === "cClassTrib" || col === "cst" || col === "cnae" || col === "ibge") {
      const strVal = String(val ?? "");
      return (
        <button
          type="button"
          onClick={() => void copyCode(strVal)}
          className="group inline-flex items-center gap-1 rounded bg-slate-100 px-1.5 py-0.5 font-mono text-xs font-semibold text-slate-800 hover:bg-emerald-100 hover:text-emerald-800 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-emerald-500/20 dark:hover:text-emerald-300"
          title="Copiar código"
        >
          <span>{strVal}</span>
          {copiedKey === strVal ? (
            <Check className="h-3 w-3 text-emerald-500" />
          ) : (
            <Copy className="h-3 w-3 opacity-0 transition group-hover:opacity-100" />
          )}
        </button>
      );
    }
    if (typeof val === "number") {
      return <span className="tabular-nums font-mono font-semibold">{val.toFixed(2)}</span>;
    }
    return <span>{String(val ?? "—")}</span>;
  };

  return (
    <div className="space-y-5">
      {/* Category Tabs */}
      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <Database className="h-4 w-4 text-emerald-500" />
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">
              Catálogo Oficial de Dados Abertos ({resumo?.legislacao ?? "LC 214/2025 & NT 2026.005"})
            </h2>
          </div>

          <div className="relative w-full sm:w-80">
            <Search className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-slate-400" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Buscar por código, descrição, UF, artigo..."
              className="w-full rounded-xl border border-slate-300 bg-slate-50 py-2 pl-9 pr-3 text-xs text-slate-900 focus:border-emerald-500 focus:bg-white focus:outline-none dark:border-slate-700 dark:bg-slate-950 dark:text-white"
            />
          </div>
        </div>

        <div className="mt-4 flex flex-wrap gap-2">
          {(resumo?.categorias ?? []).map((cat) => {
            const active = activeCat === cat.id;
            return (
              <button
                key={cat.id}
                type="button"
                onClick={() => setActiveCat(cat.id)}
                className={`inline-flex items-center gap-2 rounded-xl border px-3 py-2 text-xs font-semibold transition-all ${
                  active
                    ? "border-emerald-500 bg-emerald-600 text-white shadow-sm"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-950 dark:text-slate-300 dark:hover:bg-slate-800"
                }`}
              >
                <span>{cat.titulo}</span>
                <span
                  className={`rounded-full px-1.5 py-0.5 font-mono text-[10px] ${
                    active ? "bg-emerald-700 text-emerald-100" : "bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-400"
                  }`}
                >
                  {cat.total}
                </span>
              </button>
            );
          })}
        </div>
      </section>

      {/* Searchable Table */}
      <section className="rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex items-center justify-between border-b border-slate-200 px-5 py-3 dark:border-slate-800">
          <div className="text-xs font-semibold text-slate-600 dark:text-slate-300">
            {loading ? "Consultando catálogo..." : `${data?.total ?? 0} registro(s) encontrado(s)`}
          </div>
          <span className="text-[11px] text-slate-400">Clique em qualquer código para copiar</span>
        </div>

        <div className="overflow-x-auto">
          {data && data.itens.length > 0 ? (
            <table className="w-full min-w-[780px] text-left text-xs">
              <thead>
                <tr className="border-b border-slate-200 bg-slate-50/70 text-[11px] uppercase text-slate-500 dark:border-slate-800 dark:bg-slate-950/60">
                  {columns.map((col) => (
                    <th key={col} className="px-4 py-3 font-semibold">
                      {COLUMN_LABELS[col] ?? col}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/80">
                {data.itens.map((row, idx) => (
                  <tr key={idx} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/40">
                    {columns.map((col) => (
                      <td key={col} className="px-4 py-3 align-top text-slate-700 dark:text-slate-300">
                        {renderCell(col, row[col])}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="p-10 text-center text-sm text-slate-500 dark:text-slate-400">
              {loading ? "Carregando tabela..." : `Nenhum registro encontrado para "${query}".`}
            </div>
          )}
        </div>
      </section>
    </div>
  );
}
