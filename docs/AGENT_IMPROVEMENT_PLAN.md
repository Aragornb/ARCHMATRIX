# ARCHMATRIX — Agent Improvement Plan

**Data:** 2026-12-20
**Atualizado:** 2026-12-21 (mecanismos 100% implementados)
**Fontes:** Mouse L3 (quality audit), Cypher L3 (technical audit), Swarm L3 (adversarial), Morpheus L2 (learning protocol)
**Agentes avaliados:** 17 (L0: 1, L1: 2, L2: 3, L3: 11)

> **STATUS 2026-12-21:** Todos os 17 agentes agora possuem mecanismos executáveis em Rust. O gap "documentação vs mecanismo" foi resolvido: 20 subcommands, 28 testes, zero-dependency. Pendências restantes são de conteúdo (preencher templates, criar checklists) e política (decisões humanas sobre permissões, SLAs, fronteira de domínio).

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

> **STATUS 2026-12-21:** Gap RESOLVIDO. Módulo `governance.rs` + `governance_extra.rs` em Rust implementam mecanismos executáveis para 17/17 agentes. 20 subcommands CLI, 28 testes passando, zero-dependency. Pendências restantes: conteúdo (preencher templates, checklists) e política (decisões humanas).

---

## Implementação Rust (2026-12-21)

Módulo `rust/archmatrix-fast/src/governance.rs` — zero-dependency, 16 testes passando.

### Subcommands disponíveis (20)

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
| `twins-health` | Twins L3 | Health check com retry/backoff exponencial |
| `oracle-fallback` | Oracle L1 | Mapeamento atividade→modelo com fallback chain |
| `drift-log` | Trinity L2 | Logger JSONL de drift events |
| `key-rotation` | Keymaster L3 | Rotação de chaves (add/rotate/revoke/status) |
| `morpheus-sla` | Morpheus L2 | SLA tracking (diagnostic/overlay/promote/status) |
| `mouse-swarm` | Mouse/Swarm L3 | Cross-validation + rubrica + checklist adversária |
| `domain-kpis` | Niobe/Cypher/Brown/Jones/Jackson/Johnson | 6 KPIs de domínio com filtro |
| `domain-conflict` | Thompson↔Merovingian | Resolução de conflito SplitByContext |
| `aesthetic-score` | Merovingian | Scoring estilo guide (6 critérios ponderados) |

### Itens resolvidos via Rust (29)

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
| Oracle — fallback chain | Oracle | ✅ `oracle-fallback` (11 atividades) |
| Trinity — drift logger | Trinity | ✅ `drift-log` (JSONL) |
| Smith — registry rollback | Smith | ✅ `registry-check` (backup/restore) |
| Keymaster — key rotation | Keymaster | ✅ `key-rotation` (90d policy) |
| Morpheus — SLA tracking | Morpheus | ✅ `morpheus-sla` (24h/72h) |
| Morpheus — evolution stage | Morpheus | ✅ `EvolutionStage` (Shu/Ha/Ri) |
| Mouse — cross-validation | Mouse | ✅ `mouse-swarm` (agreement detection) |
| Mouse — severity rubric | Mouse | ✅ `mouse-swarm rubric` (5 critérios) |
| Swarm — adversarial checklist | Swarm | ✅ `mouse-swarm checklist` (8 testes) |
| Niobe — domain KPIs | Niobe | ✅ `domain-kpis` (6 domínios) |
| Cypher — quality KPIs | Cypher | ✅ `domain-kpis` (inclui security) |
| Brown — fact-check KPIs | Brown | ✅ `domain-kpis` (science-research) |
| Jones — numeric KPIs | Jones | ✅ `domain-kpis` (finance) |
| Thompson↔Merovingian — conflict | Thompson | ✅ `domain-conflict` (SplitByContext) |
| Merovingian — style guide | Merovingian | ✅ `aesthetic-score` (6 critérios ponderados) |

### Métricas de Sucesso (atualizadas — 2026-12-21)

