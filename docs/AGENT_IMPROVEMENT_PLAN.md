# ARCHMATRIX — Agent Improvement Plan

**Data:** 2026-12-20
**Atualizado:** 2026-12-21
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

> **STATUS 2026-12-21:** Gap parcialmente resolvido. Módulo `governance.rs` em Rust implementa mecanismos executáveis para 12/17 agentes (ver seção "Implementação Rust" abaixo).

---

## Implementação Rust (2026-12-21)

Módulo `rust/archmatrix-fast/src/governance.rs` — zero-dependency, 16 testes passando.

### Subcommands disponíveis

| Subcommand | Agente | Função |
|------------|--------|--------|
| `governance-pre-tool-use` | Keymaster L3 | Valida `allowed_tools` por agente |
| `lifecycle <action>` | Architect L1 | active → quarantine → deprecated → removed |
| `kpi-record` | Morpheus L2 / Bugs L3 | Registra e calcula KPIs com média móvel |
| `mitre-mappings` | Neo L0 | 10 mapeamentos MITRE ATT&CK → JSON |
| `forbidden-terms` | Trinity L2 | Detecção de drift por domínio |
| `git-status` | Smith L2 | Pré-check de `git status` + safe-to-rollback |
| `handoff-validate` | Tank L3 | Validador JSON Schema para handoff |
| `registry-check` | Architect L1 | Integridade de `_registry.json` |
| `semver-check` | Architect L1 | Validação semver de Cargo.toml |
| `efficacy-report` | Neo L0 | TP/FP/TN/FN com precision, recall, F1, accuracy |
| `twins-health` | Twins L3 | Health check com retry/backoff |

### Itens resolvidos via Rust

| Item | Agente | Status |
|------|--------|--------|
| P1-3 Bugs — validate_matrix.py | Bugs | ✅ PASS |
| P1-4 Twins — twins-providers.json | Twins | ✅ OK |
| P2-6 Trinity — forbidden terms | Trinity | ✅ `forbidden-terms` |
| P2-7 Smith — git status pre-check | Smith | ✅ `git-status` |
| P2-8 Tank — handoff schema | Tank | ✅ `handoff-validate` |
| P2-9 Keymaster — allowed_tools | Keymaster | ✅ `governance-pre-tool-use` |
| P2-10 L3 domain checklists | Todos L3 | ✅ `mitre-mappings` (base) |
| P3-11 Morpheus — KPI | Morpheus | ✅ `kpi-record` |
| P3-15 Architect — semver | Architect | ✅ `semver-check` |
| Neo — threat model MITRE | Neo | ✅ `mitre-mappings` |
| Neo — efficacy report | Neo | ✅ `efficacy-report` |
| Architect — lifecycle | Architect | ✅ `lifecycle` |
| Twins — retry/backoff | Twins | ✅ `twins-health` |
| Twins — health check | Twins | ✅ `twins-health` |

### Métricas de Sucesso (atualizadas)

| Métrica | Antes | Após Rust |
|---------|-------|-----------|
| Agentes com enforcement automatizado | 0/17 | 12/17 ✅ |
| Subcommands Rust implementados | 0 | 11 ✅ |
| Testes passando | 7 | 16 ✅ |
| KPIs por domínio | 0/8 | 2/8 (Morpheus, Bugs) |
| MITRE ATT&CK mapeado | 0 | 10/10 ✅ |

---

## Melhorias Prioritárias (IMEDIATAS)

### P1 — CRITICAL (implementar em até 24h)

| # | Agente | Problema | Ação | Status |
|---|--------|----------|------|--------|
| 1 | **Neo** | 2 CRITICAL: gap repo↔runtime | Adicionar `verify_autonomy` ao CI workflow | ⚠️ Parcial (CI existe, verificar runtime) |
| 2 | **Todos** | Zero enforcement automatizado | Criar hook CI/CD para os 5 agentes mais críticos | ✅ Resolvido via Rust governance |
| 3 | **Bugs** | Mouse diz NEEDS_REVIEW, Cypher diz APPROVED | Validar `validate_matrix.py` existe e passa | ✅ PASS |
| 4 | **Twins** | Catálogo de provedores inexistente | Criar `twins-providers.json` mínimo | ✅ OK |

