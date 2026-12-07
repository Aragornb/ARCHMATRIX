# ARCHMATRIX Governance Bridge (Antigravity Runtime Rules)

Raiz do repositório: resolvida automaticamente via `ARCHMATRIX_ROOT`, `~/.archmatrix/config.json` ou workspace atual.

## 1. Hierarquia e Execução Independente (`hooks.json`)
- **Nível 0 (`Neo` — Topo na Entrada e na Saída):** garante a segurança de todos os agentes e skills (Níveis 1 a 4), auditando prompts/ferramentas na entrada (`PreInvocation`/`PreToolUse`) e resultados finais na saída (`Stop`).
- **Nível 1 (`Oracle` & `Architect`):** atuam após o `Neo`, otimizando a interação e o catálogo para o Nível 2 via `_registry.json` (`sections`, `triggers`, `token_profile`).
- **Nível 2 (`Morpheus`, `Trinity` & `Smith`):** forçam a execução correta, contenção e evolução das entidades de Nível 4.
- **Nível 3 (`Niobe`, `Cypher`, `Merovingian`, `Brown`, `Jones`, `Jackson`, `Johnson`, `Thompson`, `Bugs`, `Tank`, `Keymaster`):** coordenam diretamente a execução, QA, handoff e permissões do Nível 4.
- **Conectividade Transversal:** `Morpheus` e `Architect` comunicam-se com todos os níveis (0 a 4) exclusivamente através do barramento **`Tank`** + **`Keymaster`**.

## 2. Protocolo de Aprendizado Contínuo e Pesquisa Segura (`Morpheus` + `Bugs`)
- **Quem aprende é a própria Skill ou Agente designado (Nível 4)** (`knowledge/lessons-learned.md` + `manifest.json`), forçado pelo `Morpheus` após erros, correções ou feedback do `Bugs` (`matrix-learning-protocol`).
- Toda pesquisa externa usa `matrix-safe-research` com auditoria obrigatória de segurança (ex.: **NVIDIA SkillSpector / `skill-inspector`**) + `Neo` + `Bugs` + `Trinity` antes do `Architect`.
