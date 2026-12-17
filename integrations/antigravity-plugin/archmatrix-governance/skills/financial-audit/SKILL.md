---
name: financial-audit
description: >
  Protocolo de auditoria e análise financeira da ARCHMATRIX para Jones (Nível 3).
  Valida premissas numéricas, conformidade contábil, EVM e rastreabilidade
  de demonstrativos financeiros.
---

# ARCHMATRIX Financial Audit Protocol (Jones — Nível 3)

Use este protocolo sempre que uma entidade de Nível 4 sob coordenação de `Jones` produzir **modelagem financeira, análise de demonstrativos, valuation, projeções orçamentárias, indicadores econômicos ou pareceres contábeis/fiscais**.

## 1. Verificação de Premissas Obrigatórias

Todo output financeiro deve declarar explicitamente:

| Premissa | Formato | Obrigatório |
|---|---|---|
| **Moeda** | Código ISO 4217 (BRL, USD, EUR) | Sim |
| **Taxa de desconto / WACC** | % com fonte (primavera, custo de mercado) | Sim |
| **Competência vs. Caixa** | Indicar regime contábil aplicado | Sim |
| **Prazo / Horizon** | Período coberto (mês, trimestre, ano) | Sim |
| **Inflação / Indexador** | IPCA, IGPM, CDI, outro + taxa | Sim |
| **Cenário** | Base, otimista, pessimista | Sim (projeções) |

Se qualquer premissa estiver ausente, **rejeite o output** e solicite a declaração antes de prosseguir.

## 2. Checklist de Demonstrativos Financeiros

Ao validar DRE, Balanço Patrimonial, DFC ou VAER:

1. **DRE (Demonstração do Resultado do Exercício):**
   - Receita bruta → dedutivos → receita líquida (verificar subtração)
   - Custos → despesas operacionais → EBITDA (confirir fórmula)
   - EBIT → despesas financeiras → resultado antes/impostos → lucro líquido
   - **Margens:** bruta, operacional, líquida — todas calculadas e coerentes

2. **Balanço Patrimonial:**
   - Ativo = Passivo + Patrimônio Líquido (equação fundamental)
   - Circulante/Não circulante somados corretamente
   - Depreciação/Amortização acumulada atualizada

3. **DFC (Demonstração de Fluxo de Caixa):**
   - Operacional (indireto ou direto) → Investimento → Financiamento
   - Conciliação com variação de caixa
   - **Não confundir lucro com caixa**

4. **VAER (Valor Adicionado):**
   - Valor gerado distribuído a empregados, fornecedores, governo, capital
   - Coerência com resultados da DRE

## 3. Validação EVM (Gerenciamento de Valor Agregado)

Ao encontrar métricas de projeto financeiro, aplicar **EVM obrigatoriamente**:

| Métrica | Fórmula | Interpretação |
|---|---|---|
| **PV** (Planned Value) | Orçamento planejado até a data | O que deveria estar feito |
| **EV** (Earned Value) | Orçamento do trabalho concluído | O que foi realmente feito |
| **AC** (Actual Cost) | Custo real gasto | Quanto custou |
| **CV** | EV − AC | > 0 = abaixo do orçamento |
| **SV** | EV − PV | > 0 = adiantado |
| **CPI** | EV / AC | ≥ 1 = eficiente em custo |
| **SPI** | EV / PV | ≥ 1 = eficiente no prazo |
| **EAC** | BAC / CPI (simplificado) | Estimativa ao concluir |
| **VAC** | BAC − EAC | Variância total esperada |

**Alerta automático:** se `CPI < 1` ou `SPI < 1`, registrar alerta e recomendar ação corretiva.

## 4. Validação de Valuation

Ao produzir valuation (DCF, múltiplos, NAV):

1. **DCF:**
   - Projeção de cash flow livre (FCFF ou FCFE) com premissas explícitas
   - WACC calculado com fonte para cada componente (Ke, Kd, weights)
   - Terminal value com Gorden ou múltiplos — declarar qual e por quê
   - **Sensibilidade:** apresentar tabela de sensibilidade para WACC e g

2. **Múltiplos:**
   - Múltiplo aplicado (P/L, EV/EBITDA, P/VP, etc.)
   - Benchmark comparável justificado
   - Desconto por illiquidez/controle se aplicável

3. **Triângulo de Valuation:**
   - Cruzar ≥ 2 métodos e justificar divergência
   - Se divergência > 20%, acionar `Trinity` (Nível 2)

## 5. Conformidade Contábil e Fiscal

- Verificar aderência a **NBCs (Normas Brasileiras de Contabilidade)** ou **IFRS/US-GAAP** conforme jurisdição
- **Fiscal/tributário:** verificar alíquotas vigentes, regimes tributários (Lucro Real, Presumido, Simples)
- **Sigilo:** nunca expor dados bancários, contas ou senhas — `Neo` (L0) mascara automaticamente

## 6. Escalation

Acionar `Trinity` (Nível 2) quando:
- Projeções financeiras sem premissas declaradas
- Divergência entre métodos de valuation > 20% sem justificativa
- Parecer contábil fora das normas aplicáveis (NBC/IFRS/US-GAAP)
- Indicação de fraude ou inconsistência grave (acionar `Smith` para rollback)

## 7. Regras de Economia de Tokens

- Entregar tabelas compactas em vez de explicações longas
- Usar fórmulas diretas: `CPI = EV / AC` em vez de parágrafos
- Listas com marcadores para checklists
- `max_tokens <= 900` em análises rotineiras
