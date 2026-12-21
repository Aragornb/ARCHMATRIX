# Arquitetura ARCHMATRIX

O repositório **ARCHMATRIX** é um template aberto e agnóstico de IDE/LLM para governança, catalogação por seções temáticas de processos, auditoria de segurança e evolução contínua de Skills (Plugins) e Agentes de IA.

## Hierarquia de Níveis (0 a 4)

| Nível | Camada | Entidades | Responsabilidade Principal |
| :---: | :--- | :--- | :--- |
| **0** | Segurança (Topo: Entrada e Saída) | `Neo` (`core/level-0-security/neo.md`) | Garante a segurança de **todos os agentes e skills (Níveis 1 a 4)** atuando na **entrada** (prompts, ferramentas, `knowledge/`) e na **saída final de resultados**. |
| **1** | Orquestração & Otimização | `Oracle`, `Architect` (`core/level-1-orchestration/`) | Atuam após o `Neo` **otimizando a interação com o Nível 2** (`_registry.json`, economia de tokens e seções temáticas). |
| **2** | Governança & Enforcement | `Morpheus`, `Trinity`, `Smith` (`core/level-2-governance/`) | Recebem a interação otimizada do Nível 1 e **forçam a execução correta (`Trinity`), contenção/rollback (`Smith`) e melhoria contínua (`Morpheus`) do Nível 4**. |
| **3** | Coordenadores de Domínio e Infra | `Tank`, `Bugs`, `Keymaster`, `Niobe`, `Cypher`, `Merovingian`, `Brown`, `Jones`, `Jackson`, `Johnson`, `Thompson` (`core/level-3-domain-controllers/`) | **Coordenam diretamente** as skills e agentes de Nível 4 (handoff, QA/feedback, permissões e supervisão nos 8 domínios). |
| **4** | Execução | `plugins/<section-slug>/skill-###`, `agents/<section-slug>/agent-###` | Executam as tarefas coordenadas pelo Nível 3 sob enforcement do Nível 2 e retornam para auditoria de saída do `Neo`. |

## Seções Temáticas por Semelhança de Processos

Para manter conhecimento e contexto correlacionados dentro de uma mesma temática, o `Architect` organiza todas as entidades de Nível 4 em pastas de seção (`plugins/<section-slug>/` e `agents/<section-slug>/`):

- **Regra de alocação obrigatória:** nenhuma `skill-###` ou `agent-###` pode residir solta na raiz de `plugins/` ou `agents/`.
- **Reutilização vs. criação:** se já existir uma seção compatível em processo, temática e `domain_controller`, a entidade é alocada nela; caso contrário, o `Architect` cria uma nova seção em `kebab-case` com `_section.json` e `SECTION_CONTEXT.md`.
- **Automação na instalação:** `python scripts/organize_catalog.py` (ou `python scripts/sync_antigravity_bridge.py --organize`) descobre skills/agentes locais, audita segredos com o `Neo` e aloca automaticamente cada entidade na seção temática correlacionada por objetivo, área de atuação ou disciplina.

## Controladores de Domínio (Nível 3)

- **`niobe`**: Dados, analytics, BI, SQL/BigQuery, governança documental e normas formais.
- **`cypher`**: Engenharia de software, agentes/LLMs, automação, APIs, cloud/deploy, bancos de dados, QA e segurança.
- **`merovingian`**: Criatividade, design visual, apresentações, estética UI/UX, narrativa, entretenimento e mídia.
- **`brown`**: Publicidade, marketing, jornalismo e propaganda.
- **`jones`**: Área financeira, economia e contabilidade.
- **`jackson`**: Ciências gerais (física, química, biologia, bioinformática) e desenvolvimento científico.
- **`johnson`**: Gestão de processos (BPM/BPMN, Lean, Six Sigma) e acompanhamento de indicadores (KPIs, OKRs, SLAs).
- **`thompson`**: Desenvolvimento de modelos 3D, CAD, Metodologia BIM, projetos de engenharia (civil, mecânica, segurança, elétrica, hidráulica), Arquitetura, Urbanismo e Design de Interiores.

## Contratos de Metadados