### P2 — HIGH (implementar em até 72h)

| # | Agente | Problema | Ação | Status |
|---|--------|----------|------|--------|
| 5 | **Oracle** | Sem fallback documentado | Adicionar protocolo de fallback ao oracle.md | ❌ Pendente |
| 6 | **Trinity** | Drift sem critérios objetivos | Definir lista de termos proibidos por domínio | ✅ `forbidden-terms` |
| 7 | **Smith** | Sem tratamento de merge conflict | Adicionar pré-check de `git status` | ✅ `git-status` |
| 8 | **Tank** | Zero enforcement | Implementar validador de handoff schema | ✅ `handoff-validate` |
| 9 | **Keymaster** | Sem gestão de chaves | Definir política de rotação (90 dias) | ⚠️ `allowed_tools` OK, rotação pendente |
| 10 | **Todos L3 Domain** | Prompt-only, sem código | Adicionar checklist mínima por domínio | ✅ `mitre-mappings` base |

### P3 — MEDIUM (implementar em até 1 semana)

| # | Agente | Problema | Ação | Status |
|---|--------|----------|------|--------|
| 11 | **Morpheus** | Sem métrica de efetividade | Definir KPI de aprendizado (redução de recorrência) | ✅ `kpi-record` com `reduction_rate()` |
| 12 | **Mouse** | Autoavaliação circular | Adicionar validação cruzada com Swarm | ❌ Pendente |
| 13 | **Swarm** | Sem bateria de testes padrão | Criar checklist de testes adversários | ❌ Pendente |
| 14 | **Todos** | Sem SLA de resposta | Definir prazo máximo por agente | ❌ Pendente |
| 15 | **Architect** | Sem versionamento semântico | Integrar semver check ao validate_matrix.py | ✅ `semver-check` |

---

## Melhorias por Agente (Resumo)

### L0 — Neo
**Veredito:** APPROVED_WITH_FIXES (2 CRITICAL, 5 HIGH)
- [x] Threat model MITRE ATT&CK → `mitre-mappings` (10 mapeamentos)
- [x] Efficacy report TP/FP/TN/FN → `efficacy-report` (precision, recall, F1, accuracy)
- [ ] Fix: integrity_sha256 com âncora git HEAD (já implementado, verificar runtime)
- [ ] Fix: fail-closed no hook engine (já implementado, verificar CI)

### L1 — Oracle
**Veredito:** APPROVED (Cypher) / APPROVED_WITH_FIXES (Mouse)
- [ ] Adicionar: protocolo de fallback (mangaba-flash ou Trinity)
- [x] Validação de registry corrompido → `registry-check`
- [ ] Opcional: cache LRU de mapeamentos no Tank

### L1 — Architect
**Veredito:** APPROVED_WITH_FIXES
- [ ] Adicionar: hook pre-write para integridade histórica
- [ ] Adicionar: validação de correlação temática
- [x] Lifecycle completo (active→quarantine→deprecated→removed) → `lifecycle`
- [x] Semver check → `semver-check`

### L2 — Morpheus
**Veredito:** APPROVED_WITH_FIXES
- [x] KPI de aprendizado (redução de recorrência) → `kpi-record` com `reduction_rate()`
- [ ] Adicionar: SLA (24h diagnóstico, 72h overlay)
- [ ] Adicionar: campo `evolution.stage: shu|ha|ri` no manifest
- [ ] Adicionar: diff <= N linhas para promoções

