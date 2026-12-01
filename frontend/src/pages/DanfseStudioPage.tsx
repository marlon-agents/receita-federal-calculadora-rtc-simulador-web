import { useEffect, useRef, useState } from "react";
import {
  AlertCircle,
  Download,
  FileCode2,
  FileText,
  Printer,
  RefreshCw,
  Upload,
} from "lucide-react";
import { api } from "../lib/api";

const STC_OPTIONS: Array<{ value: 0 | 1 | 2; label: string; desc: string }> = [
  { value: 0, label: "stc=0 · Normal", desc: "Emissão regular sem marca d'água" },
  { value: 1, label: "stc=1 · Cancelada", desc: "Marca d'água vermelha CANCELADA" },
  { value: 2, label: "stc=2 · Substituída", desc: "Marca d'água âmbar SUBSTITUÍDA" },
];

export default function DanfseStudioPage() {
  const [xml, setXml] = useState<string>("");
  const [stc, setStc] = useState<0 | 1 | 2>(0);
  const [canhoto, setCanhoto] = useState<boolean>(true);
  const [pdfUrl, setPdfUrl] = useState<string | null>(null);
  const [pdfInfo, setPdfInfo] = useState<{ sizeKb: number; filename: string; engineMode: string } | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const activeUrlRef = useRef<string | null>(null);

  const generatePdf = async (xmlContent: string, nextStc = stc, nextCanhoto = canhoto) => {
    if (!xmlContent.trim()) {
      setError("Informe ou carregue um XML de NFS-e antes de gerar o DANFSe.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const { blob, engineMode, filename } = await api.generateDanfsePdf({
        xml: xmlContent,
        stc: nextStc,
        canhoto: nextCanhoto,
      });
      if (activeUrlRef.current) {
        URL.revokeObjectURL(activeUrlRef.current);
      }
      const nextUrl = URL.createObjectURL(blob);
      activeUrlRef.current = nextUrl;
      setPdfUrl(nextUrl);
      setPdfInfo({
        sizeKb: Math.round((blob.size / 1024) * 10) / 10,
        filename,
        engineMode,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao gerar PDF DANFSe");
    } finally {
      setLoading(false);
    }
  };

  const loadSample = async (autoGenerate = true) => {
    setLoading(true);
    setError(null);
    try {
      const sample = await api.getSampleNfseXml();
      setXml(sample.xml);
      if (autoGenerate) {
        await generatePdf(sample.xml, stc, canhoto);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Erro ao carregar XML de exemplo");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void loadSample(true);
    return () => {
      if (activeUrlRef.current) {
        URL.revokeObjectURL(activeUrlRef.current);
      }
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleUploadXml = (file: File | undefined) => {
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      const text = String(reader.result || "");
      setXml(text);
      void generatePdf(text, stc, canhoto);
    };
    reader.readAsText(file, "utf-8");
  };

  const handleDownloadPdf = () => {
    if (!pdfUrl || !pdfInfo) return;
    const a = document.createElement("a");
    a.href = pdfUrl;
    a.download = pdfInfo.filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
  };

  return (
    <div className="space-y-5">
      {/* Controls Bar */}
      <section className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-emerald-500" />
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                Gerador Oficial DANFSe PDF (Padrão Nacional NFS-e + IBS/CBS)
              </h2>
            </div>
            <p className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
              Renderiza PDF real via backend com marcas d&apos;água de situação (stc) e canhoto destacável
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void loadSample(true)}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
            >
              <FileCode2 className="h-3.5 w-3.5" />
              Carregar NFS-e Exemplo
            </button>

            <input
              ref={fileInputRef}
              type="file"
              accept=".xml,text/xml,application/xml"
              className="hidden"
              onChange={(e) => handleUploadXml(e.target.files?.[0])}
            />
            <button
              type="button"
              onClick={() => fileInputRef.current?.click()}
              className="inline-flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
            >
              <Upload className="h-3.5 w-3.5" />
              Importar .xml
            </button>

            <button
              type="button"
              onClick={() => void generatePdf(xml, stc, canhoto)}
              disabled={loading}
              className="inline-flex items-center gap-1.5 rounded-xl bg-emerald-600 px-4 py-2 text-xs font-bold text-white shadow-sm hover:bg-emerald-700 disabled:opacity-60"
            >
              {loading ? <RefreshCw className="h-3.5 w-3.5 animate-spin" /> : <Printer className="h-3.5 w-3.5" />}
              {loading ? "Gerando PDF..." : "Gerar DANFSe PDF"}
            </button>

            <button
              type="button"
              onClick={handleDownloadPdf}
              disabled={!pdfUrl}
              className="inline-flex items-center gap-1.5 rounded-xl border border-emerald-500/40 bg-emerald-50 px-3.5 py-2 text-xs font-bold text-emerald-700 hover:bg-emerald-100 disabled:opacity-40 dark:bg-emerald-500/10 dark:text-emerald-300"
            >
              <Download className="h-3.5 w-3.5" />
              Baixar PDF
            </button>
          </div>
        </div>

        {/* stc & canhoto options */}
        <div className="mt-4 grid gap-3 border-t border-slate-100 pt-4 dark:border-slate-800 lg:grid-cols-4">
          {STC_OPTIONS.map((opt) => {
            const active = stc === opt.value;
            return (
              <button
                key={opt.value}
                type="button"
                onClick={() => {
                  setStc(opt.value);
                  if (xml.trim()) void generatePdf(xml, opt.value, canhoto);
                }}
                className={`rounded-xl border p-3 text-left transition ${
                  active
                    ? "border-emerald-500 bg-emerald-50/70 ring-1 ring-emerald-500/30 dark:bg-emerald-500/10"
                    : "border-slate-200 bg-slate-50/60 hover:bg-slate-100 dark:border-slate-800 dark:bg-slate-950/60"
                }`}
              >
                <div className="font-mono text-xs font-bold text-slate-900 dark:text-white">{opt.label}</div>
                <div className="mt-0.5 text-[11px] text-slate-500 dark:text-slate-400">{opt.desc}</div>
              </button>
            );
          })}

          <label className="flex cursor-pointer items-center justify-between rounded-xl border border-slate-200 bg-slate-50/60 p-3 dark:border-slate-800 dark:bg-slate-950/60">
            <div>
              <div className="text-xs font-bold text-slate-900 dark:text-white">Canhoto Destacável</div>
              <div className="text-[11px] text-slate-500 dark:text-slate-400">
                Adiciona recibo serrilhado no topo
              </div>
            </div>
            <input
              type="checkbox"
              checked={canhoto}
              onChange={(e) => {
                const nextVal = e.target.checked;
                setCanhoto(nextVal);
                if (xml.trim()) void generatePdf(xml, stc, nextVal);
              }}
              className="h-4 w-4 rounded accent-emerald-600"
            />
          </label>
        </div>
      </section>

      {error && (
        <div className="flex items-center gap-2 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-500/30 dark:bg-rose-500/10 dark:text-rose-300">
          <AlertCircle className="h-4 w-4 shrink-0" />
          <span>{error}</span>
        </div>
      )}

      {/* Split XML Editor & Live PDF Preview */}
      <section className="grid gap-6 lg:grid-cols-12">
        <div className="flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-5">
          <div className="flex items-center justify-between border-b border-slate-200 px-4 py-2.5 dark:border-slate-800">
            <span className="text-xs font-bold text-slate-800 dark:text-slate-200">
              XML da NFS-e (Editável)
            </span>
            <span className="font-mono text-[11px] text-slate-400">application/xml</span>
          </div>
          <textarea
            value={xml}
            onChange={(e) => setXml(e.target.value)}
            spellCheck={false}
            className="h-[600px] w-full resize-none bg-slate-950 p-4 font-mono text-xs leading-5 text-sky-200 focus:outline-none"
            placeholder="Cole o XML da NFS-e Padrão Nacional aqui..."
          />
        </div>

        <div className="flex flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-7">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-4 py-2.5 dark:border-slate-800">
            <span className="text-xs font-bold text-slate-800 dark:text-slate-200">
              Visualização Inline do PDF Gerado
            </span>
            {pdfInfo && (
              <div className="flex items-center gap-2 font-mono text-[11px] text-slate-500">
                <span className="rounded bg-emerald-100 px-1.5 py-0.5 font-bold text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300">
                  {pdfInfo.engineMode.toUpperCase()}
                </span>
                <span>{pdfInfo.filename}</span>
                <span className="tabular-nums">({pdfInfo.sizeKb} KB)</span>
              </div>
            )}
          </div>

          <div className="relative h-[600px] w-full bg-slate-100 dark:bg-slate-950">
            {pdfUrl ? (
              <iframe
                src={pdfUrl}
                title="Visualização DANFSe PDF"
                className="h-full w-full border-0"
              />
            ) : (
              <div className="flex h-full flex-col items-center justify-center p-8 text-center text-sm text-slate-500">
                <FileText className="mb-3 h-10 w-10 opacity-30" />
                <p>Clique em &quot;Gerar DANFSe PDF&quot; para visualizar o documento aqui.</p>
              </div>
            )}
          </div>
        </div>
      </section>
    </div>
  );
}
