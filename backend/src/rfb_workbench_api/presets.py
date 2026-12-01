"""5 presets brasileiros realistas (LC 214/2025 & NT 2026.005) e XML NFS-e de exemplo."""

from __future__ import annotations

from .models import (
    AliquotasNominaisInput,
    ComparadorRequest,
    ImpostoSeletivoInput,
    ItemSimulacaoInput,
    PresetSummary,
    SimplesConfigInput,
)


PRESETS_LIST: list[PresetSummary] = [
    PresetSummary(
        id="operacao_mista_rfb",
        titulo="Operação Mista Oficial RFB",
        subtitulo="Cenário de referência (docs/exemplos.md) com Cesta Básica, Educação, IS e erro REG-011",
        categoria="Referência Oficial RFB",
        destaques=[
            "Cesta Básica (-100%)",
            "Educação (-60%)",
            "IS integra base CBS/IBS",
            "Diagnóstico REG-011",
        ],
        payload=ComparadorRequest(
            id="RFB-EXEMPLO-MISTO-2026",
            versao="1.0.0",
            dhFatoGerador="2026-07-15T10:30:00-03:00",
            anoVigencia=2026,
            uf="SP",
            municipio="3550308",
            municipioNome="São Paulo",
            tpDoc=55,
            simplesConfig=SimplesConfigInput(
                anexo="I",
                rbt12=1_450_000.0,
                fatorR=0.22,
                aplicarFatorR=True,
                impedimentoSublimite=False,
                recolhePorFora=False,
                crt=1,
                opSimpNac=3,
            ),
            itens=[
                ItemSimulacaoInput(
                    numero=1,
                    descricao="Arroz beneficiado tipo 1 (Cesta Básica Nacional)",
                    ncm="10063021",
                    cst="200",
                    cClassTrib="200003",
                    baseCalculo=1200.00,
                    quantidade=200,
                    unidade="KG",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.70, ibsMun=7.00),
                    anexoSimples="I",
                ),
                ItemSimulacaoInput(
                    numero=2,
                    descricao="Mensalidade de curso de graduação (Educação -60%)",
                    nbs="122011200",
                    cst="200",
                    cClassTrib="200028",
                    baseCalculo=2500.00,
                    quantidade=1,
                    unidade="UN",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.70, ibsMun=7.00),
                    anexoSimples="III",
                ),
                ItemSimulacaoInput(
                    numero=3,
                    descricao="Cerveja de malte puro (Imposto Seletivo na base)",
                    ncm="22030000",
                    cst="000",
                    cClassTrib="000001",
                    baseCalculo=1500.00,
                    quantidade=150,
                    unidade="L",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.70, ibsMun=7.00),
                    impostoSeletivo=ImpostoSeletivoInput(
                        habilitado=True,
                        cstIS="000",
                        cClassTribIS="000001",
                        aliquotaAdValorem=12.0,
                        aliquotaAdRem=0.50,
                    ),
                    anexoSimples="I",
                ),
                ItemSimulacaoInput(
                    numero=4,
                    descricao="Carne bovina desossada com cClassTrib divergente (Teste REG-011)",
                    ncm="02013000",
                    cst="200",
                    cClassTrib="200035",
                    baseCalculo=1800.00,
                    quantidade=40,
                    unidade="KG",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.70, ibsMun=7.00),
                    anexoSimples="I",
                ),
            ],
        ),
    ),
    PresetSummary(
        id="saas_ti_fator_r",
        titulo="SaaS & Engenharia de Software (Fator R)",
        subtitulo="Licenciamento SaaS e consultoria TI com migração Anexo V -> Anexo III (Fator R >= 28%)",
        categoria="Tecnologia & Serviços",
        destaques=[
            "Fator R 31% (Anexo V → III)",
            "NBS 115021000 / 115012000",
            "Crédito B2B vs DAS",
        ],
        payload=ComparadorRequest(
            id="RFB-SAAS-TI-2026",
            versao="1.0.0",
            dhFatoGerador="2026-08-10T14:00:00-03:00",
            anoVigencia=2026,
            uf="SC",
            municipio="4205407",
            municipioNome="Florianópolis",
            tpDoc=91,
            simplesConfig=SimplesConfigInput(
                anexo="V",
                rbt12=1_680_000.0,
                fatorR=0.31,
                aplicarFatorR=True,
                impedimentoSublimite=False,
                recolhePorFora=False,
                crt=1,
                opSimpNac=3,
            ),
            itens=[
                ItemSimulacaoInput(
                    numero=1,
                    descricao="Assinatura mensal plataforma SaaS Analytics Enterprise",
                    nbs="115021000",
                    cst="000",
                    cClassTrib="000001",
                    baseCalculo=18500.00,
                    quantidade=1,
                    unidade="MES",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.20, ibsMun=6.80),
                    anexoSimples="V",
                ),
                ItemSimulacaoInput(
                    numero=2,
                    descricao="Consultoria em arquitetura cloud e integração ERP",
                    nbs="115012000",
                    cst="000",
                    cClassTrib="000001",
                    baseCalculo=12000.00,
                    quantidade=80,
                    unidade="HR",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.20, ibsMun=6.80),
                    anexoSimples="V",
                ),
            ],
        ),
    ),
    PresetSummary(
        id="cesta_basica_varejo",
        titulo="Varejo Supermercadista & Cesta Básica",
        subtitulo="Mix de produtos com alíquota zero da Cesta Básica Nacional (Art. 125) e item padrão",
        categoria="Varejo & Alimentos",
        destaques=[
            "Alíquota Zero (-100%)",
            "Arroz, Feijão e Leite",
            "Anexo I Comércio",
        ],
        payload=ComparadorRequest(
            id="RFB-CESTA-BASICA-2026",
            versao="1.0.0",
            dhFatoGerador="2026-09-05T09:15:00-03:00",
            anoVigencia=2026,
            uf="MG",
            municipio="3106200",
            municipioNome="Belo Horizonte",
            tpDoc=65,
            simplesConfig=SimplesConfigInput(
                anexo="I",
                rbt12=2_400_000.0,
                fatorR=0.18,
                aplicarFatorR=False,
                impedimentoSublimite=False,
                recolhePorFora=False,
                crt=1,
                opSimpNac=3,
            ),
            itens=[
                ItemSimulacaoInput(
                    numero=1,
                    descricao="Arroz agulhinha tipo 1 pacote 5kg",
                    ncm="10063021",
                    cst="200",
                    cClassTrib="200003",
                    baseCalculo=4800.00,
                    quantidade=160,
                    unidade="PCT",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.80, ibsMun=6.90),
                    anexoSimples="I",
                ),
                ItemSimulacaoInput(
                    numero=2,
                    descricao="Feijão carioca tipo 1 pacote 1kg",
                    ncm="07133399",
                    cst="200",
                    cClassTrib="200003",
                    baseCalculo=2900.00,
                    quantidade=350,
                    unidade="KG",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.80, ibsMun=6.90),
                    anexoSimples="I",
                ),
                ItemSimulacaoInput(
                    numero=3,
                    descricao="Leite fluido pasteurizado integral 1L",
                    ncm="04011010",
                    cst="200",
                    cClassTrib="200003",
                    baseCalculo=3100.00,
                    quantidade=620,
                    unidade="L",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.80, ibsMun=6.90),
                    anexoSimples="I",
                ),
                ItemSimulacaoInput(
                    numero=4,
                    descricao="Detergente multiuso e limpeza doméstica (tributação padrão)",
                    ncm="34025000",
                    cst="000",
                    cClassTrib="000001",
                    baseCalculo=2200.00,
                    quantidade=400,
                    unidade="UN",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.80, ibsMun=6.90),
                    anexoSimples="I",
                ),
            ],
        ),
    ),
    PresetSummary(
        id="bebidas_imposto_seletivo",
        titulo="Distribuidora de Bebidas (Imposto Seletivo)",
        subtitulo="Cervejas e bebidas açucaradas com IS ad valorem + ad rem integrando a base de IBS e CBS",
        categoria="Indústria & Bebidas",
        destaques=[
            "IS Ad Valorem + Ad Rem",
            "Base CBS/IBS = Base + IS",
            "IS devido mesmo no SN",
        ],
        payload=ComparadorRequest(
            id="RFB-BEBIDAS-IS-2027",
            versao="1.0.0",
            dhFatoGerador="2027-03-20T16:45:00-03:00",
            anoVigencia=2027,
            uf="RJ",
            municipio="3304557",
            municipioNome="Rio de Janeiro",
            tpDoc=55,
            simplesConfig=SimplesConfigInput(
                anexo="I",
                rbt12=3_900_000.0,
                fatorR=0.14,
                aplicarFatorR=False,
                impedimentoSublimite=True,
                recolhePorFora=False,
                crt=2,
                opSimpNac=3,
            ),
            itens=[
                ItemSimulacaoInput(
                    numero=1,
                    descricao="Cerveja Pilsen lata 350ml (fardo 12 un)",
                    ncm="22030000",
                    cst="000",
                    cClassTrib="000001",
                    baseCalculo=14000.00,
                    quantidade=1200,
                    unidade="L",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=11.40, ibsMun=7.20),
                    impostoSeletivo=ImpostoSeletivoInput(
                        habilitado=True,
                        cstIS="000",
                        cClassTribIS="000001",
                        aliquotaAdValorem=14.0,
                        aliquotaAdRem=0.65,
                    ),
                    anexoSimples="I",
                ),
                ItemSimulacaoInput(
                    numero=2,
                    descricao="Refrigerante cola PET 2L (bebida açucarada)",
                    ncm="22021000",
                    cst="000",
                    cClassTrib="000001",
                    baseCalculo=8500.00,
                    quantidade=1700,
                    unidade="L",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=11.40, ibsMun=7.20),
                    impostoSeletivo=ImpostoSeletivoInput(
                        habilitado=True,
                        cstIS="000",
                        cClassTribIS="000001",
                        aliquotaAdValorem=10.0,
                        aliquotaAdRem=0.25,
                    ),
                    anexoSimples="I",
                ),
            ],
        ),
    ),
    PresetSummary(
        id="clinica_saude_reducao_60",
        titulo="Clínica Médica & Diagnósticos (-60%)",
        subtitulo="Serviços de saúde com redução de 60% em IBS/CBS (Art. 129 LC 214/2025) vs Simples",
        categoria="Saúde & Serviços",
        destaques=[
            "Redução de 60% IBS/CBS",
            "CST 200 / cClassTrib 200029",
            "Regime Geral competitivo",
        ],
        payload=ComparadorRequest(
            id="RFB-SAUDE-60-2026",
            versao="1.0.0",
            dhFatoGerador="2026-10-12T11:20:00-03:00",
            anoVigencia=2026,
            uf="PR",
            municipio="4106902",
            municipioNome="Curitiba",
            tpDoc=91,
            simplesConfig=SimplesConfigInput(
                anexo="V",
                rbt12=2_100_000.0,
                fatorR=0.25,
                aplicarFatorR=True,
                impedimentoSublimite=False,
                recolhePorFora=False,
                crt=1,
                opSimpNac=3,
            ),
            itens=[
                ItemSimulacaoInput(
                    numero=1,
                    descricao="Consultas médicas ambulatoriais especializadas",
                    nbs="123011100",
                    cst="200",
                    cClassTrib="200029",
                    baseCalculo=28000.00,
                    quantidade=70,
                    unidade="CON",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.50, ibsMun=6.80),
                    anexoSimples="V",
                ),
                ItemSimulacaoInput(
                    numero=2,
                    descricao="Exames laboratoriais e diagnóstico por imagem",
                    nbs="123012100",
                    cst="200",
                    cClassTrib="200029",
                    baseCalculo=19500.00,
                    quantidade=45,
                    unidade="EXA",
                    aliquotasNominais=AliquotasNominaisInput(cbs=8.80, ibsUf=10.50, ibsMun=6.80),
                    anexoSimples="V",
                ),
            ],
        ),
    ),
]