### `manifest.json`
Campos obrigatórios:
- `id`, `alias`, `type` (`"plugin"` | `"agent"`), `source_plugin`, `section`, `domain_controller` (`"niobe"` | `"cypher"` | `"merovingian"` | `"brown"` | `"jones"` | `"jackson"` | `"johnson"` | `"thompson"`), `status` (`"active"` | `"quarantine"` | `"deprecated"`), `version`, `last_validated_commit`, `security_clearance`, `token_profile` (`base_prompt_tokens`, `avg_execution_cost`), `triggers`, `allowed_tools`, `evolution` (`learning_enabled`, `enforced_by`, `feedback_controller`, `protocol_version`, `lessons_file`, `upstream_sync_mode`, `last_evolved_at`, `lessons_count`).

### `_registry.json`
`plugins/_registry.json` e `agents/_registry.json` consolidam os blocos `"sections"` e `"plugins"`/`"agents"` consultados pela `Oracle` antes de carregar qualquer `SKILL.md`, `AGENT.md` ou `knowledge/`.

### `_section.json`
Cada seção temática (`plugins/<section-slug>/_section.json` ou `agents/<section-slug>/_section.json`) deve conter:
- `section_id`: slug da pasta (ex: `example-data-analytics`)
- `title`: nome descritivo da seção
- `entity_type`: `"plugin"` ou `"agent"`
- `domain_controller`: controlador de domínio responsável (`niobe`, `cypher`, etc.)
- `process_family`: família de processos (kebab-case)
- `thematic_scope`: descrição do escopo temático da seção
- `correlated_knowledge_topics`: array de tópicos de conhecimento correlacionados
- `correlated_sections`: array de IDs de seções correlacionadas
- `entity_count`: número de entidades na seção
- `entity_ids`: array de IDs das entidades na seção

## Fluxo Hierárquico e Conectividade Transversal

```mermaid
flowchart TD
    NEO_IN["Nível 0: Neo (Entrada — Segurança Global)"] --> L1["Nível 1: Oracle & Architect (Otimizam interação com Nível 2)"]
    L1 --> L2["Nível 2: Morpheus, Trinity & Smith (Forçam execução correta e melhoria do Nível 4)"]
    L2 --> L3["Nível 3: 8 Controladores de Domínio + Bugs, Tank & Keymaster (Coordenam Nível 4)"]
    L3 --> L4["Nível 4: Seções, Skills & Agentes"]
    L4 --> NEO_OUT["Nível 0: Neo (Saída — Auditoria Final de Resultados)"]

    BUS["Barramento Tank + Keymaster"]
    L2 <-->|Morpheus| BUS
    L1 <-->|Architect| BUS
    BUS <--> NEO_IN
    BUS <--> L3
    BUS <--> L4
    BUS <--> NEO_OUT
```

1. **Nível 0 — Entrada (`Neo`):** audita prompts, argumentos de ferramentas e bases `knowledge/` protegendo todos os agentes e skills (Níveis 1 a 4).
2. **Nível 1 (`Oracle` & `Architect`):** leem exclusivamente `plugins/_registry.json` e `agents/_registry.json` para filtrar domínio/seção temática e otimizar a interação enviada ao Nível 2.
3. **Nível 2 (`Morpheus`, `Trinity` & `Smith`):** recebem o contexto otimizado do Nível 1 e forçam a execução correta, aderência de escopo e melhoria contínua sobre as entidades de Nível 4.
4. **Nível 3 (`Niobe`, `Cypher`, `Merovingian`, `Brown`, `Jones`, `Jackson`, `Johnson`, `Thompson`, `Bugs`, `Tank`, `Keymaster`):** coordenam diretamente a execução de Nível 4, validam `allowed_tools` (`Keymaster`), normalizam e governam *handoffs* e comunicações via contratos SIPOC, seleção de canais (`interactive`/`push`/`pull`), bloqueio de mudanças informais, GTD e PDCA (`Tank` + [`core/level-3-domain-controllers/tank-knowledge/`](../core/level-3-domain-controllers/tank-knowledge/communications-management-manual.md)) e capturam erros/feedback (`Bugs`).
5. **Conectividade Transversal:** `Morpheus` e `Architect` comunicam-se com **todos os níveis (0 a 4)** exclusivamente através do barramento **`Tank` + `Keymaster`**.
6. **Nível 0 — Saída (`Neo`):** audita os resultados finais produzidos no `Stop` / PRs antes da entrega ao usuário; em violações, `Smith` executa quarentena/rollback.

## Integrações Multi-IDE & Multi-LLM

