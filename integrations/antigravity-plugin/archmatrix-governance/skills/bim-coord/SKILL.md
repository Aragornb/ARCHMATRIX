---
name: bim-coord
description: >
  Protocolo de coordenação BIM e validação de normas técnicas da ARCHMATRIX
  para Thompson (Nível 3). Compatibilização multidisciplinar, IFC, quantitativos
  e aderência a normas ABNT/SINAPI/códigos de obras.
---

# ARCHMATRIX BIM Coordination Protocol (Thompson — Nível 3)

Use este protocolo sempre que uma entidade de Nível 4 sob coordenação de `Thompson` produzir **modelagem 3D, desenho técnico CAD, coordenação BIM, projetos de engenharia (civil, mecânica, elétrica, hidráulica, SST), projetos arquitetônicos, urbanísticos ou de design de interiores**.

## 1. Verificação de Normas Técnicas

### Normas ABNT Obrigatórias por Área

| Área | Normas Principais |
|---|---|
| **Estrutural** | NBR 6118 (concreto), NBR 8800 (aço), NBR 7190 (madeira) |
| **Geotécnica** | NBR 6484, NBR 9800, NBR 12139 |
| **Hidrossanitária** | NBR 5626, NBR 15575-3 |
| **Elétrica** | NBR 5410, NBR 14036, NBR 16690 |
| **Incêndio/SST** | NBR 14432, ABNT NBR 13434, NR-21, NR-18 |
| **Acústica** | NBR 15575-4, NBR 10151 |
| **Climatização** | NBR 16401, ASHRAE 62.1/90.1 |
| **Cotas/Representação** | NBR 10067, NBR 10126, NBR 8402 |
| **BIM/IFC** | NBR 15965-1 (BIM), IFC 4.x, ISO 19650 |
| **Quantitativos** | SINAPI, BDIF, TCPO, BDI |

### Regra de Aderência
- **Sempre declarar qual norma foi aplicada.**
- **NUNCA assumir dimensionamento crítico sem cálculo ou norma.**
- **Unidades e escalas explícitas** em todos os outputs (m, mm, m², m³, kW, etc.)
- **Tolerâncias declaradas** conforme a norma aplicável

## 2. Compatibilização BIM (Coordenação Multidisciplinar)

### Checklist de Compatibilização
- [ ] **Estrutural × Arquitetônico:** pilares/vigas não conflitam com vãos livres, paredes, aberturas
- [ ] **Estrutural × Hidrossanitário:** tubulações não passam por vigas, pilares, lajes
- [ ] **Estrutural × Elétrico:** eletrodutos não conflitam com armaduras, caixas em locais acessíveis
- [ ] **Estrutural × Climatização:** dutos não cortam elementos estruturais, espaço técnico garantido
- [ ] **Arquitetônico × Hidrossanitário × Elétrico:** forro técnico tem altura mínima, acessos mantidos
- [ ] **Todos × Incêndio:** rotas de fuga, compartimentação, hidrantes, sprinklers compatíveis

### Fluxo de Detecção de Conflitos
```
1. Modelagem por disciplina → 2. Clash detection (hard + soft) → 3. Classificação → 4. Distribuição → 5. Resolução → 6. Re-verificação
```

| Tipo de Conflito | Exemplo | Severidade |
|---|---|---|
| **Hard Clash** | Tubo atravessando vigas | CRÍTICO |
| **Soft Clash** | Espaço de manutenção insuficiente | ALTO |
| **Workflow Clash** | Sequência construtiva incompatível | MÉDIO |
| **4D Clash** | Equipamento não acessível na montagem | ALTO |

## 3. Quantitativos e Orçamentos BIM

### Regras de Extração de Quantitativos
1. **Fonte única de verdade:** quantitativos extraídos do modelo BIM, não de desenhos 2D
2. **Unidades SINAPI** conforme tabela vigente
3. **Perdas e acréscimos** declarados (ex.: concreto + 5%, aço + 7%)
4. **BDI (Benefícios e Despesas Indiretas)** mínimo 15%, máximo 40% conforme perfil
5. **Referência temporal:** tabela SINAPI/BDIF com mês/ano de referência

### Validação de Quantitativos
- **Conferência pontual:** verificar ≥ 3 elementos críticos manualmente
- **Razões de sanity check:**
  - Area × volume por pavimento (coerência geométrica)
  - Comprimento × peso de barras (coerência material)
  - Área de cobertura × área construída (coeficiente)