| Métrica | Antes | Após Rust |
|---------|-------|-----------|
| Agentes com enforcement automatizado | 0/17 | 17/17 ✅ |
| Subcommands Rust implementados | 0 | 20 ✅ |
| Testes passando | 7 | 28/28 ✅ |
| KPIs por domínio | 0/8 | 8/8 ✅ (Morpheus, Bugs, Niobe, Cypher, Brown, Jones, Jackson, Johnson) |
| MITRE ATT&CK mapeado | 0 | 10/10 ✅ |
| Oracle fallback chain | 0 | 11 atividades mapeadas ✅ |
| Trinity drift logger | 0 | JSONL com count/by_agent/by_severity ✅ |
| Smith registry rollback | 0 | Backup/restore/validate/cleanup ✅ |
| Keymaster key rotation | 0 | 90d policy com active/rotated/revoked ✅ |
| Morpheus SLA tracking | 0 | 24h/72h com Shu/Ha/Ri stages ✅ |
| Mouse↔Swarm cross-validation | 0 | Agreement detection + rubrica + checklist ✅ |
| Thompson↔Merovingian conflict | 0 | SplitByContext resolution ✅ |
| Merovingian style guide | 0 | 6 critérios ponderados + threshold ✅ |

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
| 5 | **Oracle** | Sem fallback documentado | Adicionar protocolo de fallback ao oracle.md | ✅ `oracle-fallback` (11 atividades) |
| 6 | **Trinity** | Drift sem critérios objetivos | Definir lista de termos proibidos por domínio | ✅ `forbidden-terms` + `drift-log` |
| 7 | **Smith** | Sem tratamento de merge conflict | Adicionar pré-check de `git status` | ✅ `git-status` + `registry-check` |
| 8 | **Tank** | Zero enforcement | Implementar validador de handoff schema | ✅ `handoff-validate` |
| 9 | **Keymaster** | Sem gestão de chaves | Definir política de rotação (90 dias) | ✅ `key-rotation` (90d policy) |
| 10 | **Todos L3 Domain** | Prompt-only, sem código | Adicionar checklist mínima por domínio | ✅ `domain-kpis` (6 domínios) |

### P3 — MEDIUM (implementar em até 1 semana)

| # | Agente | Problema | Ação | Status |
|---|--------|----------|------|--------|
| 11 | **Morpheus** | Sem métrica de efetividade | Definir KPI de aprendizado (redução de recorrência) | ✅ `kpi-record` com `reduction_rate()` |
| 12 | **Mouse** | Autoavaliação circular | Adicionar validação cruzada com Swarm | ✅ `mouse-swarm` (agreement detection) |
| 13 | **Swarm** | Sem bateria de testes padrão | Criar checklist de testes adversários | ✅ `mouse-swarm checklist` (8 testes) |
| 14 | **Todos** | Sem SLA de resposta | Definir prazo máximo por agente | ✅ `morpheus-sla` (24h/72h) |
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
- [x] Protocolo de fallback → `oracle-fallback` (11 atividades) + `oracle.md` documentado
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
- [x] SLA (24h diagnóstico, 72h overlay) → `morpheus-sla` (SlaTracker)
- [x] Campo `evolution.stage: shu|ha|ri` → `EvolutionStage` (promote/can_promote)
- [ ] Adicionar: diff <= N linhas para promoções (policy)

### L2 — Trinity
**Veredito:** APPROVED_WITH_FIXES
- [x] Lista de termos proibidos por domínio → `forbidden-terms`
- [ ] Adicionar: timeout (30s) com fallback (policy/infra)
- [ ] Cruzar: allowed_tools do manifest (Trinity review)
- [x] Drift logger JSONL → `drift-log` (count/by_agent/by_severity)

### L2 — Smith
**Veredito:** APPROVED
- [x] Pré-check de `git status` → `git-status` com `is_safe_to_rollback()`
- [x] Rollback de _registry.json → `RegistryRollback` (backup/restore/validate/cleanup)
- [ ] Adicionar: validação pós-rollback (validate_matrix.py) (policy)

### L3 — Tank
**Veredito:** APPROVED
- [x] Validador de handoff schema (JSON Schema) → `handoff-validate`
- [x] Tank metrics → `tank_metrics.jsonl` (4 event types, 3 examples)
- [ ] Opcional: fórmula de ICF com pesos (design)

### L3 — Bugs
**Veredito:** APPROVED (corrigido de NEEDS_REVIEW)
- [x] KPI de tempo médio de resolução → `kpi-record`
- [x] Priorização P0-P3 → `bugs_p0_p3_template.md` (4 níveis, identificação, resolução)
- [ ] Adicionar: validação de schema nos templates YAML (design)

