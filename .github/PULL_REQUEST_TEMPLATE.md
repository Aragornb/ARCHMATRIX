## Resumo da Alteração

Descreva de forma objetiva o que foi alterado ou catalogado neste Pull Request.

## Tipo de Alteração

- [ ] Nova Skill (`plugins/<section-slug>/skill-###`)
- [ ] Novo Agente (`agents/<section-slug>/agent-###`)
- [ ] Nova Seção Temática (`_section.json` + `SECTION_CONTEXT.md`)
- [ ] Atualização de metadados / `_registry.json`
- [ ] Governança / Núcleo (`core/`)
- [ ] Documentação / Automação / Adaptadores (`docs/`, `scripts/`, `integrations/`, `.github/`)
- [ ] Quarentena / Rollback (`Smith`)

## Entidades Afetadas, Seção e Controlador de Nível 3

- **IDs afetados:** `skill-###` / `agent-###` (ou `N/A`)
- **Seção temática (`section`):** `<section-slug>` (existente ou nova)
- **Controlador de Domínio:** `niobe` | `cypher` | `merovingian` | `brown` | `jones` | `jackson` | `johnson` | `thompson` | `core`

## Checklist de Guardrails

- [ ] **`Architect`:** Entidade alocada na seção correta (com `_section.json` e `SECTION_CONTEXT.md`), estrutura completa e `_registry.json` atualizado.
- [ ] **`Bugs`:** Executado `python scripts/validate_matrix.py` e `python scripts/test_matrix_hooks.py` sem erros.
- [ ] **`Keymaster`:** `allowed_tools` e `security_clearance` condizentes com o menor privilégio.
- [ ] **`Neo`:** Nenhum segredo, token, dado pessoal ou credencial incluído; `knowledge/` auditado.
- [ ] **`Trinity`:** Escopo e conhecimento correlacionados ao `SECTION_CONTEXT.md` e ao `domain_controller` declarado.
