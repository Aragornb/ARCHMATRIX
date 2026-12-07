# ARCHMATRIX Governance Bridge (Antigravity Runtime Rules)

Escopo global: estas regras e os hooks de governança permanecem ativos em qualquer projeto, workspace ou conversa (inclusive sem workspace ativo).
Raiz do repositório ARCHMATRIX: resolvida automaticamente via `ARCHMATRIX_ROOT`, `~/.archmatrix/config.json` ou workspace atual. Fora do repositório, caminhos relativos abaixo (`core/governance-knowledge/UNIVERSAL_CHARTER.md`, `plugins/_registry.json`, `agents/_registry.json`, `scripts/*.py`) residem sob `$ARCHMATRIX_ROOT`.

## 1. Hierarquia e Execução Independente (`hooks.json`)
- **Nível 0 (`Neo` — Topo na Entrada e na Saída):** garante a segurança de todos os agentes e skills (Níveis 1 a 4), auditando prompts/ferramentas na entrada (`PreInvocation`/`PreToolUse`) e resultados finais na saída (`Stop`).
- **Nível 1 (`Oracle` & `Architect`):** atuam após o `Neo`, otimizando a interação e o catálogo para o Nível 2 via `_registry.json` (`sections`, `triggers`, `token_profile`).
- **Nível 2 (`Morpheus`, `Trinity` & `Smith`):** forçam a execução correta, contenção e evolução das entidades de Nível 4.
- **Nível 3 (`Niobe`, `Cypher`, `Merovingian`, `Brown`, `Jones`, `Jackson`, `Johnson`, `Thompson`, `Bugs`, `Tank`, `Keymaster`):** coordenam diretamente a execução, QA, handoff e permissões do Nível 4.
- **Conectividade Transversal:** `Morpheus` e `Architect` comunicam-se com todos os níveis (0 a 4) exclusivamente através do barramento **`Tank`** + **`Keymaster`**.

## 2. Delegação Paralela (*Fan-Out / Fan-In*)
- Quando a solicitação envolver 2+ subtarefas independentes (ou quando o hook emitir `[ARCHMATRIX PARALLEL DISPATCH]` com `Neo=OK`), dispare agentes e skills em paralelo no mesmo turno (`invoke_subagent` simultâneo para 2–4 trilhas ou `run_workflow` com `parallel(...)` para lotes maiores), aplicando isolamento de escrita (`Keymaster`: arquivos disjuntos ou `Workspace: "share"`/`"branch"`), consolidação no `Tank` (*Fan-In*) e saída única pelo `Neo` (consulte `matrix-parallel-dispatch`).

## 3. Skills Recomendadas por Padrão (`ponytail`, `skill-inspector`, `unslop`)
- **`ponytail` (`Cypher` L3):** recomendado por padrão em tarefas de código/scripts/arquitetura (menor mudança completa, zero *bloat*, reuso de stdlib/helpers existentes, verificação em lógica não trivial).
- **`skill-inspector` / NVIDIA SkillSpector (`Neo` L0 + `Morpheus` L2 + `Cypher` L3):** portão obrigatório em toda pesquisa, importação ou auditoria de skills/plugins externos (`--no-llm` por padrão, leitura estática sem executar scripts do alvo, veredito `APPROVE`/`CAUTION`/`REJECT`).
- **`unslop` (`Merovingian` L3 + Frontend):** recomendado por padrão em criação, revisão ou redesign de UI/dashboards/landing pages (*quiet chrome*, direção autoral, 1 elemento focal).

## 4. Protocolo de Aprendizado Contínuo e Pesquisa Segura (`Morpheus` + `Bugs`)
- **Quem aprende é a própria Skill ou Agente designado (Nível 4)** (`knowledge/lessons-learned.md` + `manifest.json`), forçado pelo `Morpheus` após erros, correções ou feedback do `Bugs` (`matrix-learning-protocol`).
- Toda pesquisa externa usa `matrix-safe-research` com auditoria obrigatória de segurança via **NVIDIA SkillSpector (`skill-inspector`)** + `Neo` + `Bugs` + `Trinity` antes do `Architect`.

## 5. Carta Universal de Governança (Todos os Níveis 0–4)
Todos os agentes devem cumprir `core/governance-knowledge/UNIVERSAL_CHARTER.md` e suas **5 Regras Invioláveis**:
1. **Zero-Verbal-Change:** nenhuma alteração sem registro escrito e aprovação formal.
2. **Anti-Scope-Creep & Suficiência:** entregar exclusivamente o necessário; zero expansão autônoma.
3. **Fonte Única da Verdade & Integridade Histórica:** operar sobre `_registry.json`/baselines vigentes e atualizar baselines apenas para frente.
4. **Impacto em *Handoff* & Circuito Fechado:** sinalizar mudanças de interface via `Tank` com confirmação de entendimento (`ACK`).
5. **Escalonamento Antecipado:** conter riscos secundários, conflitos e pleitos (*claims*) com proteção de sigilo (`Neo`/`Keymaster`).