PRESETS_BY_ID: dict[str, PresetSummary] = {preset.id: preset for preset in PRESETS_LIST}


SAMPLE_NFSE_XML: str = """<?xml version="1.0" encoding="UTF-8"?>
<NFSe xmlns="http://www.sped.fazenda.gov.br/nfse" versao="1.01">
  <infNFSe Id="NFS35503082212345678000199000000000048226074198234561">
    <xLocEmi>Sao Paulo</xLocEmi>
    <xLocPrestacao>Sao Paulo</xLocPrestacao>
    <nNFSe>20260000482</nNFSe>
    <cLocIncid>3550308</cLocIncid>
    <xLocIncid>Sao Paulo - SP</xLocIncid>
    <xTribNac>1.05 - Licenciamento ou cessao de direito de uso de programas de computacao</xTribNac>
    <xNBS>115021000 - Licenciamento de software como servico (SaaS)</xNBS>
    <verAplic>SefinNacional_RTC_1.2.0</verAplic>
    <ambGer>1</ambGer>
    <tpEmis>1</tpEmis>
    <procEmi>1</procEmi>
    <cStat>100</cStat>
    <dhProc>2026-07-15T10:32:18-03:00</dhProc>
    <nDFSe>482</nDFSe>
    <emit>
      <CNPJ>12345678000199</CNPJ>
      <IM>48291032</IM>
      <xNome>AURORA CLOUD ANALYTICS TECNOLOGIA LTDA</xNome>
      <xFant>AURORA ANALYTICS</xFant>
      <enderNac>
        <xLgr>Av. Brigadeiro Faria Lima</xLgr>
        <nro>3477</nro>
        <xCpl>Conj. 142 - Torre Sul</xCpl>
        <xBairro>Itaim Bibi</xBairro>
        <cMun>3550308</cMun>
        <UF>SP</UF>
        <CEP>04538133</CEP>
      </enderNac>
      <fone>1130405500</fone>
      <email>fiscal@auroraanalytics.com.br</email>
    </emit>
    <valores>
      <vCalcDR>0.00</vCalcDR>
      <vBC>18500.00</vBC>
      <pAliqAplic>2.00</pAliqAplic>
      <vISSQN>370.00</vISSQN>
      <vTotalRet>0.00</vTotalRet>
      <vLiq>18500.00</vLiq>
    </valores>
    <IBSCBS>
      <CST>000</CST>
      <cClassTrib>000001</cClassTrib>
      <gIBSCBS>
        <vBC>18500.00</vBC>
        <gIBSUF>
          <pIBSUF>10.70</pIBSUF>
          <vIBSUF>1979.50</vIBSUF>
        </gIBSUF>
        <gIBSMun>
          <pIBSMun>7.00</pIBSMun>
          <vIBSMun>1295.00</vIBSMun>
        </gIBSMun>
        <gCBS>
          <pCBS>8.80</pCBS>
          <vCBS>1628.00</vCBS>
        </gCBS>
      </gIBSCBS>
    </IBSCBS>
    <DPS versao="1.01">
      <infDPS Id="DPS355030821234567800019900001000000000000482">
        <tpAmb>1</tpAmb>
        <dhEmi>2026-07-15T10:30:00-03:00</dhEmi>
        <serie>1</serie>
        <nDPS>482</nDPS>
        <dCompet>2026-07-01</dCompet>
        <toma>
          <CNPJ>98765432000155</CNPJ>
          <xNome>HORIZONTE INDUSTRIA E COMERCIO DE ALIMENTOS S/A</xNome>
          <end>
            <endNac>
              <cMun>3550308</cMun>
              <CEP>01310200</CEP>
            </endNac>
            <xLgr>Av. Paulista</xLgr>
            <nro>1578</nro>
            <xBairro>Bela Vista</xBairro>
            <UF>SP</UF>
          </end>
          <email>contabilidade@horizontealimentos.com.br</email>
        </toma>
        <serv>
          <cServ>
            <cTribNac>010501</cTribNac>
            <cNBS>115021000</cNBS>
            <xDescServ>Assinatura mensal da plataforma SaaS de BI Tributario (competencia 07/2026), com modulo de conciliacao CBS/IBS conforme LC 214/2025 e NT 2026.005.</xDescServ>
          </cServ>
        </serv>
        <valores>
          <vServPrest>
            <vServ>18500.00</vServ>
          </vServPrest>
        </valores>
      </infDPS>
    </DPS>
  </infNFSe>
</NFSe>
"""
