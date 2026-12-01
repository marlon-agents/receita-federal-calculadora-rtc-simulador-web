# Política de Segurança

## Versões Suportadas

| Versão | Suporte de Segurança |
| :--- | :--- |
| `1.x` (`main`) | Ativo |

## Como Reportar uma Vulnerabilidade

Se você identificar uma vulnerabilidade de segurança — incluindo falhas de validação XML (`lxml`/XXE), injeção de conteúdo na geração de PDF DANFSe, exposição indevida de variáveis de ambiente ou falhas na API BFF FastAPI — **não abra uma issue pública**.

1. Utilize a aba **Security → Report a vulnerability** (*Private Vulnerability Reporting*) neste repositório no GitHub, ou entre em contato diretamente com o mantenedor pelo perfil [@marlonferreira1800-hue](https://github.com/marlonferreira1800-hue).
2. Inclua os passos mínimos para reprodução, versão utilizada e impacto estimado.
3. Nosso objetivo é confirmar o recebimento em até **48 horas** e disponibilizar correção coordenada com crédito ao pesquisador, se desejado.

## Boas Práticas de Implantação

- Nunca exponha credenciais ou tokens em arquivos `.env` versionados no Git.
- Em produção, publique a API BFF atrás de proxy reverso com TLS (HTTPS) e restrinja `CORS` às origens autorizadas.
- Valide sempre que a versão do motor oficial da Receita Federal (`RFB_MODE=live`) esteja atualizada quando conectada aos containers oficiais.

## Aviso Legal Tributário

Este é um projeto independente de código aberto, compatível com os contratos públicos da Calculadora RTC da Receita Federal do Brasil (**LC 214/2025** e **NT 2026.005**), destinado a simulações, estudos técnicos e integração de sistemas. Ele não possui vínculo institucional oficial com a Receita Federal e não substitui a validação contábil ou jurídica em ambiente de produção.