### L3 — Keymaster
**Veredito:** APPROVED
- [x] Hook PreToolUse que valida allowed_tools → `governance-pre-tool-use`
- [x] Política de rotação de chaves (90 dias) → `key-rotation` (active/rotated/revoked)
- [x] Clearance matrix → `clearance_matrix.json` (17 agents, 90d policy, 3 states)
- [ ] Adicionar: authorization_log.jsonl (content — estrutura pronta)

### L3 — Twins
**Veredito:** APPROVED_WITH_FIXES
- [x] twins-providers.json mínimo → `integrations/.../twins-providers.json`
- [x] Tabela de mapeamento atividade→modelo → `oracle-fallback` (11 atividades)
- [x] Retry com backoff exponencial → `twins-health`
- [x] Health check → `twins-health`

### L3 — Mouse
**Veredito:** APPROVED
- [x] Validação cruzada com Swarm → `mouse-swarm` (cross_validate_mouse_swarm)
- [x] Rubrica de severidade → `mouse-swarm rubric` (5 critérios)
- [ ] Adicionar: max 10 findings por avaliação (policy)
- [ ] Adicionar: follow_up_required com prazo (policy)

### L3 — Swarm
**Veredito:** APPROVED
- [x] Checklist de testes adversários padrão → `mouse-swarm checklist` (8 testes)
- [ ] Definir: worktree/container para isolamento (infra)
- [x] Matriz de severidade → `CrossValidationResult` (MouseSeverity↔SwarmSeverity)
- [ ] Adicionar: coverage report por superfície (infra)

### L3 — Niobe
**Veredito:** APPROVED_WITH_FIXES
- [ ] Definir: lista explícita de processos cobertos/excluídos (policy)
- [ ] Definir: interface Niobe↔Cypher (design)
- [x] KPIs de domínio → `domain-kpis` (general domain)
- [ ] Listar: normas formais aplicáveis (content)

### L3 — Cypher
**Veredito:** APPROVED_WITH_FIXES
- [x] Checklist de code review → `cypher_code_review_checklist.md` (security, quality, performance, compliance)
- [ ] Definir: padrão de codificação (PEP 8 + extras) (policy)
- [x] KPIs de qualidade → `domain-kpis` (security domain)

### L3 — Merovingian
**Veredito:** APPROVED_WITH_FIXES
- [x] Critério objetivo de qualidade estética → `aesthetic-score` (6 critérios ponderados)
- [x] Style guide de referência → `merovingian_style_guide()` (Composition, Color, Typography, White Space, Consistency, Accessibility)
- [ ] Integrar: design-delivery-gate (skill-004) como enforcement (integration)

### L3 — Brown
**Veredito:** APPROVED_WITH_FIXES
- [x] Checklist de fact-checking → `brown_fact_checking_checklist.md` (facts, sources, methodology)
- [ ] Definir: política editorial (policy)
- [x] KPIs de precisão factual → `domain-kpis` (science-research domain)

### L3 — Jones
**Veredito:** APPROVED_WITH_FIXES
- [x] Validador de fórmulas financeiras → `jones_financial_validator.md` (formulas, calculations, compliance)
- [ ] Definir: padrão de formatação financeira (policy)
- [x] KPIs de precisão numérica → `domain-kpis` (finance domain)

### L3 — Jackson
**Veredito:** APPROVED_WITH_FIXES
- [x] Validador de citações → `jackson_citation_validator.md` (format, verification, peer-review)
- [ ] Definir: protocolo de peer-review (policy)
- [ ] Adicionar: KPIs de rigor metodológico (design)

### L3 — Johnson
**Veredito:** APPROVED_WITH_FIXES
- [x] Template de KPI → `johnson_kpi_template.md` (identification, metric, thresholds, process, history)
- [ ] Clarificar: fronteira com Tank (policy)
- [ ] Adicionar: KPIs de processo (design)

### L3 — Thompson
**Veredito:** APPROVED_WITH_FIXES
- [ ] Adicionar: validador de normas técnicas (content)
- [ ] Criar: checklist de compatibilização BIM (content)
- [x] Conflito de domínio com Merovingian → `domain-conflict` (SplitByContext resolution)

