<p align="center">
  <img src="assets/archmatrix-icon.png" alt="ARCHMATRIX — Red Pill Icon" width="160" />
</p>

<p align="center">
  <a href="README.md">🇧🇷 Português</a> | 🇺🇸 English
</p>

# ARCHMATRIX — Open Governance Framework for AI Agents & Skills

![Architecture](https://img.shields.io/badge/Architecture-Levels_0--4-1D76DB)
![Compatibility](https://img.shields.io/badge/Compatible-Multi--IDE_%C2%B7_Multi--LLM-2EA44F)
![Starter Kit](https://img.shields.io/badge/Starter_Kit-3_Skills_%C2%B7_3_Agents-0052CC)
![Controllers](https://img.shields.io/badge/Controllers-8_Domains_%C2%B7_3_Infra-5319E7)
![License](https://img.shields.io/badge/License-MIT-0E8A16)

**ARCHMATRIX** is an open, IDE-agnostic, model-agnostic template repository to **catalog, protect, route with token economy, and continuously evolve** your AI Skills (`plugins/`) and Agents (`agents/`).

> Works with **Antigravity**, **Claude Code**, **Cursor**, **Windsurf**, **VS Code / GitHub Copilot**, **Gemini CLI**, **OpenAI Codex**, and any AI model able to read Markdown/JSON or execute Python scripts.

---

## Hierarchical Architecture (Levels 0 to 4)

- **Level 0 — `Neo` (Entry, Tool-Output & Exit Security):** inspects prompts, tool arguments, tool outputs (indirect prompt injection), `knowledge/`, `scripts/`, and final outputs for anchored secrets, checksum-validated PII (Luhn/CPF/SSN/IBAN), and Unicode obfuscation / Trojan Source; supports configurable `fail-closed` mode, MCP rug-pull scanning (`scripts/neo_mcp_scanner.py`), efficacy benchmarking (`scripts/neo_learning.py eval`), and additive learning under `Morpheus` + `Bugs` + `Trinity` approval and SHA-256 integrity checks (incorporating patterns from CrowdStrike's open-source `falcon-guardian-opencode-collector`, `aws-agentcore-gateway-lambda-interceptor`, `mcpscanner`, `aidr-mcp-proxy`, and `aidr-aiguard-lab`).
- **Level 1 — `Oracle` & `Architect` (Token-Aware Triage & Sections):** routes using lightweight `_registry.json` indexes and organizes entities into thematic context sections (`_section.json` + `SECTION_CONTEXT.md`).
- **Level 2 — `Morpheus`, `Trinity` & `Smith` (Governance & Evolution):** enforces section coherence (`Trinity`), quarantine/rollback (`Smith`), and continuous learning (`Morpheus`) for both Level-4 entities and `Neo`.
- **Level 3 — Coordinators (`Tank`, `Bugs`, `Keymaster`, `Niobe`, `Cypher`, `Merovingian`, `Brown`, `Jones`, `Jackson`, `Johnson`, `Thompson`):** handle audit/state (`Tank`), validation/feedback (`Bugs`), least-privilege/core gates (`Keymaster`), and 8 specialized domains (`niobe` data/BI/docs, `cypher` software/AI/cloud/QA/security, `merovingian` visual design/UI/entertainment, `brown` advertising/marketing/journalism/propaganda, `jones` finance/economics/accounting, `jackson` general sciences & R&D, `johnson` process management & KPIs, `thompson` 3D/CAD/BIM/engineering/architecture/urbanism/interiors).
- **Level 4 — Execution (`plugins/<section>/skill-###`, `agents/<section>/agent-###`).**

### Code-Enforced vs. Prompt-Guided Mechanisms

Backed by [`core/enforcement_inventory.json`](core/enforcement_inventory.json) (verified in CI):

| Role | Real Mechanism | Code-Enforced IDEs | Prompt-Guided Only |
| :--- | :--- | :--- | :--- |
| `Neo` (Level 0) | `matrix_hook_engine.py` (`PreInvocation`, `PreToolUse`, `Stop`), `validate_matrix.py`, `neo_learning.py` | Antigravity, Claude Code (`--format claude`), Git Hooks & CI | Cursor, Windsurf, Gemini CLI, Codex |
| `Oracle` & `Architect` (Level 1) | `oracle_triage()`, `organize_catalog.py`, `validate_group()`, `sync_adapters.py` | Antigravity, Claude Code, Git Hooks & CI | Cursor, Windsurf, Gemini CLI, Codex |
| `Morpheus`, `Trinity`, `Smith` (Level 2) | `Stop` enforcement, `neo_learning.py` triple approval, orphan blocking | Antigravity, Claude Code, Git Hooks & CI | Cursor, Windsurf, Gemini CLI, Codex |
| `Tank`, `Bugs`, `Keymaster` (Level 3) | JSONL audit, `PASS`/`WARN`/`BLOCK` verdict proof, `ask` gates on `core/` & Neo evolution | Antigravity, Claude Code, Git Hooks & CI | Cursor, Windsurf, Gemini CLI, Codex |

> **Latency & limits:** running the Python hook engine adds ~100–200 ms per tool call in hook-enabled IDEs. Regex-based prompt-injection detection is a good-faith heuristic alarm rather than an absolute semantic barrier.

---

## Quick Start

```bash
git clone https://github.com/<your-user>/ARCHMATRIX.git
cd ARCHMATRIX

# 1. Validate integrity, Neo knowledge, adapters, and all test suites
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

# 2. Install Level 0-3 autonomy across detected IDEs + Git hooks (optional: --organize)
python scripts/install_archmatrix.py --dry-run
python scripts/install_archmatrix.py --organize

# 3. Optional extra artifact: install Lumen Monitor visual companion (requires Node.js >= 22.5)
python scripts/install_archmatrix.py --with-lumen-monitor
```

- **Lumen Monitor (Optional Visual Observability Plugin):** bundled at [`integrations/antigravity-plugin/lumen-monitor/`](integrations/antigravity-plugin/lumen-monitor/plugin.json); renders real-time optical graphs of ARCHMATRIX Levels 0–3, Level 4 skills/plugins, activity beams, and token/context metrics inside Antigravity (`aux_pane` / `global`). Use `--skip-lumen-deps` for offline file sync without `npm ci --omit=dev`.

### Gradual Adoption with Baseline (`--baseline`)
To adopt `validate_matrix.py` on an existing repository without fixing all legacy structural issues on day one:
```bash
python scripts/validate_matrix.py --write-baseline .archmatrix-baseline.json
python scripts/validate_matrix.py --baseline .archmatrix-baseline.json
```
Baselined structural findings return `[ARCHMATRIX VERDICT] WARN` (exit `0`), while any **new** structural issue or **any** Neo security violation returns `[ARCHMATRIX VERDICT] BLOCK` (exit `1`).

---

## Documentation
- [Architecture (PT-BR)](docs/ARCHITECTURE.md)
- [End-to-End Walkthrough (PT-BR)](docs/END_TO_END_EXAMPLE.md)
- [Continuous Evolution Protocol — `Morpheus` + `Bugs` + `Neo` (PT-BR)](docs/MORPHEUS_EVOLUTION_PROTOCOL.md)
- [Migration & Cataloging Guide (PT-BR)](docs/MIGRATION_GUIDE.md)
- [Security & Quarantine Policy (PT-BR)](SECURITY.md)

## License
Distributed under the **MIT** License. See [`LICENSE`](LICENSE).
