# Architecture Audit — ARCHMATRIX

**Data:** 2026-12-21
**Validador:** `PASS` | **Rust tests:** 28/28 | **Rust bench:** 2.63 µs/call

---

## CRITICAL

### C1. `governance_manifest.json` — `manuals` array duplicado

**Arquivo:** `core/governance_manifest.json`
**Problema:** O campo `"manuals"` lista `"process-governance.md"` 4 vezes.
**Causa:** Erro de digitação — deveria listar os 4 manuais mestres originais.
**Impacto:** O manifest aponta para manuais que não existem mais (aposentados), criando links quebrados.
**Fix:** Corrigir o array `manuals` para listar os manuais reais vigentes.

### C2. Mouse L3 — `enforcement_type: "prompt_only"` sem mecanismos

**Arquivo:** `core/enforcement_inventory.json`
**Problema:** O Mouse (crítica construtiva multidimensional) tem `enforcement_type: "prompt_only"` e zero mecanismos de código.
**Causa:** O Mouse é um agente de revisão qualitativa — não há checks determinísticos para "clareza", "hierarquia" ou "acessibilidade".
**Impacto:** O Mouse depende 100% da boa vontade do modelo; não há enforcement automatizado.
**Fix:** Adicionar pelo menos um mecanismo mínimo — validação estrutural da saída (MUST/SHOULD/NIT presente, arquivo:linha citado, What Works Well incluído).

### C3. `security_clearance` — campo sem especificação de acesso

**Arquivo:** `core/level-1-orchestration/architect.md` (schema), `plugins/*/skill-###/manifest.json`
**Problema:** O schema define `level-1 | level-2 | level-3` mas nenhum documento especifica o que cada nível permite.
**Impacto:** Todos os 8 entities têm `level-1`; não há como diferenciar permissões por clearance.
**Fix:** Documentar os 3 níveis e seus escopos de acesso no architect.md.

### C4. `last_validated_commit` — placeholder estático `HEAD`

**Arquivo:** `plugins/*/skill-###/manifest.json`, `agents/*/agent-###/manifest.json`
**Problema:** Todos os manifests têm `"last_validated_commit": "HEAD"` — valor estático que nunca é atualizado.
**Impacto:** O campo é inútil para rastrear quando a entidade foi validada.
**Fix:** Atualizar para o hash real do commit de validação (ex: `db4f8a7`).

---

## HIGH

### H1. `UNIVERSAL_CHARTER.md` — manuais "aposentados" com links quebrados

**Arquivo:** `core/governance-knowledge/UNIVERSAL_CHARTER.md` (linha 45)
**Problema:** O charter referencia 4 manuais "aposentados" (`projects-and-processes-master.md`, `contracts-risks-orchestration.md`, `interface-management-manual.md`, `scope-and-change-management-manual.md`) que não existem como arquivos.
**Impacto:** Links quebrados na documentação; `governance_manifest.json` também referencia esses arquivos.
**Fix:** Adicionar seção explicando o motivo da aposentadoria e mapear cada manual aposentado para o equivalente vigente.

### H2. `architect.md` — caminho `graphify-out/` inconsistente

**Arquivo:** `core/level-1-orchestration/architect.md` (linha 22)
**Problema:** O architect referencia `integrations/antigravity-plugin/archmatrix-governance/graphify-out/` mas o diretório real é `integrations/antigravity-plugin/archmatrix-governance/graphify-out/`.
**Verificação:** O caminho está correto — o diretório `graphify-out/` existe com `graph.json`, `GRAPH_REPORT.md`, `graph.html`.
**Status:** FALSO POSITIVO — caminho confirmado válido.

### H3. `recommended-skills-matrix.json` — referência sem caminho

**Arquivo:** Múltiplos `core/level-3-domain-controllers/*.md` (Cypher, Merovingian, Mouse, Bugs, Tank, Jones, Jackson, Johnson, Thompson)
**Problema:** Todos referenciam `recommended-skills-matrix.json` sem caminho, assumindo que está na raiz.
**Realidade:** O arquivo está em `core/governance-knowledge/recommended-skills-matrix.json`.
**Fix:** Atualizar todas as referências para o caminho correto.

### H4. `UNIVERSAL_CHARTER.md` — arquivos de governance-knowledge não mapeados