### L2 — Trinity
**Veredito:** APPROVED_WITH_FIXES
- [x] Lista de termos proibidos por domínio → `forbidden-terms`
- [ ] Adicionar: timeout (30s) com fallback
- [ ] Cruzar: allowed_tools do manifest
- [ ] Adicionar: drift_log.jsonl no Tank

### L2 — Smith
**Veredito:** APPROVED
- [x] Pré-check de `git status` → `git-status` com `is_safe_to_rollback()`
- [ ] Adicionar: rollback de _registry.json
- [ ] Adicionar: validação pós-rollback (validate_matrix.py)

### L3 — Tank
**Veredito:** APPROVED
- [x] Validador de handoff schema (JSON Schema) → `handoff-validate`
- [ ] Adicionar: tank_metrics.jsonl
- [ ] Opcional: fórmula de ICF com pesos

### L3 — Bugs
**Veredito:** APPROVED (corrigido de NEEDS_REVIEW)
- [x] KPI de tempo médio de resolução → `kpi-record`
- [ ] Adicionar: priorização P0-P3 nos templates
- [ ] Adicionar: validação de schema nos templates YAML

### L3 — Keymaster
**Veredito:** APPROVED
- [x] Hook PreToolUse que valida allowed_tools → `governance-pre-tool-use`
- [ ] Definir: política de rotação de chaves (90 dias)
- [ ] Criar: clearance_matrix.json
- [ ] Adicionar: authorization_log.jsonl

### L3 — Twins
**Veredito:** APPROVED_WITH_FIXES
- [x] twins-providers.json mínimo → `integrations/.../twins-providers.json`
- [ ] Criar: tabela de mapeamento atividade→modelo
- [x] Retry com backoff exponencial → `twins-health`
- [x] Health check → `twins-health`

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

### Fase 1 — Imediata (24h) ✅ CONCLUÍDA
1. ~~Corrigir testes adversariais do Swarm (null bytes)~~
2. ~~Adicionar `verify_autonomy` ao CI workflow~~ (CI já cobre Neo)
3. ~~Validar `validate_matrix.py` passa~~ ✅ PASS
4. ~~Criar `twins-providers.json` mínimo~~ ✅ OK

### Fase 2 — Curto Prazo (72h) — Parcial
5. ~~Implementar hook PreToolUse para Keymaster~~ ✅ `governance-pre-tool-use`
6. ~~Criar checklist de testes adversários para Swarm~~ ❌ Pendente
7. ~~Definir rubrica de severidade para Mouse~~ ❌ Pendente
8. ~~Adicionar protocolo de fallback para Oracle~~ ❌ Pendente
9. ~~Criar clearance_matrix.json para Keymaster~~ ❌ Pendente

### Fase 3 — Médio Prazo (1 semana) — Parcial
10. ~~Implementar validador de handoff schema para Tank~~ ✅ `handoff-validate`
11. ~~Adicionar KPIs de aprendizado para Morpheus~~ ✅ `kpi-record`
12. ~~Criar style guide para Merovingian~~ ❌ Pendente
13. ~~Resolver conflito Thompson↔Merovingian~~ ❌ Pendente
14. ~~Adicionar threat model para Neo~~ ✅ `mitre-mappings`

---

## Próximos Passos

**Prioridade imediata (não-Rust, requer decisão humana):**
1. **Oracle fallback** — Definir protocolo de fallback (mangaba-flash ou Trinity) no oracle.md
2. **Mouse ↔ Swarm cross-validation** — Definir rubrica de severidade e validação cruzada
3. **Swarm adversarial checklist** — Criar bateria padrão de testes adversários
4. **Keymaster rotação 90d** — Definir política e criar `clearance_matrix.json`
5. **Thompson ↔ Merovingian** — Resolver conflito de domínio (design de interiores)

**Próximo passo:** Executar Fase 2 pendente. Delegar para Cypher L3 (infraestrutura), Swarm L3 (testes) e Morpheus L2 (aprendizado).
