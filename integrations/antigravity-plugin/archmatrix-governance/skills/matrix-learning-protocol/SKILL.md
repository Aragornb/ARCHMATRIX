---
name: matrix-learning-protocol
description: >
  Executa o protocolo de aprendizado contínuo da ARCHMATRIX na própria Skill ou
  Agente designado após uma tarefa, correção de erro ou feedback técnico do
  Bugs, sob supervisão obrigatória do Morpheus.
---

# ARCHMATRIX Learning Protocol (Executado pela Skill / Agente Designado)

Use este protocolo ao concluir uma tarefa com aprendizado relevante, após corrigir um erro ou ao atender um feedback emitido pelo `Bugs` (`.github/ISSUE_TEMPLATE/bugs-learning-feedback.yml`).

**Regra central:** `Morpheus` força a execução deste protocolo em **todos os agentes (Níveis 0 a 4)** e skills; `Bugs` (e `Mouse`/`Swarm` em revisões/quebras) fornece o feedback técnico e valida a correção, mas **quem aprende e registra a evolução é o próprio agente ou skill designado**.

## Escopo Universal (Todos os Níveis 0–4)
- **Nível 0 (`Neo`):** `scripts/neo_learning.py` + `core/level-0-security/neo-knowledge/lessons-learned.md`.
- **Níveis 1–3 (Agentes Core `Oracle`, `Architect`, `Morpheus`, `Trinity`, `Smith`, `Tank`, `Keymaster`, `Bugs`, `Twins`, `Mouse`, `Swarm`, `Niobe`, `Cypher`, `Merovingian`, `Brown`, `Jones`, `Jackson`, `Johnson`, `Thompson`):** registrar em `core/governance-knowledge/core-agents-lessons-learned.md` e ajustar a instrução em `core/` + `integrations/antigravity-plugin/archmatrix-governance/agents/` quando estrutural.
- **Nível 4 (`agents/*/*/` e `plugins/*/*/`) e `.agents/`:** `<entity_path>/knowledge/lessons-learned.md` + atualização de `manifest.json`.

## Passos Obrigatórios

1. **Localizar a entidade na ARCHMATRIX:**
   - Consulte `plugins/_registry.json` ou `agents/_registry.json` na raiz do seu clone para obter o caminho exato (`plugins/<section>/skill-###` ou `agents/<section>/agent-###`).

2. **Analisar a causa raiz e o feedback:**
   - Identifique o erro ocorrido, a correção aplicada pelo usuário ou o parecer técnico do `Bugs`.
   - Confirme que a lição pertence ao `thematic_scope` da seção em `_section.json` e `SECTION_CONTEXT.md` (`Trinity`).

3. **Registrar a lição em `knowledge/lessons-learned.md` da entidade:**
   - Crie ou anexe ao final de `<entity_path>/knowledge/lessons-learned.md`:
     ```markdown
     ## [YYYY-MM-DD] Título curto da lição
     - **Origem:** Correção de execução | Feedback Bugs
     - **Contexto / Erro:** O que falhou ou foi corrigido.
     - **Causa Raiz:** Por que ocorreu.
     - **Regra Aplicada:** O que passa a ser feito diferente daqui em diante.
     - **Evidência (Contraste):** Resultado observado antes vs. depois (comando, saída, arquivo:linha). Sem contraste observável, a lição NÃO é registrada.
     - **Arquivos/Referências:** Caminhos ou comandos validados.
     ```
   - Se `evolution.upstream_sync_mode` for `"direct-and-overlay"` e a regra for estrutural/recorrente, refine também `SKILL.md` ou `AGENT.md` de forma enxuta (sem inflar `token_profile`). Se for `"overlay"`, mantenha a lição em `knowledge/lessons-learned.md`.

4. **Registrar reflection note da execução (`knowledge/runs.jsonl`):**
   - Anexe uma linha JSONL com o contraste observado na execução (recursão de tarefa):
     ```json
     {"date": "YYYY-MM-DD", "task": "resumo curto", "before": "comportamento/resultado antes", "after": "comportamento/resultado depois", "adopted": true, "evidence": "comando/teste/arquivo:linha"}
     ```
   - `adopted: true` apenas quando o contraste demonstrou melhora; lições adotadas de `runs.jsonl` podem ser promovidas a `lessons-learned.md` pelo `Morpheus` (recursão de harness).

5. **Atualizar `manifest.json` da entidade:**
   - Atualize `evolution.last_evolved_at` com o timestamp ISO-8601 atual.
   - Incremente `evolution.lessons_count` em `+1`.

6. **Validar e versionar:**
   - Execute `python scripts/validate_matrix.py`.
   - Verifique que não há segredos expostos (`Neo`) e registre o commit (`feat(evolution): ...`).

## Destino da Lição pelo Tipo (Sem Duplicação)
- **Como fazer / arquitetura / processo recorrente:** `docs/ARCHITECTURE.md` ou `SKILL.md`/`AGENT.md` (se `direct-and-overlay`).
- **Por que foi decidido assim (decisão arquitetural):** `SECTION_CONTEXT.md` ou registro de decisão (não duplicar em `lessons-learned.md`).
- **Particularidade de ambiente / IDE / SO:** `integrations/` ou `docs/MIGRATION_GUIDE.md`.
- **Contraste por execução (reflection note):** `<entity_path>/knowledge/runs.jsonl` (JSONL append-only; não duplicar em `lessons-learned.md`).
- **Erro corrigido / feedback `Bugs`:** `<entity_path>/knowledge/lessons-learned.md` + `manifest.json`.

## Caso Especial: `Neo` (Nível 0 — Aprendizado Seguro)
Para lacunas de detecção ou falsos positivos do `Neo`, **não** edite `learned_signatures.json` manualmente; execute o fluxo auditado:
1. `python scripts/neo_learning.py review`
2. `python scripts/neo_learning.py propose --kind <secret|prompt_injection|destructive_command> --pattern "..." --description "..." --positive '["..."]' --negative '["..."]'`
3. `python scripts/neo_learning.py approve <neo-sig-###> --by morpheus --by bugs --by trinity`
4. `python scripts/validate_matrix.py`
