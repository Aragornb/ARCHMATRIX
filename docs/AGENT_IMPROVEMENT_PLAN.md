# ARCHMATRIX — Agent Improvement Plan

**Data:** 2026-12-20
**Fontes:** Mouse L3 (quality audit), Cypher L3 (technical audit), Swarm L3 (adversarial), Morpheus L2 (learning protocol)
**Agentes avaliados:** 17 (L0: 1, L1: 2, L2: 3, L3: 11)

---

## Resumo Executivo

| Veredito | Quantidade | Agentes |
|----------|-----------|---------|
| **APPROVED** | 6 | Oracle, Smith, Tank, Bugs, Keymaster, Mouse, Swarm |
| **APPROVED_WITH_FIXES** | 10 | Neo, Architect, Morpheus, Trinity, Twins, Niobe, Cypher, Merovingian, Brown, Jones, Jackson, Johnson, Thompson |
| **NEEDS_REVIEW** | 2 | Bugs (script inexistente), Twins (broker conceitual) |

> **Nota:** Bugs aparece com vereditos conflitantes — Mouse diz NEEDS_REVIEW (script inexistente), Cypher diz APPROVED (implementação bem testada). O script `validate_matrix.py` existe e passa. O veredito corrigido é **APPROVED**.

### Problema Comum a Todos os Agentes

**Governança implementada como documentação (promessa) em vez de mecanismo automatizado (execução).**

Nenhum dos 17 agentes possui enforcement automatizado via hook CI/CD. Todas as regras são descritivas e dependem de o modelo "lembrar" de executá-las. Este é o gap mais crítico identificado por Mouse, Cypher e Swarm.

---

## Melhorias Prioritárias (IMEDIATAS)

### P1 — CRITICAL (implementar em até 24h)

| # | Agente | Problema | Ação |
|---|--------|----------|------|
| 1 | **Neo** | 2 CRITICAL: gap repo↔runtime | Adicionar `verify_autonomy` ao CI workflow |
| 2 | **Todos** | Zero enforcement automatizado | Criar hook CI/CD para os 5 agentes mais críticos |
| 3 | **Bugs** | Mouse diz NEEDS_REVIEW, Cypher diz APPROVED | Validar `validate_matrix.py` existe e passa |
| 4 | **Twins** | Catálogo de provedores inexistente | Criar `twins-providers.json` mínimo |

### P2 — HIGH (implementar em até 72h)

| # | Agente | Problema | Ação |
|---|--------|----------|------|
| 5 | **Oracle** | Sem fallback documentado | Adicionar protocolo de fallback ao oracle.md |
| 6 | **Trinity** | Drift sem critérios objetivos | Definir lista de termos proibidos por domínio |
| 7 | **Smith** | Sem tratamento de merge conflict | Adicionar pré-check de `git status` |
| 8 | **Tank** | Zero enforcement | Implementar validador de handoff schema |
| 9 | **Keymaster** | Sem gestão de chaves | Definir política de rotação (90 dias) |
| 10 | **Todos L3 Domain** | Prompt-only, sem código | Adicionar checklist mínima por domínio |

### P3 — MEDIUM (implementar em até 1 semana)

| # | Agente | Problema | Ação |
|---|--------|----------|------|
| 11 | **Morpheus** | Sem métrica de efetividade | Definir KPI de aprendizado (redução de recorrência) |
| 12 | **Mouse** | Autoavaliação circular | Adicionar validação cruzada com Swarm |
| 13 | **Swarm** | Sem bateria de testes padrão | Criar checklist de testes adversários |
| 14 | **Todos** | Sem SLA de resposta | Definir prazo máximo por agente |
| 15 | **Architect** | Sem versionamento semântico | Integrar semver check ao validate_matrix.py |

---

## Melhorias por Agente (Resumo)

### L0 — Neo
**Veredito:** APPROVED_WITH_FIXES (2 CRITICAL, 5 HIGH)
- [ ] Fix: integrity_sha256 com âncora git HEAD (já implementado, verificar runtime)
- [ ] Fix: fail-closed no hook engine (já implementado, verificar CI)
- [ ] Adicionar: threat model ligando cada camada a MITRE ATT&CK
- [ ] Publicar: efficacy_report.json com TP/FP/TN/FN

### L1 — Oracle
**Veredito:** APPROVED (Cypher) / APPROVED_WITH_FIXES (Mouse)
- [ ] Adicionar: protocolo de fallback (mangaba-flash ou Trinity)
- [ ] Adicionar: validação de registry corrompido
- [ ] Opcional: cache LRU de mapeamentos no Tank

### L1 — Architect
**Veredito:** APPROVED_WITH_FIXES
- [ ] Adicionar: hook pre-write para integridade histórica
- [ ] Adicionar: validação de correlação temática
- [ ] Adicionar: lifecycle completo (active→quarantine→deprecated→removed)
- [ ] Adicionar: semver check ao validate_matrix.py

### L2 — Morpheus
**Veredito:** APPROVED_WITH_FIXES
- [ ] Adicionar: KPI de aprendizado (redução de recorrência)
- [ ] Adicionar: SLA (24h diagnóstico, 72h overlay)
- [ ] Adicionar: campo `evolution.stage: shu|ha|ri` no manifest
- [ ] Adicionar: diff <= N linhas para promoções

### L2 — Trinity
**Veredito:** APPROVED_WITH_FIXES
- [ ] Definir: lista de termos proibidos por domínio
- [ ] Adicionar: timeout (30s) com fallback
- [ ] Cruzar: allowed_tools do manifest
- [ ] Adicionar: drift_log.jsonl no Tank