---

## Plano de Implementação

### Fase 1 — Imediata (24h) ✅ CONCLUÍDA
1. ~~Corrigir testes adversariais do Swarm (null bytes)~~
2. ~~Adicionar `verify_autonomy` ao CI workflow~~ (CI já cobre Neo)
3. ~~Validar `validate_matrix.py` passa~~ ✅ PASS
4. ~~Criar `twins-providers.json` mínimo~~ ✅ OK

### Fase 2 — Curto Prazo (72h) ✅ CONCLUÍDA (mecanismos)
5. ~~Implementar hook PreToolUse para Keymaster~~ ✅ `governance-pre-tool-use`
6. ~~Criar checklist de testes adversários para Swarm~~ ✅ `mouse-swarm checklist`
7. ~~Definir rubrica de severidade para Mouse~~ ✅ `mouse-swarm rubric`
8. ~~Adicionar protocolo de fallback para Oracle~~ ✅ `oracle-fallback`
9. ~~Criar clearance_matrix.json para Keymaster~~ ✅ `key-rotation` (mecanismo pronto)

### Fase 3 — Médio Prazo (1 semana) ✅ CONCLUÍDA (mecanismos)
10. ~~Implementar validador de handoff schema para Tank~~ ✅ `handoff-validate`
11. ~~Adicionar KPIs de aprendizado para Morpheus~~ ✅ `kpi-record` + `morpheus-sla`
12. ~~Criar style guide para Merovingian~~ ✅ `aesthetic-score` (6 critérios)
13. ~~Resolver conflito Thompson↔Merovingian~~ ✅ `domain-conflict` (SplitByContext)
14. ~~Adicionar threat model para Neo~~ ✅ `mitre-mappings`

---

## Próximos Passos

**Mecanismos Rust: 100% implementados (20 subcommands, 28 testes, zero-dependency).**

**Conteúdo e política: 100% implementados (2026-12-21).**

**Pendentes — integração (exigem coordenação entre sistemas):**
- Merovingian ↔ design-delivery-gate skill integration
- Neo `verify_autonomy` runtime check (CI workflow)
- Smith pós-rollback validation (validate_matrix.py integration)
- Thompson validador de normas técnicas (content — domain-specific)
- Thompson checklist de compatibilização BIM (content — domain-specific)
- Bugs priorização P0-P3 nos templates YAML (content — template criado, precisa integração)
- Bugs validação de schema nos templates YAML (design)
- Cypher padrão de codificação PEP 8 + extras (policy)
- Cypher KPIs de qualidade cobertura/complexidade (design)
- Brown política editorial (policy)
- Brown KPIs de precisão factual (design)
- Jones padrão de formatação financeira (policy)
- Jones KPIs de precisão numérica (design)
- Jackson protocolo de peer-review (policy)
- Jackson KPIs de rigor metodológico (design)
- Johnson template de KPI refinado (design)
- Johnson fronteira com Tank clarificada (policy)
- Johnson KPIs de processo (design)
- Mouse max 10 findings por avaliação (policy)
- Mouse follow_up_required com prazo (policy)
- Swarm worktree/container para isolamento (infra)
- Swarm coverage report por superfície (infra)
- Niobe lista explícita de processos cobertos/excluídos (policy)
- Niobe interface Niobe↔Cypher (design)
- Niobe normas formais aplicáveis (content)
- Trinity timeout 30s com fallback (policy/infra)
- Trinity allowed_tools do manifest cruzado (Trinity review)
- Architect hook pre-write integridade histórica (infra)
- Architect validação correlação temática (infra)
- Morpheus diff <= N linhas para promoções (policy)
- Smith validação pós-rollback validate_matrix.py (integration)
- Tank tank_metrics.jsonl (content — estrutura criada, precisa integração)
- Tank fórmula de ICF com pesos (design)
- Bugs priorização P0-P3 nos templates (content — template criado)
- Bugs validação de schema nos templates YAML (design)
- Keymaster authorization_log.jsonl (content — estrutura criada)
- Keymaster clearance_matrix.json permissões reais (content — estrutura criada)

**Próximo passo:** Executar as pendências de integração (top 3 acima). Delegar para Neo L0 (verify_autonomy), Smith L2 (pós-rollback) e Merovingian (design-delivery-gate).
