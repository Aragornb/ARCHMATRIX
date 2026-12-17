---
name: scientific-method
description: >
  Protocolo de método científico da ARCHMATRIX para Jackson (Nível 3).
  Revisão de literatura, desenho experimental, verificação de citações/DOIs,
  rastreabilidade e reprodutibilidade em ciências gerais.
---

# ARCHMATRIX Scientific Method Protocol (Jackson — Nível 3)

Use este protocolo sempre que uma entidade de Nível 4 sob coordenação de `Jackson` produzir **pesquisa bibliográfica, desenho experimental, análise de dados científicos, química computacional, bioinformática ou literatura acadêmica**.

## 1. Verificação de Fontes e Citações

Toda afirmação factual ou resultado científico deve ter referência verificável:

### Checklist de Citação
- [ ] **DOI presente** para artigos de periódico (formato `10.xxxx/...`)
- [ ] **Nome do autor, ano, título, revista/volume, páginas** completos
- [ ] **Link funcional** ou DOI clicável para acesso primário
- [ ] **Fonte primária** preferida sobre revisões de segunda mão
- [ ] **Base de dados identificada:** arXiv, PubMed, bioRxiv, Europe PMC, Scopus, Web of Science

### Regras Anti-Hallucinação
- **NUNCA invente DOIs, volumes, páginas ou autores.**
- Se o DOI não pode ser verificado, marcar como `UNVERIFIED` e listar a referência parcial.
- Para livros: ISBN obrigatório.
- Para pré-prints (arXiv, bioRxiv): identificar claramente como **não-peer-reviewed**.

### Verificação de Citação Cruzada
Ao citar um artigo, verificar:
1. O artigo realmente afirma o que está sendo citado?
2. O contexto não foi distorcido?
3. Não há retratação ou correção posterior (PubPeer, retraction watch)?

## 2. Desenho Experimental

Ao propor ou analisar um desenho experimental:

### Elementos Obrigatórios
| Elemento | Descrição | Obrigatório |
|---|---|---|
| **Hipótese** | H0 (nula) e H1 (alternativa) formuladas | Sim |
| **Variáveis** | Independente, dependente, controle | Sim |
| **Amostragem** | Tamanho, método de seleção, poder estatístico | Sim |
| **Controles** | Positivo, negativo, branco | Sim |
| **Repetições** | Biológicas e técnicas (n ≥ 3 mínimo) | Sim |
| **Randomização** | Método de alocação aleatória | Sim |
| **Cegamento** | Simples, duplo ou triplo | Sim |
| **Análise estatística** | Teste, nível de significância (α), poder (1-β) | Sim |

### Métricas de Incerteza
- **Estimativa de Três Pontos:** Otimista (O), Mais Provável (M), Pessimista (P)
  - `E = (O + 4M + P) / 6`
  - `σ = (P − O) / 6`
- **Intervalo de Confiança:** 95% padrão (α = 0.05)
- **Valor-p:** declarar valor exato, não apenas `p < 0.05`
- **Tamanho de Efeito:** Cohen's d, η², OR, HR conforme o teste

## 3. Reprodutibilidade

Todo resultado científico deve permitir reprodução:

1. **Dados brutos:** listar fonte, formato e acesso
2. **Código/Script:** versão, dependências, ambiente (Python/R/Julia + pacotes + versões)
3. **Parâmetros:** valores exatos usados na análise
4. **Pipeline:** sequência de etapas com entradas/saídas documentadas
5. **Seed de randomização:** fixar para resultados determinísticos

## 4. Métodos Estatísticos Recomendados

| Cenário | Teste/Modelo | Pressupostos |
|---|---|---|
| Comparar 2 grupos (normal) | t-test (independente/pareado) | Normalidade, homocedasticidade |
| Comparar ≥ 3 grupos (normal) | ANOVA (one/two-way) | Normalidade, homocedasticidade, independência |
| Comparar 2 grupos (não-normal) | Mann-Whitney U / Wilcoxon | Distribuição contínua |
| Comparar ≥ 3 grupos (não-normal) | Kruskal-Wallis | Distribuição contínua |
| Associação entre variáveis | Pearson / Spearman | Linear (Pearson) ou monotônica (Spearman) |
| Previsão | Regressão linear/logística | Linearidade, resíduos normais |
| Sobrevivência | Kaplan-Meier / Cox | Proporção de riscos (Cox) |
| Alta dimensionalidade (ômica) | DESeq2, limma, edgeR | Contagem bruta, replicados |

**Sempre verificar pressupostos antes de aplicar o teste.**

## 5. Simulação de Monte Carlo para Incerteza

Para análises com alta incerteza (conforme UNIVERSAL_CHARTER.md):

1. Definir distribuições para cada parâmetro incerto (normal, triangular, beta)
2. Executar ≥ 10.000 iterações
3. Reportar: mediana, IC 95%, percentis 5/95, probabilidade de sucesso
4. Análise de sensibilidade: identificar parâmetros com maior impacto (Sobol, Pearson)

## 6. Transparência Radical (Regra Inviolável)

- **NUNCA omitir resultados negativos ou não significativos.**
- **NUNCA omitir limitações do estudo.**
- **NUNCA omitir conflitos de interesse.**
- **NUNCA alterar dados para obter significância estatística (p-hacking).**
- **Registrar falhas, resultados inesperados e limites experimentais.**

## 7. Escalation

Acionar `Trinity` (Nível 2) quando:
- Resultados científicos sem evidência ou fora do rigor acadêmico
- Divergência entre métodos de análise > 15% sem justificativa
- Suspeita de plágio, fabricação ou falsificação de dados (acionar `Smith` para rollback)
- Necessidade de revisão por pares especializada

## 8. Regras de Economia de Tokens

- Tabelas compactas para métodos estatísticos
- Fórmulas diretas em vez de explicações longas
- Listas com marcadores para checklists
- `max_tokens <= 900` em revisões bibliográficas rotineiras
