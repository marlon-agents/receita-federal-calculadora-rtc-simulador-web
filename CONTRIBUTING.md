# Guia de Contribuição

Obrigado pelo interesse em contribuir com o **Simulador Web da Calculadora RTC — Receita Federal** (`receita-federal-calculadora-rtc-simulador-web`).

## Como Contribuir

1. Faça um *fork* deste repositório e crie uma *branch* descritiva a partir da `main`:
   ```bash
   git checkout -b feat/sua-melhoria
   ```
2. Configure o ambiente local e valide os testes antes de abrir o *Pull Request*:
   - **Backend (Python 3.10+ / FastAPI):**
     ```bash
     uv venv backend/.venv
     uv pip install --python backend/.venv/bin/python -e "backend[dev]"
     backend/.venv/bin/pytest backend/tests -v
     ```
     *(No Windows PowerShell, use `backend\.venv\Scripts\python.exe` e `backend\.venv\Scripts\pytest`.)*
   - **Interface Web (Node.js 20+ / React + TypeScript):**
     ```bash
     cd frontend
     npm ci
     npm run build
     ```
3. Mantenha toda a documentação, mensagens de erro, interface e comentários voltados ao usuário **100% em Português do Brasil (PT-BR)**.
4. Garanta que alterações nas regras fiscais citem expressamente a base legal aplicável (**EC 132/2023**, **LC 214/2025**, **LC 123/2006** ou **Nota Técnica 2026.005**) e acompanhem testes automatizados.
5. Envie um *Pull Request* claro explicando o problema resolvido, os cenários validados e eventuais impactos na API BFF ou nos 5 módulos visuais.

## Padrão de Commits

Utilizamos o padrão de commits semânticos:
- `feat(...)`: nova funcionalidade fiscal ou módulo visual
- `fix(...)`: correção de cálculo, validação XML, PDF DANFSe ou interface
- `docs(...)`: documentação, exemplos e página de apresentação (`docs/`)
- `test(...)`: ampliação de cobertura automatizada
- `ci(...)`: ajustes no fluxo de integração contínua