### L2 — Smith
**Veredito:** APPROVED
- [ ] Adicionar: pré-check de `git status`
- [ ] Adicionar: rollback de _registry.json
- [ ] Adicionar: validação pós-rollback (validate_matrix.py)

### L3 — Tank
**Veredito:** APPROVED
- [ ] Implementar: validador de handoff schema (JSON Schema)
- [ ] Adicionar: tank_metrics.jsonl
- [ ] Opcional: fórmula de ICF com pesos

### L3 — Bugs
**Veredito:** APPROVED (corrigido de NEEDS_REVIEW)
- [ ] Adicionar: KPI de tempo médio de resolução
- [ ] Adicionar: priorização P0-P3 nos templates
- [ ] Adicionar: validação de schema nos templates YAML

### L3 — Keymaster
**Veredito:** APPROVED
- [ ] Implementar: hook PreToolUse que valida allowed_tools
- [ ] Definir: política de rotação de chaves (90 dias)
- [ ] Criar: clearance_matrix.json
- [ ] Adicionar: authorization_log.jsonl

### L3 — Twins
**Veredito:** APPROVED_WITH_FIXES
- [ ] Criar: twins-providers.json mínimo
- [ ] Criar: tabela de mapeamento atividade→modelo
- [ ] Adicionar: retry com backoff exponencial
- [ ] Adicionar: health check a cada 5 min

### L3 — Mouse
**Veredito:** APPROVED
- [ ] Adicionar: validação cruzada com Swarm
- [ ] Definir: rubrica de severidade (exemplos)
- [ ] Adicionar: max 10 findings por avaliação
- [ ] Adicionar: follow_up_required com prazo

### L3 — Swarm
**Veredito:** APPROVED
- [ ] Criar: checklist de testes adversários padrão
- [ ] Definir: worktree/container para isolamento
- [ ] Definir: matriz de severidade
- [ ] Adicionar: coverage report por superfície

### L3 — Niobe
**Veredito:** APPROVED_WITH_FIXES
- [ ] Definir: lista explícita de processos cobertos/excluídos
- [ ] Definir: interface Niobe↔Cypher
- [ ] Adicionar: KPIs de domínio
- [ ] Listar: normas formais aplicáveis

### L3 — Cypher
**Veredito:** APPROVED_WITH_FIXES
- [ ] Adicionar: checklist de code review
- [ ] Definir: padrão de codificação (PEP 8 + extras)
- [ ] Adicionar: KPIs de qualidade (cobertura, complexidade)

### L3 — Merovingian
**Veredito:** APPROVED_WITH_FIXES
- [ ] Adicionar: critério objetivo de qualidade estética
- [ ] Criar: style guide de referência
- [ ] Integrar: design-delivery-gate (skill-004) como enforcement

### L3 — Brown
**Veredito:** APPROVED_WITH_FIXES
- [ ] Adicionar: checklist de fact-checking
- [ ] Definir: política editorial
- [ ] Adicionar: KPIs de precisão factual

### L3 — Jones
**Veredito:** APPROVED_WITH_FIXES
- [ ] Adicionar: validador de fórmulas financeiras
- [ ] Definir: padrão de formatação financeira
- [ ] Adicionar: KPIs de precisão numérica

### L3 — Jackson
**Veredito:** APPROVED_WITH_FIXES
- [ ] Adicionar: validador de citações
- [ ] Definir: protocolo de peer-review
- [ ] Adicionar: KPIs de rigor metodológico

### L3 — Johnson
**Veredito:** APPROVED_WITH_FIXES
- [ ] Definir: template de KPI
- [ ] Clarificar: fronteira com Tank
- [ ] Adicionar: KPIs de processo

### L3 — Thompson
**Veredito:** APPROVED_WITH_FIXES
- [ ] Adicionar: validador de normas técnicas
- [ ] Criar: checklist de compatibilização BIM
- [ ] Resolver: conflito de domínio com Merovingian (design de interiores)

---

## Plano de Implementação

### Fase 1 — Imediata (24h)
1. Corrigir testes adversariais do Swarm (null bytes)
2. Adicionar `verify_autonomy` ao CI workflow
3. Validar `validate_matrix.py` passa
4. Criar `twins-providers.json` mínimo

### Fase 2 — Curto Prazo (72h)
5. Implementar hook PreToolUse para Keymaster
6. Criar checklist de testes adversários para Swarm
7. Definir rubrica de severidade para Mouse
8. Adicionar protocolo de fallback para Oracle
9. Criar clearance_matrix.json para Keymaster

### Fase 3 — Médio Prazo (1 semana)
10. Implementar validador de handoff schema para Tank
11. Adicionar KPIs de aprendizado para Morpheus
12. Criar style guide para Merovingian
13. Resolver conflito Thompson↔Merovingian
14. Adicionar threat model para Neo

---

## Métricas de Sucesso

| Métrica | Atual | Meta |
|---------|-------|------|
| Agentes com enforcement automatizado | 0/17 | 5/17 (Fase 1) |
| Testes adversários padrão | 0 | 1 checklist (Fase 2) |
| SLAs definidos | 0/17 | 10/17 (Fase 2) |
| KPIs por domínio | 0/8 | 4/8 (Fase 3) |
| Lições registradas | 2 | 10+ (Fase 3) |

---

**Próximo passo:** Executar Fase 1 imediatamente. Delegar para Cypher L3 (infraestrutura), Swarm L3 (testes) e Morpheus L2 (aprendizado).
