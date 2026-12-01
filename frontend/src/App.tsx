import { useEffect, useState } from "react";
import {
  Calculator,
  Code2,
  Database,
  FileText,
  Layers,
  Menu,
  Moon,
  RefreshCw,
  Scale,
  ShieldCheck,
  Sun,
  X,
} from "lucide-react";
import { api } from "./lib/api";
import type { ComparadorRequest, HealthResponse, WorkspaceTab } from "./types/rfb";
import ComparadorPage from "./pages/ComparadorPage";
import BaseUnificadaPage from "./pages/BaseUnificadaPage";
import DadosAbertosPage from "./pages/DadosAbertosPage";
import XmlStudioPage from "./pages/XmlStudioPage";
import DanfseStudioPage from "./pages/DanfseStudioPage";

interface NavItem {
  id: WorkspaceTab;
  label: string;
  subtitle: string;
  icon: typeof Scale;
}

const NAV_ITEMS: NavItem[] = [
  {
    id: "comparador",
    label: "Comparador Tributário",
    subtitle: "Regime Geral vs Simples",
    icon: Scale,
  },
  {
    id: "base-unificada",
    label: "Base Unificada",
    subtitle: "Vigência 2026–2033",
    icon: Layers,
  },
  {
    id: "dados-abertos",
    label: "Dados Abertos RFB",
    subtitle: "NCM, NBS, CST & Alíquotas",
    icon: Database,
  },
  {
    id: "xml-studio",
    label: "Estúdio XML",
    subtitle: "Gerador & Validador NT",
    icon: Code2,
  },
  {
    id: "danfse-studio",
    label: "Estúdio DANFSe",
    subtitle: "PDF Real + Visualização",
    icon: FileText,
  },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<WorkspaceTab>("comparador");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [darkMode, setDarkMode] = useState<boolean>(() => {
    const saved = localStorage.getItem("rfb-workbench-theme");
    if (saved) return saved === "dark";
    return window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? true;
  });
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [healthLoading, setHealthLoading] = useState(false);
  const [sharedSimulation, setSharedSimulation] = useState<ComparadorRequest | null>(null);

  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) {
      root.classList.add("dark");
      localStorage.setItem("rfb-workbench-theme", "dark");
    } else {
      root.classList.remove("dark");
      localStorage.setItem("rfb-workbench-theme", "light");
    }
  }, [darkMode]);

  const fetchHealth = async (force = false) => {
    setHealthLoading(true);
    try {
      const data = await api.getHealth(force);
      setHealth(data);
    } catch {
      setHealth(null);
    } finally {
      setHealthLoading(false);
    }
  };

  useEffect(() => {
    void fetchHealth(false);
  }, []);

  const activeNav = NAV_ITEMS.find((item) => item.id === activeTab) ?? NAV_ITEMS[0];
  const isLive = health?.activeEngine === "live";

  const handleSendToXml = (sim: ComparadorRequest) => {
    setSharedSimulation(sim);
    setActiveTab("xml-studio");
  };

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 transition-colors dark:bg-slate-950 dark:text-slate-100">
      {/* Mobile overlay */}
      {mobileMenuOpen && (
        <div
          className="fixed inset-0 z-40 bg-slate-950/60 backdrop-blur-sm lg:hidden"
          onClick={() => setMobileMenuOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed inset-y-0 left-0 z-50 flex w-72 flex-col border-r border-slate-200 bg-white transition-transform duration-200 dark:border-slate-800/90 dark:bg-slate-900 lg:translate-x-0 ${
          mobileMenuOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-16 items-center justify-between border-b border-slate-200 px-5 dark:border-slate-800">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-gradient-to-br from-emerald-500 to-teal-700 text-white shadow-sm">
              <Calculator className="h-5 w-5" />
            </div>
            <div>
              <div className="text-sm font-bold tracking-tight text-slate-900 dark:text-white">
                Simulador RTC · RFB
              </div>
              <div className="text-[11px] font-medium text-slate-500 dark:text-slate-400">
                LC 214/2025 · NT 2026.005
              </div>
            </div>
          </div>
          <button
            type="button"
            onClick={() => setMobileMenuOpen(false)}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 dark:hover:bg-slate-800 lg:hidden"
            aria-label="Fechar menu"
          >
            <X className="h-5 w-5" />
          </button>
        </div>

        <nav className="flex-1 space-y-1.5 overflow-y-auto px-3 py-4">
          <div className="px-3 pb-1 text-[10px] font-semibold uppercase tracking-wider text-slate-400 dark:text-slate-500">
            Módulos Fiscais
          </div>
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => {
                  setActiveTab(item.id);
                  setMobileMenuOpen(false);
                }}
                className={`group flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-left transition-all ${
                  active
                    ? "bg-emerald-50 text-emerald-800 ring-1 ring-emerald-200 dark:bg-emerald-500/10 dark:text-emerald-300 dark:ring-emerald-500/30"
                    : "text-slate-600 hover:bg-slate-100 dark:text-slate-400 dark:hover:bg-slate-800/70 dark:hover:text-slate-200"
                }`}
              >
                <div
                  className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg transition-colors ${
                    active
                      ? "bg-emerald-600 text-white dark:bg-emerald-500 dark:text-slate-950"
                      : "bg-slate-100 text-slate-500 group-hover:bg-slate-200 dark:bg-slate-800 dark:text-slate-400"
                  }`}
                >
                  <Icon className="h-4 w-4" />
                </div>
                <div className="min-w-0">
                  <div className="truncate text-sm font-semibold">{item.label}</div>
                  <div className="truncate text-[11px] opacity-75">{item.subtitle}</div>
                </div>
              </button>
            );
          })}
        </nav>

        {/* Engine Status Card */}
        <div className="border-t border-slate-200 p-4 dark:border-slate-800">
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-3 dark:border-slate-800 dark:bg-slate-950/70">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span
                  className={`h-2.5 w-2.5 rounded-full ${
                    health
                      ? isLive
                        ? "bg-emerald-500 shadow-[0_0_8px_rgba(16,185,129,0.7)]"
                        : "bg-amber-500"
                      : "bg-rose-500"
                  }`}
                />
                <span className="text-xs font-semibold text-slate-800 dark:text-slate-200">
                  {health ? health.engineBadge : "Backend desconectado"}
                </span>
              </div>
              <button
                type="button"
                onClick={() => void fetchHealth(true)}
                className="rounded-md p-1 text-slate-400 hover:bg-slate-200 hover:text-slate-700 dark:hover:bg-slate-800 dark:hover:text-slate-200"
                title="Reverificar motores RFB"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${healthLoading ? "animate-spin" : ""}`} />
              </button>
            </div>
            <div className="mt-2 space-y-1 text-[11px] text-slate-500 dark:text-slate-400">
              <div className="flex items-center justify-between">
                <span>Modo BFF:</span>
                <span className="font-mono font-medium uppercase text-slate-700 dark:text-slate-300">
                  {health?.rfbModeConfig ?? "auto"}
                </span>
              </div>
              {health?.services.slice(0, 3).map((svc) => (
                <div key={svc.nome} className="flex items-center justify-between gap-2">
                  <span className="truncate">{svc.nome.replace("calculadora-rtc-", "")}</span>
                  <span
                    className={`shrink-0 rounded px-1.5 py-0.5 font-mono text-[10px] ${
                      svc.disponivel
                        ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-300"
                        : "bg-slate-200 text-slate-600 dark:bg-slate-800 dark:text-slate-400"
                    }`}
                  >
                    {svc.disponivel ? "LIVE" : "SANDBOX"}
                  </span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </aside>

      {/* Main content area */}
      <div className="flex min-h-screen flex-col lg:pl-72">
        {/* Topbar */}
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-slate-200 bg-white/85 px-4 backdrop-blur-md dark:border-slate-800 dark:bg-slate-900/85 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800 lg:hidden"
              aria-label="Abrir menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div>
              <h1 className="text-base font-bold tracking-tight text-slate-900 dark:text-white sm:text-lg">
                {activeNav.label}
              </h1>
              <p className="hidden text-xs text-slate-500 dark:text-slate-400 sm:block">
                Simulador Visual da Reforma Tributária Brasileira · IBS, CBS, IS & Simples Nacional
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <div
              className={`hidden items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-medium sm:flex ${
                isLive
                  ? "border-emerald-200 bg-emerald-50 text-emerald-700 dark:border-emerald-500/30 dark:bg-emerald-500/10 dark:text-emerald-300"
                  : "border-amber-200 bg-amber-50 text-amber-800 dark:border-amber-500/30 dark:bg-amber-500/10 dark:text-amber-300"
              }`}
            >
              <ShieldCheck className="h-3.5 w-3.5" />
              <span>{health?.engineBadge ?? "Motor: Sandbox LC 214/2025"}</span>
            </div>

            <button
              type="button"
              onClick={() => setDarkMode((prev) => !prev)}
              className="flex items-center gap-1.5 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700 transition hover:bg-slate-100 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200 dark:hover:bg-slate-700"
              aria-label="Alternar tema claro/escuro"
            >
              {darkMode ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4 text-slate-600" />}
              <span className="hidden sm:inline">{darkMode ? "Claro" : "Escuro"}</span>
            </button>
          </div>
        </header>

        {/* Active Workspace */}
        <main className="mx-auto w-full max-w-[1440px] flex-1 p-4 sm:p-6">
          {activeTab === "comparador" && (
            <ComparadorPage darkMode={darkMode} onSendToXml={handleSendToXml} />
          )}
          {activeTab === "base-unificada" && <BaseUnificadaPage darkMode={darkMode} />}
          {activeTab === "dados-abertos" && <DadosAbertosPage />}
          {activeTab === "xml-studio" && <XmlStudioPage initialSimulation={sharedSimulation} />}
          {activeTab === "danfse-studio" && <DanfseStudioPage />}
        </main>
      </div>
    </div>
  );
}