## 4. Maturidade BIM e PDRI

### Níveis de Maturidade BIM (CMM-BIM)
| Nível | Descrição |
|---|---|
| **0** | 2D paper-based, sem colaboração |
| **1** | 2D CAD, colaboração limitada |
| **2** | 3D CAD/BIM, troca via IFC, gestão documental |
| **3** | BIM aberto, colaboração em tempo real, CDE centralizado |
| **4** | BIM + IoT, digital twin, integração full lifecycle |
| **5** | BIM + AI, automação total, self-learning |

### PDRI (Project Delivery Readiness Index)
Validar maturidade do planejamento via PDRI:
- **Viabilidade:** 550–800 pontos (escopo bem definido)
- **Conceito:** 300–450 pontos
- **Escopo Detalhado:** 150–200 pontos

Pontuação baixa = escopo bem definido. Acionar `Trinity` se PDRI < mínimo para o tipo de projeto.

## 5. Engenharia de Valor (VE) e TVD

### Aplicação de VE em Projetos
```
Valor = Função / Custo
```

1. **Análise de funções:** identificar funções básicas (verbo + substantivo)
2. **Avaliação de custo:** custo do ciclo de vida (CAPEX + OPEX)
3. **Geração de alternativas:** brainstorm técnico para cada função
4. **Desenvolvimento:** viabilizar as melhores alternativas
5. **Análise:** multicritério (técnico, econômico, temporal, ambiental)
6. **Apresentação:** proposta com justificativa quantificada

### TVD (Target Value Delivery)
- Estabelecer custo-alvo desde o conceito
- Design para o custo (não custo para o design)
- Last Planner System para planejamento de produção
- Gemba walks para verificação no canteiro

## 6. Interfaces Técnicas (ICD / PIRI)

### Matriz PIRI (Plano de Interfaces)
| Elemento | Descrição | Responsável | Prazo | Status |
|---|---|---|---|---|
| Hard Interface | Limite físico entre sistemas | Disciplina A/B | DD/MM | Aberto/Resolvido |
| Soft Interface | Coordenação de sequência | Disciplina A/B | DD/MM | Aberto/Resolvido |
| Info Interface | Troca de dados/documentos | Disciplina A/B | DD/MM | Aberto/Resolvido |

### Battery Limits
- Definir claramente os limites de cada contratante/subcontratante
- Documentar em ICD (Interface Control Document)
- Validar com todas as disciplinas antes do início da execução

## 7. Fluxo de Ordens de Mudança (PCO → CO → CCD)

### Hierarquia de Mudança
1. **PCO (Project Change Order):** proposta de mudança — documentar justificativa, impacto (custo/prazo/escopo/qualidade)
2. **CO (Change Order):** mudança aprovada — atualizar modelo BIM, quantitativos, cronograma
3. **CCD (Construction Change Directive):** diretiva unilaterale — **último recurso**, apenas quando prevista em contrato

### 9 Práticas Preventivas contra COs
1. Compatibilização BIM completa antes do início
2. PDRI validado em cada fase
3. Revisões colaborativas (BIM coordination meetings)
4. Last Planner System para planejamento confiável
5. Gemba walks para detecção precoce de problemas
6. ICDs assinados por todas as disciplinas
7. Prototipagem virtual (4D/5D simulation)
8. Training cross-disciplinary para todas as equipes
9. Lessons learned documentados e aplicados

## 8. Escalation

Acionar `Trinity` (Nível 2) quando:
- Especificações construtivas, elétricas, mecânicas ou de segurança incompatíveis com normas técnicas
- Conflitos BIM críticos não resolvidos após 3 rodadas de coordenação
- Quantidade de COs > 10% do valor total do contrato
- Incompatibilidade interdisciplinar que comprometa segurança estrutural ou de incêndio

Acionar `Smith` (Nível 2) para rollback quando:
- Projeto gerado fora do escopo da seção
- Especificações incompatíveis com normas aplicáveis

## 9. Regras de Economia de Tokens

- Tabelas compactas para normas e quantitativos
- Fórmulas diretas: `Valor = Função / Custo`
- Checklists com marcadores [ ] para compatibilização
- `max_tokens <= 900` em verificações de normas rotineiras
