# Guia de Contribuição — ARCHMATRIX

Todas as alterações neste repositório seguem o fluxo de governança em 5 camadas (`Neo` → `Oracle`/`Architect` → `Morpheus`/`Trinity`/`Smith` → Coordenadores Nível 3 → Execução Nível 4) para preservar segurança, economia de tokens e correlação temática por seção.

## Fluxo de Aprovação

1. **Proposta (`Morpheus` & `Bugs`):** defina o objetivo, o controlador (`niobe`, `cypher`, `merovingian`, `brown`, `jones`, `jackson`, `johnson` ou `thompson`), a seção temática (`section`) e o escopo da nova Skill ou Agente (utilize os templates administrados pelo `Bugs` em `.github/ISSUE_TEMPLATE/`).
2. **Aprendizado Contínuo (Skill/Agente + `Morpheus`):** após correções de erro ou feedback do `Bugs`, a própria Skill ou Agente designado registra a lição em `knowledge/lessons-learned.md` e atualiza `evolution` no `manifest.json` conforme [`docs/MORPHEUS_EVOLUTION_PROTOCOL.md`](docs/MORPHEUS_EVOLUTION_PROTOCOL.md).
3. **Padronização e Seção (`Architect`):**
   - Associe a entidade a uma seção temática existente em `plugins/<section-slug>/` ou `agents/<section-slug>/` com processo e domínio compatíveis — ou crie uma nova seção com `_section.json` e `SECTION_CONTEXT.md` caso não exista.
   - Atribua o próximo ID sequencial (`skill-###` ou `agent-###`) sem reutilizar IDs antigos.
   - Garanta a estrutura obrigatória: `SKILL.md` (ou `AGENT.md`), `manifest.json` (com `"section"` e `"evolution"`), `knowledge/` e `scripts/`.
   - Atualize `_section.json`, `SECTION_CONTEXT.md` e [`plugins/_registry.json`](plugins/_registry.json) / [`agents/_registry.json`](agents/_registry.json).
4. **Validação Técnica (`Bugs` & `Neo`):**
   ```bash
   python scripts/validate_matrix.py
   python scripts/test_matrix_hooks.py
   ```
5. **Conformidade de Escopo (`Trinity` & `Keymaster`):** confirme que `allowed_tools`, `security_clearance`, `section` e `domain_controller` correspondem exatamente ao comportamento descrito no `.md` e ao `SECTION_CONTEXT.md`.

## Convenção de Branches e Commits

- **Branches:**
  - `feat/<escopo>` para novas skills, agentes, seções ou melhorias em `docs/`/`scripts/`/`integrations/`.
  - `fix/<escopo>` para correções de metadados, scripts ou prompts.
  - `quarantine/<id>` para isolamento emergencial de entidades comprometidas.
- **Commits (Conventional Commits):**
  - `feat(plugin): catalog skill-004 (<alias>) in <section>`
  - `feat(agent): catalog agent-004 (<alias>) in <section>`
  - `fix(core): update domain controller guidelines`
  - `docs(repo): update documentation`
  - `chore(quarantine): isolate skill-###`

## Checklist para Pull Requests

- [ ] `python scripts/validate_matrix.py` e `python scripts/test_matrix_hooks.py` executados com saída `0`.
- [ ] Nenhum segredo, token, chave de API ou dado pessoal sensível adicionado.
- [ ] Seção temática associada ou criada com `_section.json`, `SECTION_CONTEXT.md` e `_registry.json` atualizados.
- [ ] Escopo restrito ao `domain_controller` declarado (`niobe`, `cypher`, `merovingian`, `brown`, `jones`, `jackson`, `johnson` ou `thompson`).
