---
name: matrix-learning-protocol
description: >
  Executa o protocolo de aprendizado contínuo da ARCHMATRIX na própria Skill ou
  Agente designado após uma tarefa, correção de erro ou feedback técnico do
  Bugs, sob supervisão obrigatória do Morpheus.
---

# ARCHMATRIX Learning Protocol (Executado pela Skill / Agente Designado)

Use este protocolo ao concluir uma tarefa com aprendizado relevante, após corrigir um erro ou ao atender um feedback emitido pelo `Bugs` (`.github/ISSUE_TEMPLATE/bugs-learning-feedback.yml`).

**Regra central:** `Morpheus` força a execução deste protocolo, `Bugs` fornece o feedback técnico e valida a correção, mas **quem aprende e registra a evolução é a própria Skill ou Agente designado**.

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
     - **Evidência / Arquivos:** Caminhos ou comandos validados.
     ```
   - Se `evolution.upstream_sync_mode` for `"direct-and-overlay"` e a regra for estrutural/recorrente, refine também `SKILL.md` ou `AGENT.md` de forma enxuta (sem inflar `token_profile`). Se for `"overlay"`, mantenha a lição em `knowledge/lessons-learned.md`.

4. **Atualizar `manifest.json` da entidade:**
   - Atualize `evolution.last_evolved_at` com o timestamp ISO-8601 atual.
   - Incremente `evolution.lessons_count` em `+1`.

5. **Validar e versionar:**
   - Execute `python scripts/validate_matrix.py`.
   - Verifique que não há segredos expostos (`Neo`) e registre o commit (`feat(evolution): ...`).