- **Instalador unificado de autonomia (`scripts/install_archmatrix.py`):** configura automaticamente os Níveis 0–3 nas IDEs detectadas (`Antigravity`, hooks nativos de `Claude Code` via `--format claude`, regras do `Cursor`, adaptadores `Gemini CLI`/`Codex`), instala hooks Git locais (`pre-commit`/`pre-push`) e valida o funcionamento ao vivo.
- **Adaptadores universais (fonte única):** [`integrations/universal-adapters/SOURCE.md`](../integrations/universal-adapters/SOURCE.md) gera automaticamente `CLAUDE.md`, `.cursorrules`, `GEMINI.md` e `AGENTS.md` via `python scripts/sync_adapters.py` (verificado por drift com `--check`).
- **Inventário verificável de mecanismos:** [`core/enforcement_inventory.json`](../core/enforcement_inventory.json) mapeia cada personagem (Níveis 0–3) e regra ao seu arquivo/símbolo real em código, validado pelo `validate_matrix.py` e na inicialização da sessão.
- **Base compartilhada de governança (`core/governance-knowledge/`):** [`UNIVERSAL_CHARTER.md`](../core/governance-knowledge/UNIVERSAL_CHARTER.md), `governance_manifest.json` e os 4 manuais mestres (*Projetos & Processos*, *Contratos, Riscos & Orquestração*, *Gestão de Interfaces IMS/ICAT/PIRI* e *Gestão de Escopo, CCB & Mudanças*) padronizam a governança universal e específica dos 17 agentes de núcleo.
- **Aprendizado seguro `Neo` ↔ `Morpheus` & Defesas CrowdStrike-inspired:** `scripts/neo_learning.py` mantém `core/level-0-security/neo-knowledge/` com assinaturas aditivas, teste anti-ReDoS, aprovação tripla, hash SHA-256 e laboratório de eficácia (`eval`); `matrix_hook_engine.py` aplica modo `fail-closed` configurável, guarda contra *prompt injection* indireto em `PostToolUse`, PII por checksum e anti-ofuscação Unicode; `scripts/neo_mcp_scanner.py` audita servidores MCP e mutações *rug pull* por SRI `sha256`.
- **Plugin Antigravity portável (`integrations/antigravity-plugin/archmatrix-governance/`):** sincronizado via `python scripts/sync_antigravity_bridge.py` (ou `install_archmatrix.py`), com os 17 subagentes de núcleo, skill `matrix-parallel-dispatch` (*Fan-Out / Fan-In* via `detect_parallel_tracks()`) e `hooks.json` (`python -X utf8`) executando os Níveis 0–3 fora do LLM (custo típico de ~100–200 ms por chamada de ferramenta em Python).
- **Lumen Monitor (`integrations/antigravity-plugin/lumen-monitor/` — Artefato Extra de Observabilidade Visual):** plugin MCP App opcional instalado com `--with-lumen-monitor` (requer Node.js >= 22.5). Lê `plugin_data/archmatrix-governance/tank_audit.jsonl` e `neo_incidents.jsonl` (arquivos de runtime no `PLUGIN_DATA` da IDE, **não versionados**; compatibilidade retroativa para `matrix-governance`), integra o `Antigravity Core` diretamente no Sol Central do projeto, propaga `workspace` nos eventos de hook e exibe sem duplicação por pasta os 17 agentes de núcleo (Níveis 0–3), skills de Nível 4, faixos e consumo de tokens.

## Validação Local & CI / Guardrails

- **Validação local com veredito (`PASS` / `WARN` / `BLOCK`) e *baseline*:**
  - `python scripts/validate_matrix.py` (suporta `--baseline <arquivo.json>` e `--write-baseline <arquivo.json>` para congelar achados estruturais legados na adoção; falhas de segurança do `Neo` sempre retornam `BLOCK`).
  - Suítes determinísticas: `python scripts/test_matrix_hooks.py`, `python scripts/test_organize_catalog.py`, `python scripts/test_install_archmatrix.py`, `python scripts/test_neo_learning.py`, `python scripts/test_neo_crowdstrike.py`, `python scripts/neo_learning.py eval`, `python scripts/neo_mcp_scanner.py --scan-catalog` e `python scripts/sync_adapters.py --check`.
- **CI GitHub Actions:** ativo em `.github/workflows/matrix-guardrails.yml` executando todas as suítes acima em `push`/PR para `main` e via `workflow_dispatch`.
