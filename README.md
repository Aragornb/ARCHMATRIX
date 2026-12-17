<p align="center">
  <img src="assets/archmatrix-icon.png" alt="ARCHMATRIX — Red Pill Icon" width="160" />
</p>

<p align="center">
  🇧🇷 Português | <a href="README.en.md">🇺🇸 English</a>
</p>

# ARCHMATRIX — Framework Aberto de Governança para Agentes e Skills de IA

![Arquitetura](https://img.shields.io/badge/Arquitetura-Níveis_0--4-1D76DB)
![Compatibilidade](https://img.shields.io/badge/Compatível-Multi--IDE_%C2%B7_Multi--LLM-2EA44F)
![Seções Starter](https://img.shields.io/badge/Starter_Kit-3_Skills_%C2%B7_3_Agentes-0052CC)
![Controladores](https://img.shields.io/badge/Controladores-8_Domínios_%C2%B7_3_Infra-5319E7)
![Licença](https://img.shields.io/badge/Licença-MIT-0E8A16)

**ARCHMATRIX** é um repositório-template aberto, agnóstico de modelo de IA e de IDE, para **catalogar, proteger, rotear com economia de tokens e evoluir continuamente** suas Skills (`plugins/`) e Agentes (`agents/`).

> Funciona com **Antigravity**, **Claude Code**, **Cursor**, **Windsurf**, **VS Code / GitHub Copilot**, **Gemini CLI**, **OpenAI Codex** e qualquer modelo de IA capaz de ler arquivos Markdown/JSON ou executar scripts Python.

> [!IMPORTANT]
> **Mantenha seus projetos em pastas separadas do repositório ARCHMATRIX.** Instale o ARCHMATRIX em sua própria pasta e abra seus projetos normalmente em diretórios independentes (`~/.archmatrix/config.json` conecta automaticamente o framework ao seu ambiente). Colocar código de trabalho dentro da pasta do ARCHMATRIX faz buscas (`Glob`/`grep`) varrerem `core/`, `scripts/` e `integrations/`, aumentando o consumo de tokens e podendo colidir com arquivos do framework (como `README.md`).

---

## Por que usar o ARCHMATRIX?

- **Segurança na Entrada e na Saída (`Neo` — Nível 0):** protege **todos os agentes e skills (Níveis 1 a 4)** auditando prompts, argumentos de ferramentas, bases `knowledge/` na entrada e resultados finais antes da entrega ao usuário.
- **Economia Real de Tokens (`Oracle` & `Architect` — Nível 1):** o roteamento inicial consulta apenas índices leves (`_registry.json`), sem carregar instruções completas (`SKILL.md` / `AGENT.md`) até escolher exatamente a seção e entidade certas para otimizar a interação com o Nível 2.
- **Execução Correta e Evolução Contínua (`Morpheus`, `Trinity` & `Smith` — Nível 2):** força aderência de escopo, quarentena/rollback via Git e melhoria contínua — **quem aprende após erros e correções é a própria Skill ou Agente designado** (`knowledge/lessons-learned.md` + `manifest.json`).
- **Organização por Seções Temáticas (`Architect`):** toda skill ou agente pertence a uma seção temática por semelhança de processos (`_section.json` + `SECTION_CONTEXT.md`), mantendo contexto correlacionado.
- **Coordenação Setorial (`Niobe`, `Cypher`, `Merovingian`, `Brown`, `Jones`, `Jackson`, `Johnson`, `Thompson`, `Bugs`, `Tank`, `Keymaster` — Nível 3):** coordena a execução de Nível 4 em 8 domínios especializados, normaliza handoffs, valida permissões `allowed_tools` e administra Templates de Issue para feedback evolutivo.
- **Conectividade Transversal (`Morpheus` & `Architect` ↔ Todos os Níveis):** comunicam-se com os Níveis 0 a 4 exclusivamente através do barramento **`Tank` + `Keymaster`**.

---

## Arquitetura Hierárquica (Níveis 0 a 4)

```mermaid
flowchart TD
    U["Usuário / Tarefa"] --> NEO_IN["Nível 0: Neo (Entrada — Segurança de Todos os Agentes e Skills)"]
    NEO_IN --> L1["Nível 1: Oracle & Architect (Otimizam interação com Nível 2)"]
    L1 --> L2["Nível 2: Morpheus, Trinity & Smith (Forçam execução correta e melhoria do Nível 4)"]
    L2 --> L3["Nível 3: 8 Controladores de Domínio + Bugs, Tank & Keymaster (Coordenam Nível 4)"]
    L3 --> L4["Nível 4: Seções Temáticas (<section-slug>/skill-### e agent-###)"]
    L4 --> NEO_OUT["Nível 0: Neo (Saída — Auditoria Final de Resultados)"]
    NEO_OUT --> U

    BUS["Barramento Transversal: Tank + Keymaster"]
    L2 <-->|Morpheus| BUS
    L1 <-->|Architect| BUS
    BUS <--> NEO_IN
    BUS <--> L3
    BUS <--> L4
    BUS <--> NEO_OUT
```

### Núcleo de Governança (`core/`)

| Nível | Camada | Agente | Especificação | Responsabilidade Principal |
| :---: | :--- | :--- | :--- | :--- |
| **0** | Segurança (Topo) | `Neo` | [`core/level-0-security/neo.md`](core/level-0-security/neo.md) | Portão de **entrada e saída** de resultados; garante a segurança de todos os agentes e skills (Níveis 1 a 4) |
| **1** | Orquestração | `Oracle` | [`core/level-1-orchestration/oracle.md`](core/level-1-orchestration/oracle.md) | Atua após o `Neo`; tria `_registry.json` e otimiza a interação com o Nível 2 |
| **1** | Orquestração | `Architect` | [`core/level-1-orchestration/architect.md`](core/level-1-orchestration/architect.md) | Aloca/cria seções temáticas e atualiza `_registry.json`; conectado a todos os níveis via `Tank` + `Keymaster` |
| **2** | Governança | `Morpheus` | [`core/level-2-governance/morpheus.md`](core/level-2-governance/morpheus.md) | Força melhoria das entidades de Nível 4, pesquisa em fontes seguras com auditoria externa e conecta-se via `Tank` + `Keymaster` |
| **2** | Governança | `Trinity` | [`core/level-2-governance/trinity.md`](core/level-2-governance/trinity.md) | Força a execução correta, aderência temática e guardrails sobre o Nível 4 |
| **2** | Governança | `Smith` | [`core/level-2-governance/smith.md`](core/level-2-governance/smith.md) | Executa contenção, rollback via Git e quarentena sobre entidades de Nível 4 acionado por `Neo`/`Trinity` |
| **3** | Coordenação (Infra) | `Tank` | [`core/level-3-domain-controllers/tank.md`](core/level-3-domain-controllers/tank.md) | Coordena handoff de Nível 4 e provê barramento transversal para `Morpheus`/`Architect` |
| **3** | Coordenação (Infra) | `Bugs` | [`core/level-3-domain-controllers/bugs.md`](core/level-3-domain-controllers/bugs.md) | Coordena QA de Nível 4, validação JSON/scripts, Templates de Issue e feedback evolutivo |
| **3** | Coordenação (Infra) | `Keymaster` | [`core/level-3-domain-controllers/keymaster.md`](core/level-3-domain-controllers/keymaster.md) | Coordena `allowed_tools` do Nível 4 e autoriza comunicações no barramento `Tank` |
| **3** | Coordenação (Infra) | `Twins` | [`core/level-3-domain-controllers/twins.md`](core/level-3-domain-controllers/twins.md) | Broker multi-provedor opt-in (IDE-agnostic) de modelos externos e cotas de tokens sob `Oracle` + `Trinity` via `Tank` e `Cypher` |
| **3** | Coordenação (Qualidade) | `Mouse` | [`core/level-3-domain-controllers/mouse.md`](core/level-3-domain-controllers/mouse.md) | Crítico construtivo multidimensional (`MUST`/`SHOULD`/`NIT`, evidência `arquivo:linha`, alternativas concretas e *What Works Well*) |
| **3** | Coordenação (Red-Team) | `Swarm` | [`core/level-3-domain-controllers/swarm.md`](core/level-3-domain-controllers/swarm.md) | Agente adversarial sob comando do `Smith`; testa o projeto para encontrar falhas de segurança, casos de borda e pontos de falha |
| **3** | Coordenação (Domínio) | `Niobe` | [`core/level-3-domain-controllers/niobe.md`](core/level-3-domain-controllers/niobe.md) | Coordena entidades de Nível 4 de dados, analytics, BI, normas formais e documentação |
| **3** | Coordenação (Domínio) | `Cypher` | [`core/level-3-domain-controllers/cypher.md`](core/level-3-domain-controllers/cypher.md) | Coordena entidades de Nível 4 de software, APIs, cloud, IA/LLM, bancos, QA e segurança |
| **3** | Coordenação (Domínio) | `Merovingian` | [`core/level-3-domain-controllers/merovingian.md`](core/level-3-domain-controllers/merovingian.md) | Coordena entidades de Nível 4 de entretenimento, design visual, UI/UX, apresentações e narrativa |
| **3** | Coordenação (Domínio) | `Brown` | [`core/level-3-domain-controllers/brown.md`](core/level-3-domain-controllers/brown.md) | Coordena entidades de Nível 4 de publicidade, marketing, jornalismo e propaganda |
| **3** | Coordenação (Domínio) | `Jones` | [`core/level-3-domain-controllers/jones.md`](core/level-3-domain-controllers/jones.md) | Coordena entidades de Nível 4 da área financeira, economia e contabilidade |
| **3** | Coordenação (Domínio) | `Jackson` | [`core/level-3-domain-controllers/jackson.md`](core/level-3-domain-controllers/jackson.md) | Coordena entidades de Nível 4 de ciências gerais e desenvolvimento científico |
| **3** | Coordenação (Domínio) | `Johnson` | [`core/level-3-domain-controllers/johnson.md`](core/level-3-domain-controllers/johnson.md) | Coordena entidades de Nível 4 de gestão de processos e acompanhamento de indicadores |
| **3** | Coordenação (Domínio) | `Thompson` | [`core/level-3-domain-controllers/thompson.md`](core/level-3-domain-controllers/thompson.md) | Coordena entidades de Nível 4 de 3D, CAD, BIM, engenharias (civil, mecânica, segurança, elétrica, hidráulica), arquitetura, urbanismo e design de interiores |

### Mecanismos Reais: Código vs Instrução (Inventário Verificado)

Para total transparência técnica, a tabela abaixo (auditada em [`core/enforcement_inventory.json`](core/enforcement_inventory.json) a cada execução do CI) distingue o que é imposto por **código determinístico** do que depende de **instrução ao modelo**:

| Personagem | Mecanismo Real | IDEs com Enforcement por Código | IDEs Somente por Instrução |
| :--- | :--- | :--- | :--- |
| `Neo` (Nível 0) | Hook `matrix_hook_engine.py` (entrada, saída de ferramentas e `Stop`, modo `fail-closed`, PII por checksum, anti-ofuscação Unicode), `validate_matrix.py`, `neo_mcp_scanner.py` (MCP/SRI), `neo_learning.py` (`eval` + hash SHA-256) | Antigravity, Claude Code, Git Hooks & CI | Cursor, Windsurf, Gemini CLI, Codex |
| `Oracle` (Nível 1) | `oracle_triage()` em `PreInvocation` / `UserPromptSubmit` | Antigravity, Claude Code | Cursor, Windsurf, Gemini CLI, Codex |
| `Architect` (Nível 1) | `organize_catalog.py`, `validate_group()`, `sync_adapters.py`, bloqueio de órfãos | Antigravity, Claude Code, Git Hooks & CI | Cursor, Windsurf, Gemini CLI, Codex |
| `Morpheus` (Nível 2) | `Stop` hook (pós-erro/incidente) + `neo_learning.py` (`review`/`propose`/`approve`) | Antigravity, Claude Code, CLI | Cursor, Windsurf, Gemini CLI, Codex |
| `Trinity` & `Smith` (Nível 2) | Bloqueio de órfãos, validação seção↔controlador, alerta de saída/`deprecate` | Antigravity, Claude Code, Git Hooks & CI | Cursor, Windsurf, Gemini CLI, Codex |
| `Tank`, `Bugs`, `Keymaster` (Nível 3) | Auditoria JSONL, prova de veredito `PASS`/`WARN`/`BLOCK`, `ask` em `core/` e evolução do `Neo` | Antigravity, Claude Code, Git Hooks & CI | Cursor, Windsurf, Gemini CLI, Codex |
| `Niobe`, `Cypher`, `Merovingian`, `Brown`, `Jones`, `Jackson`, `Johnson`, `Thompson` (Nível 3) | Classificador + injeção de diretrizes em código (qualidade semântica guiada pelo modelo) | Antigravity, Claude Code, `organize_catalog.py` | Cursor, Windsurf, Gemini CLI, Codex |

> **Nota de desempenho e limites:** a invocação do motor Python de hooks adiciona cerca de **~100–200 ms** por chamada de ferramenta nas IDEs com hooks ativos. A detecção de *prompt injection* funciona como **alarme heurístico de boa fé**, e o `validate_matrix.py` aceita `--baseline` para adoção gradual em repositórios legados.

---

## Quick Start (3 Passos em Qualquer IDE / Modelo de IA)

### 1. Use este repositório como template e clone localmente
```bash
git clone https://github.com/<seu-usuario>/ARCHMATRIX.git
cd ARCHMATRIX
```

### 2. Valide a estrutura, inventário, aprendizado do Neo e hooks
```bash
python scripts/validate_matrix.py
python scripts/neo_learning.py verify
python scripts/neo_learning.py eval
python scripts/neo_mcp_scanner.py --scan-catalog
python scripts/sync_adapters.py --check
python scripts/test_matrix_hooks.py
python scripts/test_organize_catalog.py
python scripts/test_install_archmatrix.py
python scripts/test_neo_learning.py
python scripts/test_neo_crowdstrike.py
```

### 3. Ative a autonomia dos Níveis 0–3 na sua IDE e organize suas Skills/Agentes

- **Instalação Unificada de Autonomia (Antigravity, Claude Code hooks, Cursor, Gemini CLI, Codex + Git Hooks):**
  ```bash
  # Pré-visualizar o que será configurado na sua IDE e no Git local:
  python scripts/install_archmatrix.py --dry-run

  # Instalar autonomia Níveis 0–3 + verificar funcionamento ao vivo:
  python scripts/install_archmatrix.py

  # Ou instalar autonomia já organizando automaticamente suas skills e agentes em seções:
  python scripts/install_archmatrix.py --organize

  # Opcional: incluir o monitor visual extra (Lumen Monitor, requer Node.js >= 22.5):
  python scripts/install_archmatrix.py --with-lumen-monitor
  # (Use `--skip-lumen-deps` para sincronizar offline sem executar `npm ci --omit=dev`)
  ```
- **Somente ponte Antigravity (plugin `archmatrix-governance` + monitor opcional):**
  ```bash
  python scripts/sync_antigravity_bridge.py --with-lumen-monitor
  ```
  Instala o plugin portável `archmatrix-governance` em `~/.gemini/config/plugins/archmatrix-governance/`, registra o caminho do seu clone em `~/.archmatrix/config.json` e (quando `--with-lumen-monitor` é informado) instala o visualizador óptico `lumen-monitor` em `~/.gemini/config/plugins/lumen-monitor/`.
- **Organização Automática por Contexto e Disciplina (qualquer IDE):**
  ```bash
  # Pré-visualizar a classificação automática sem alterar arquivos:
  python scripts/organize_catalog.py --discover --dry-run
  # Importar de pastas descobertas ou explícitas para seções temáticas em plugins/ e agents/:
  python scripts/organize_catalog.py --discover
  python scripts/organize_catalog.py --source /caminho/suas-skills --reorganize-existing
  ```
- **Adaptadores manuais (Claude Code, Cursor, Windsurf, Gemini CLI, Codex ou Copilot):**
  Consulte [`integrations/universal-adapters/`](integrations/universal-adapters/README.md) caso prefira copiar os arquivos manualmente para um projeto específico.

### Lumen Monitor (Artefato Extra — Acompanhamento Visual)

O ARCHMATRIX inclui em [`integrations/antigravity-plugin/lumen-monitor/`](integrations/antigravity-plugin/lumen-monitor/plugin.json) o artefato opcional **Lumen Monitor**, um painel MCP App interativo para acompanhamento visual em tempo real dentro do Antigravity (`aux_pane` ou `global`):
- **Mapa óptico L0–L4:** exibe o hub `ARCHMATRIX`, os 17 agentes de núcleo (Níveis 0–3), skills/plugins de Nível 4 e faixos de atividade coloridos por comportamento (*recebendo*, *enviando*, *protegendo/bloqueando*).
- **Monitor de tokens e contexto:** acompanha em tempo real o modelo ativo, tokens gastos e ocupação da janela de contexto por atividade.
- **Instalação opcional e segura:** ativado via `--with-lumen-monitor` (requer Node.js >= 22.5 para `dist/server.mjs` e `npm ci --omit=dev`; `hooks/telemetry.mjs` não registra argumentos brutos de shell).

---

## Catálogo Starter Incluído

O **ARCHMATRIX** já vem com 3 seções-modelo em `plugins/` e 3 seções-modelo em `agents/` (1 por controlador Nível 3) prontas para você testar ou substituir pelas suas próprias skills e agentes:

| Seção Temática | Controlador | Skill Starter (`plugins/`) | Agente Starter (`agents/`) |
| :--- | :---: | :--- | :--- |
| `example-data-analytics` | `niobe` | `skill-001` (`data-quality-checklist`) | `agent-001` (`technical-data-analyst`) |
| `example-software-engineering` | `cypher` | `skill-002` (`clean-code-review`) | `agent-002` (`software-engineer`) |
| `example-creative-design` | `merovingian` | `skill-003` (`visual-direction-brief`) | `agent-003` (`creative-director`) |

Consulte [`docs/MIGRATION_GUIDE.md`](docs/MIGRATION_GUIDE.md) para importar suas próprias skills e agentes preservando a estrutura `manifest.json` + `_section.json` + `SECTION_CONTEXT.md` + `_registry.json`.

---

## Estrutura do Repositório

```text
ARCHMATRIX/
├── assets/
│   └── archmatrix-icon.png
├── .github/
│   ├── CODEOWNERS
│   ├── PULL_REQUEST_TEMPLATE.md
│   ├── dependabot.yml
│   ├── ISSUE_TEMPLATE/
│   │   ├── bugs-learning-feedback.yml
│   │   ├── config.yml
│   │   ├── new-entity.yml
│   │   ├── quarantine-incident.yml
│   │   └── safe-research-request.yml
│   └── workflows/
│       └── matrix-guardrails.yml        # CI automático (GitHub Actions)
├── core/
│   ├── enforcement_inventory.json   # Inventário verificável de mecanismos (código vs prompt)
│   ├── level-0-security/            # Neo + neo-knowledge/ (aprendizado seguro aditivo)
│   ├── level-1-orchestration/       # Oracle, Architect
│   ├── level-2-governance/          # Morpheus, Trinity, Smith
│   └── level-3-domain-controllers/  # Tank, Bugs, Keymaster, Niobe, Cypher, Merovingian, Brown, Jones, Jackson, Johnson, Thompson
├── plugins/
│   ├── _registry.json
│   └── <section-slug>/              # _section.json, SECTION_CONTEXT.md, skill-###/
├── agents/
│   ├── _registry.json
│   └── <section-slug>/              # _section.json, SECTION_CONTEXT.md, agent-###/
├── integrations/
│   ├── antigravity-plugin/
│   │   ├── archmatrix-governance/   # Plugin portável com hooks.json + 17 subagentes
│   │   └── lumen-monitor/           # Artefato extra opcional de visualização óptica (MCP App)
│   └── universal-adapters/          # SOURCE.md -> CLAUDE.md, .cursorrules, GEMINI.md, AGENTS.md
├── scripts/
│   ├── install_archmatrix.py        # Instalador unificado de autonomia Níveis 0-3
│   ├── neo_learning.py              # Protocolo seguro Neo <-> Morpheus e Efficacy Lab (`eval`)
│   ├── neo_mcp_scanner.py           # Scanner MCP & catálogo anti-Trojan Source / rug-pull (SRI)
│   ├── organize_catalog.py          # Organizador automático em seções temáticas
│   ├── sync_adapters.py             # Gerador/verificador de fonte única (SOURCE.md)
│   ├── sync_antigravity_bridge.py   # Instalador multi-OS da ponte Antigravity
│   ├── test_install_archmatrix.py   # Suíte de testes do instalador autônomo
│   ├── test_matrix_hooks.py         # Suíte de testes dos hooks (Níveis 0-3)
│   ├── test_neo_crowdstrike.py      # Suíte de defesas CrowdStrike-inspired (PII, Unicode, MCP, fail-closed)
│   ├── test_neo_learning.py         # Suíte de testes Neo <-> Morpheus, inventário e baseline
│   ├── test_organize_catalog.py     # Suíte de testes do organizador de seções
│   └── validate_matrix.py           # Validador estrutural, inventário, baseline e Neo scan
├── docs/
│   ├── ARCHITECTURE.md
│   ├── END_TO_END_EXAMPLE.md
│   ├── MIGRATION_GUIDE.md
│   └── MORPHEUS_EVOLUTION_PROTOCOL.md
├── .gitignore
├── CONTRIBUTING.md
├── LICENSE                          # MIT
├── README.md
├── README.en.md
└── SECURITY.md
```

---

## Documentação e CI

- [Arquitetura ARCHMATRIX](docs/ARCHITECTURE.md)
- [Exemplo Ponta a Ponta (Roteamento → Erro/Incidente → Aprendizado → Veredito)](docs/END_TO_END_EXAMPLE.md)
- [Protocolo de Evolução Contínua (`Morpheus` + `Bugs` + `Neo`)](docs/MORPHEUS_EVOLUTION_PROTOCOL.md)
- [Guia de Migração e Catalogação](docs/MIGRATION_GUIDE.md)
- [Adaptadores Multi-IDE e Multi-LLM](integrations/universal-adapters/README.md)
- [Guia de Contribuição](CONTRIBUTING.md)
- [Política de Segurança e Quarentena](SECURITY.md)

O CI automático do GitHub Actions está ativo em [`.github/workflows/matrix-guardrails.yml`](.github/workflows/matrix-guardrails.yml), executando `scripts/validate_matrix.py` e `scripts/test_matrix_hooks.py` em `push`/`pull_request` para `main` e sob demanda (`workflow_dispatch`).

---

## Licença

Distribuído sob a licença **MIT**. Consulte [`LICENSE`](LICENSE).