**Arquivo:** `core/governance-knowledge/`
**Problema:** 7 arquivos `.md` existem mas apenas 2 são mencionados no charter:
- `architecture-resilience-guide.md` — referenciado por Smith, Cypher, Bugs, Tank
- `consulting-storyline-and-sourcing.md` — referenciado por Bugs
- `core-agents-lessons-learned.md` — referenciado por Mouse, Swarm
- `security-vibe-coded-guide.md` — referenciado por Neo, Cypher, Bugs, Smith
- `process-governance.md` — referenciado por Tank

**Fix:** Adicionar seção no charter listando todos os arquivos do diretório e seus proprietários.

---

## MEDIUM

### M1. Rust engine — claim `~4 µs` vs benchmark `2.63 µs`

**Arquivo:** `docs/ARCHITECTURE.md` (linha 48)
**Problema:** A documentação afirma "~4 µs por chamada" mas o benchmark real mostra 2.63 µs.
**Fix:** Atualizar claim para "~2.6 µs por chamada" (benchmark com 10.000 iterações).

### M2. `_section.json` — campos não documentados na arquitetura

**Arquivo:** `docs/ARCHITECTURE.md`
**Problema:** O arquivo `_section.json` tem campos que não aparecem na documentação:
- `entity_type` (plugin | agent)
- `process_family`
- `thematic_scope`
- `correlated_knowledge_topics` (array)
- `correlated_sections` (array)
- `entity_ids` (array)

**Fix:** Adicionar seção "Schema _section.json" na ARCHITECTURE.md.

### M3. `security_clearance` — todos os entities em `level-1`

**Arquivo:** Todos os `manifest.json` de Nível 4
**Problema:** Todos os 8 entities têm `security_clearance: "level-1"`. Não há entities em level-2 ou level-3.
**Fix:** Definir critérios de promoção de clearance e promover entities que acessam ferramentas sensíveis.

### M4. `governance_manifest.json` não validado pelo `validate_matrix.py`

**Arquivo:** `scripts/validate_matrix.py`
**Problema:** O validador verifica `_registry.json`, `manifest.json`, `_section.json` e `enforcement_inventory.json` mas não verifica `governance_manifest.json`.
**Fix:** Adicionar verificação de integridade do governance_manifest (manual files existem, agent_bindings cobrem todos os níveis).

---

## LOW

### L1. `recommended-skills-matrix.json` não está no `.gitignore` nem versionado como parte do core

**Arquivo:** `.gitignore`
**Problema:** O arquivo está versionado (OK) mas não há referência no inventário de enforcement.
**Fix:** Adicionar ao enforcement_inventory como mecanismo do Architect.

### L2. `UNIVERSAL_CHARTER.md` — seção de manuais aposentados sem contexto

**Arquivo:** `core/governance-knowledge/UNIVERSAL_CHARTER.md` (seção 5)
**Problema:** A menção "Aposentados em 2026-12-19" não explica o porquê nem o que substitui cada manual.
**Fix:** Adicionar tabela de mapeamento: manual aposentado → equivalente vigente.

---

## Resumo de Correções

| ID | Severidade | Arquivo | Ação |
|----|-----------|---------|------|
| C1 | CRITICAL | `governance_manifest.json` | Corrigir array `manuals` |
| C2 | CRITICAL | `enforcement_inventory.json` | Adicionar mecanismo mínimo ao Mouse |
| C3 | CRITICAL | `architect.md` | Documentar níveis de security_clearance |
| C4 | CRITICAL | `manifest.json` (x8) | Atualizar `last_validated_commit` para hash real |
| H1 | HIGH | `UNIVERSAL_CHARTER.md` | Mapear manuais aposentados → vigentes |
| H2 | HIGH | `architect.md` | Falso positivo — caminho válido |
| H3 | HIGH | `core/level-3-domain-controllers/*.md` (x9) | Corrigir caminho de recommended-skills-matrix |
| H4 | HIGH | `UNIVERSAL_CHARTER.md` | Mapear todos os governance-knowledge files |
| M1 | MEDIUM | `ARCHITECTURE.md` | Atualizar claim de performance |
| M2 | MEDIUM | `ARCHITECTURE.md` | Documentar schema _section.json |
| M3 | MEDIUM | `manifest.json` (x8) | Definir critérios de clearance |
| M4 | MEDIUM | `validate_matrix.py` | Adicionar validação do governance_manifest |
| L1 | LOW | `enforcement_inventory.json` | Adicionar recommended-skills-matrix |
| L2 | LOW | `UNIVERSAL_CHARTER.md` | Explicar aposentadoria dos manuais |
