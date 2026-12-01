# Simulador Web da Calculadora RTC — Receita Federal (Reforma Tributária LC 214/2025)

**Simulador Web Full-Stack para a Calculadora RTC da Receita Federal do Brasil: CBS, IBS, Imposto Seletivo (IS), Simples Nacional, Base Unificada 2026–2033, Estúdio XML (NT 2026.005) e Gerador DANFSe em PDF.**

[![Landing Page](https://img.shields.io/badge/Landing%20Page-GitHub%20Pages-10b981?style=for-the-badge)](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-simulador-web/)
[![CI](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-simulador-web/actions/workflows/ci.yml/badge.svg)](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-simulador-web/actions/workflows/ci.yml)
[![Compatível Receita Federal](https://img.shields.io/badge/Receita%20Federal-Compat%C3%ADvel%20RTC-0ea5e9?style=for-the-badge)](https://github.com/ReceitaFederal)
[![Legislação](https://img.shields.io/badge/LC%20214%2F2025-NT%202026.005-f59e0b?style=for-the-badge)](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-simulador-web/)
[![Licença MIT](https://img.shields.io/badge/Licen%C3%A7a-MIT-22c55e?style=for-the-badge)](LICENSE)

## Prévia

[![Prévia da landing page](docs/5-landing.png)](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-simulador-web/)

> **Projeto open source independente (MIT), sem vínculo com a Receita Federal.** Usa as calculadoras abertas da Receita e não substitui consultoria tributária.

> **Página de Apresentação Interativa (GitHub Pages):** [https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-simulador-web/](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-simulador-web/)

Plataforma web full-stack (**FastAPI + React + TypeScript + Tailwind CSS + Recharts**) compatível com os 3 repositórios oficiais da **Receita Federal do Brasil** (`calculadora-rtc-regime-regular`, `calculadora-rtc-simples-nacional` e `calculadora-rtc-gerador-danfse`, além de suporte opcional ao `RFB_GATEWAY_URL`) com **motor híbrido `RFB_MODE=auto|live|sandbox`**.

---

## Ecossistema Completo — Suíte Receita Federal (4 Repositórios)

Esta suíte de código aberto estende os projetos oficiais publicados em [github.com/ReceitaFederal](https://github.com/ReceitaFederal) com quatro soluções complementares e 100% em Português do Brasil:

| Projeto | Função Principal | Repositório GitHub | Landing Page (GitHub Pages) |
| :--- | :--- | :--- | :--- |
| **API Gateway & SDKs** | API Gateway Unificada (FastAPI), SDK Python/TypeScript e CLI `rfb-rtc` | [receita-federal-calculadora-rtc-api-sdk](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-api-sdk) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-api-sdk/) |
| **Copiloto Fiscal IA & MCP** | Servidor MCP com 10 ferramentas determinísticas e Copiloto sem alucinação | [receita-federal-calculadora-rtc-copiloto-mcp](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-copiloto-mcp) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-copiloto-mcp/) |
| **Auditor Fiscal em Lote** | Auditoria de XML/ZIP/CSV/Excel, curva 2026–2033 e relatórios HTML/PDF/CSV | [receita-federal-calculadora-rtc-auditor-lote](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-auditor-lote) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-auditor-lote/) |
| **Simulador Web Full-Stack** *(este repositório)* | Comparador Regime Geral vs Simples, Base Unificada, Dados Abertos, XML e DANFSe | [receita-federal-calculadora-rtc-simulador-web](https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-simulador-web) | [Acessar Página](https://marlonferreira1800-hue.github.io/receita-federal-calculadora-rtc-simulador-web/) |

---

## Principais Funcionalidades (5 Módulos Interativos)

1. **Comparador Tributário (Regime Geral vs Simples Nacional)**
   - **5 cenários brasileiros em 1 clique**:
     - `operacao_mista_rfb` — Referência oficial (`docs/exemplos.md`) com Cesta Básica (`-100%`), Educação (`-60%`), Bebida com Imposto Seletivo na base de IBS/CBS e erro `REG-011` (`02013000`/`200035`).
     - `saas_ti_fator_r` — Software SaaS & Consultoria TI (Anexo V → Anexo III via Fator R ≥ 28%).
     - `cesta_basica_varejo` — Supermercado com Cesta Básica Nacional (Art. 125 LC 214/2025).
     - `bebidas_imposto_seletivo` — Distribuidora de bebidas com IS *ad valorem* + *ad rem* e sublimite estadual R$ 3,6M.
     - `clinica_saude_reducao_60` — Clínica médica & diagnósticos com redução de 60% (`CST 200 / cClassTrib 200029`).
   - Editor multi-item (NCM/NBS, CST, `cClassTrib`, base, alíquotas nominais, Imposto Seletivo, Anexo Simples, RBT12, Fator R, Sublimite e opção Art. 41 IBS/CBS por fora).
   - Cards comparativos lado a lado, banner de economia estimada, gráfico **Recharts** por tributo, memória de cálculo auditável expansível e inspetor de diagnósticos **`REG-*` / `VSN-*`**.

2. **Base de Cálculo Unificada (Vigência 2026–2033)**
   - Seletor interativo de ano (`2026` a `2033`), tipo de documento (`55` NF-e / `65` NFC-e) e natureza (`bem` / `servico`).
   - Recálculo instantâneo de `baseRG`, `baseIS` e `baseSN` a partir de `vProd`, `vFrete`, `vSeg`, `vOutro`, `vDesc`, `vIS`, `vPIS`, `vCOFINS`, `vICMS` e `vFCP`.
   - Regras reais de transição constitucional: dedução integral em 2026, extinção de PIS/COFINS em 2027 (`VIG-2027-PISCOFINS`), redução escalonada de ICMS/ISS em 2029–2032 (`VIG-2029-TRANSICAO`) e vigência plena do IVA Dual em 2033 (`VIG-2033-PLENA`).

3. **Explorador de Dados Abertos RFB**
   - Catálogo pesquisável em 7 abas: **NCM**, **NBS**, **CST & `cClassTrib`**, **Alíquotas UF/Município**, **Atividades Simples Nacional**, **Fundamentações LC 214/2025** e **Códigos `REG-*` / `VSN-*`**, com cópia rápida de códigos em 1 clique.

4. **Estúdio XML (Gerador & Validador NT 2026.005)**
   - Geração de grupos `<IBSCBS>` e `<IS>` ou nota completa (`nfe`, `nfce`, `nfse` × `grupo`, `nota`) direto da simulação ativa ou dos cenários pré-configurados.
   - Validação sintática (`lxml`) e semântica (CST 3 dígitos, `cClassTrib` 6 dígitos, grupos obrigatórios e conferência aritmética) com indicação exata de **linha e coluna**, cópia e download `.xml`.

5. **Estúdio DANFSe (PDF Real com Visualização Inline)**
   - Carregamento em 1 clique de NFS-e Padrão Nacional com grupo `<IBSCBS>`, editor XML e envio de `.xml`.
   - Controles de situação (`stc=0` Normal, `stc=1` Cancelada com marca d'água vermelha, `stc=2` Substituída com marca d'água âmbar) e `canhoto` destacável.
   - Geração real de PDF via backend (`fpdf2` ou serviço oficial RFB) com visualização inline via `blob:` em `<iframe>` e download direto.

---

## Arquitetura

```text
receita-federal-calculadora-rtc-simulador-web/
├── backend/                          # FastAPI BFF (porta padrão 8020)
│   ├── pyproject.toml
│   ├── src/rfb_workbench_api/
│   │   ├── config.py                 # RFB_MODE=auto|live|sandbox & URLs RFB
│   │   ├── models.py                 # Contratos Pydantic v2 (LC 214/2025 & NT 2026.005)
│   │   ├── presets.py                # 5 presets brasileiros + XML NFS-e de exemplo
│   │   ├── rfb_service.py            # Motor híbrido + XML lxml + PDF DANFSe fpdf2
│   │   ├── main.py                   # Aplicação FastAPI & entrypoint uvicorn
│   │   └── routes/                   # comparador, base_unificada, dados_abertos, xml_studio, danfse, presets, health
│   └── tests/test_api.py             # Suíte Pytest (22 testes automatizados)
├── frontend/                         # React + Vite + TypeScript + Tailwind + Recharts
│   ├── vite.config.ts                # Proxy /api -> http://localhost:8020
│   └── src/
│       ├── App.tsx                   # Shell fiscal + tema claro/escuro + selo de motor
│       ├── lib/api.ts                # Cliente HTTP tipado
│       └── pages/                    # 5 módulos visuais completos
├── docs/                             # Landing Page SEO publicada no GitHub Pages
├── .github/workflows/ci.yml          # Pipeline CI (Pytest + build React/TypeScript)
├── Dockerfile.backend
├── Dockerfile.frontend
├── nginx.conf
├── docker-compose.yml                # Inclui --profile rfb-official para os 3 containers RFB
├── .env.example
└── LICENSE                           # MIT
```

---

## Modo Híbrido (`RFB_MODE`)

| Modo | Comportamento |
| :--- | :--- |
| `auto` *(padrão)* | Sonda os microserviços oficiais RFB (ou `RFB_GATEWAY_URL`). Se disponíveis, opera em modo **Live RFB**; se offline, ativa automaticamente o motor determinístico **Sandbox LC 214/2025**. |
| `live` | Exige conectividade com os serviços oficiais RFB (retorna HTTP `502`/`503` se indisponíveis). |
| `sandbox` | Executa exclusivamente o motor determinístico local de LC 214/2025 & NT 2026.005 (latência < 5ms, ideal para demonstrações, CI e uso offline). |

Todas as respostas incluem o cabeçalho `X-RFB-Engine-Mode: live | sandbox`.

---

## Como Executar Localmente

### 0. Clonar o Repositório

```bash
git clone https://github.com/marlonferreira1800-hue/receita-federal-calculadora-rtc-simulador-web.git
cd receita-federal-calculadora-rtc-simulador-web
```

### 1. Backend BFF (porta `8020`)

**Windows (PowerShell):**
```powershell
uv venv backend\.venv
uv pip install --python backend\.venv\Scripts\python.exe -e "backend[dev]"
backend\.venv\Scripts\uvicorn rfb_workbench_api.main:app --reload --port 8020
```

**Linux / macOS:**
```bash
uv venv backend/.venv
uv pip install --python backend/.venv/bin/python -e "backend[dev]"
backend/.venv/bin/uvicorn rfb_workbench_api.main:app --reload --port 8020
```

Documentação interativa Swagger disponível em `http://localhost:8020/docs`.

### 2. Interface Web do Simulador (porta `5173`)

```bash
cd frontend
npm install
npm run dev
```

Acesse `http://localhost:5173`. O proxy do Vite redireciona `/api/*` automaticamente para `http://localhost:8020`.

### 3. Docker Compose

Somente o Simulador Web (modo híbrido / sandbox):
```bash
docker compose up --build
```

Simulador Web + 3 containers oficiais da Receita Federal (`rfb-official`):
```bash
docker compose --profile rfb-official up --build
```

---

## Endpoints da API BFF

| Método | Rota | Descrição |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Status do BFF, motor ativo (`live`/`sandbox`) e sonda dos serviços RFB |
| `GET` | `/api/presets` | Lista os 5 cenários brasileiros pré-configurados |
| `GET` | `/api/presets/{id}` | Detalhes de um cenário específico |
| `POST` | `/api/comparador/simular` | Simulação lado a lado Regime Geral vs Simples Nacional + economia + gráficos |
| `POST` | `/api/comparador/regime-geral` | Apuração Regime Geral com `memoriaCalculo` e diagnósticos `REG-*` |
| `POST` | `/api/comparador/simples-nacional` | Apuração Simples Nacional (Anexos I–V, Fator R, sublimite, Art. 41, `VSN-*`) |
| `POST` | `/api/base-unificada/calcular` | Base de Cálculo Unificada (`baseRG`, `baseIS`, `baseSN`) com regras 2026–2033 |
| `GET` | `/api/dados-abertos/resumo` | Sumário das 7 categorias do catálogo fiscal |
| `GET` | `/api/dados-abertos/{categoria}?q=` | Consulta filtrável (`ncm`, `nbs`, `cst`, `aliquotas`, `atividades-simples`, `fundamentacoes`, `erros`) |
| `POST` | `/api/xml-studio/generate` | Gera XML NT 2026.005 (`nfe`/`nfce`/`nfse` × `grupo`/`nota`) |
| `POST` | `/api/xml-studio/validate` | Valida XML com `lxml` retornando erros com linha/coluna e resumo de tributos |
| `GET` | `/api/danfse/sample` | Retorna XML NFS-e Padrão Nacional de exemplo |
| `POST` | `/api/danfse/pdf?stc=0\|1\|2&canhoto=true\|false` | Gera PDF real do DANFSe (`application/pdf`) |

---

## Testes & Build

```powershell
# Testes automatizados do Backend (22 testes)
backend\.venv\Scripts\pytest backend/tests -v

# Checagem TypeScript + Build de produção da Interface Web
cd frontend
npm run build
```

---

## Referências Legais & Técnicas

- **Emenda Constitucional nº 132/2023** — Reforma Tributária sobre o Consumo (IVA Dual).
- **Lei Complementar nº 214/2025** — Institui IBS, CBS e Imposto Seletivo (IS), Cesta Básica Nacional (Art. 125), reduções de 60% para Saúde e Educação (Arts. 129–130), opção híbrida do Simples Nacional (Art. 41) e cronograma 2026–2033.
- **Lei Complementar nº 123/2006** — Estatuto Nacional da Microempresa e Empresa de Pequeno Porte (Simples Nacional, Anexos I–V, Fator R e Sublimite).
- **Nota Técnica 2026.005** — Leiaute XML dos grupos `<IBSCBS>` e `<IS>` para NF-e, NFC-e e NFS-e Padrão Nacional.

---

## Palavras-chave & Compatibilidade Oficial

Este repositório foi projetado com total aderência aos contratos dos repositórios oficiais publicados pela **Receita Federal do Brasil** ([github.com/ReceitaFederal](https://github.com/ReceitaFederal)):

- `ReceitaFederal/calculadora-rtc-regime-regular` — Cálculo de CBS, IBS e Imposto Seletivo (Regime Geral)
- `ReceitaFederal/calculadora-rtc-simples-nacional` — Observabilidade e apuração do Simples Nacional (Anexos I–V, Fator R, Sublimite e Art. 41)
- `ReceitaFederal/calculadora-rtc-gerador-danfse` — Geração de DANFSe em PDF a partir do XML NFS-e Padrão Nacional

**Termos cobertos:** Receita Federal, Calculadora RTC, Reforma Tributária, LC 214/2025, NT 2026.005, CBS, IBS, Imposto Seletivo (IS), Simples Nacional, DANFSe, NF-e, NFC-e, NFS-e, Base de Cálculo Unificada 2026–2033, Dados Abertos Tributários, FastAPI, React, TypeScript.

## Contribuição, Segurança & Licença

- Consulte [CONTRIBUTING.md](CONTRIBUTING.md) para contribuir com melhorias e novos cenários fiscais.
- Consulte [SECURITY.md](SECURITY.md) para reportar vulnerabilidades com responsabilidade.
- Distribuído sob a licença **MIT** — veja [LICENSE](LICENSE).
