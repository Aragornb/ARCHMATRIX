<p align="center">
  <img src="assets/archmatrix-icon.png" alt="ARCHMATRIX — Red Pill Icon" width="160" />
</p>

<p align="center">
  <a href="README.md">🇧🇷 Portugu\u00eas</a> | \ud83c\uddfa\ud83c\uddf8 English
</p>

# ARCHMATRIX \u2014 Open Governance Framework for AI Agents & Skills

![Architecture](https://img.shields.io/badge/Architecture-Levels_0--4-1D76DB)
![Compatibility](https://img.shields.io/badge/Compatible-Multi--IDE_%C2%B7_Multi--LLM-2EA44F)
![Starter Kit](https://img.shields.io/badge/Starter_Kit-3_Skills_%C2%B7_3_Agents-0052CC)
![Controllers](https://img.shields.io/badge/Controllers-8_Domains_%C2%B7_3_Infra-531E7)
![License](https://img.shields.io/badge/License-MIT-0E8A16)

**ARCHMATRIX** is an open, IDE-agnostic, model-agnostic template repository to **catalog, protect, route with token economy, and continuously evolve** your AI Skills (`plugins/`) and Agents (`agents/`).

> Works with **Antigravity**, **Claude Code**, **Cursor**, **Windsurf**, **VS Code / GitHub Copilot**, **Gemini CLI**, **OpenAI Codex**, and any AI model able to read Markdown/JSON or execute Python scripts.

> [!IMPORTANT]
> **Keep your projects in separate folders from the ARCHMATRIX repository.** Install ARCHMATRIX in its own folder and open your projects normally in independent directories (`~/.archmatrix/config.json` automatically connects the framework to your environment). Placing working code inside the ARCHMATRIX folder causes searches (`Glob`/`grep`) to scan `core/`, `scripts/`, and `integrations/`, increasing token consumption and potentially colliding with framework files (such as `README.md`).

---

## Why ARCHMATRIX?

- **Security at Entry and Exit (`Neo` \u2014 Level 0):** protects **all agents and skills (Levels 1\u20134)** by auditing prompts, tool arguments, `knowledge/` bases at entry and final results before delivery.
- **Real Token Economy (`Oracle` & `Architect` \u2014 Level 1):** initial routing queries only lightweight indexes (`_registry.json`), without loading full instructions (`SKILL.md` / `AGENT.md`) until choosing exactly the right section and entity to optimize interaction with Level 2.
- **Correct Execution & Continuous Evolution (`Morpheus`, `Trinity` & `Smith` \u2014 Level 2):** enforces scope adherence, quarantine/rollback via Git, and continuous improvement \u2014 **who learns after errors and fixes is the designated Skill or Agent itself** (`knowledge/lessons-learned.md` + `manifest.json`).
- **Thematic Section Organization (`Architect`):** every skill or agent belongs to a thematic section by process similarity (`_section.json` + `SECTION_CONTEXT.md`), keeping correlated context together.
- **Sector Coordination (`Niobe`, `Cypher`, `Merovingian`, `Brown`, `Jones`, `Jackson`, `Johnson`, `Thompson`, `Bugs`, `Tank`, `Keymaster` \u2014 Level 3):** coordinates Level 4 execution across 8 specialized domains, normalizes handoffs, validates `allowed_tools` permissions, and manages Issue Templates for evolutionary feedback.
- **Transversal Connectivity (`Morpheus` & `Architect` \u2194 All Levels):** communicate with Levels 0\u20134 exclusively through the **`Tank` + `Keymaster`** bus.

---

## Hierarchical Architecture (Levels 0 to 4)

```mermaid
flowchart TD
    U["User / Task"] --> NEO_IN["Level 0: Neo (Entry \u2014 Security for All Agents & Skills)"]
    NEO_IN --> L1["Level 1: Oracle & Architect (Optimize interaction with Level 2)"]
    L1 --> L2["Level 2: Morpheus, Trinity & Smith (Enforce correct execution & improvement of Level 4)"]
    L2 --> L3["Level 3: 8 Domain Controllers + Bugs, Tank & Keymaster (Coordinate Level 4)"]
    L3 --> L4["Level 4: Thematic Sections (<section-slug>/skill-### and agent-###)"]
    L4 --> NEO_OUT["Level 0: Neo (Exit \u2014 Final Results Audit)"]
    NEO_OUT --> U

    BUS["Transversal Bus: Tank + Keymaster"]
    L2 <-->|Morpheus| BUS
    L1 <-->|Architect| BUS
    BUS <--> NEO_IN
    BUS <--> L3
    BUS <--> L4
    BUS <--> NEO_OUT
```

---

## Neural Network Visualization

Interactive 3D visualization of the ARCHMATRIX agent graph (Three.js):

[![Neural Network Graph](https://img.shields.io/badge/View-Neural_Network_Graph-9B59B6?style=for-the-badge&logo=graphviz)](integrations/antigravity-plugin/archmatrix-governance/graphify-out/graph.html)

Open [`graph.html`](integrations/antigravity-plugin/archmatrix-governance/graphify-out/graph.html) locally to explore the 3D graph with node filtering by level, controller sidebar, and interactive controls.

---

## Core Agents (Levels 0\u20133)

### Level 0 \u2014 Security (Top of Hierarchy)

#### `Neo` \u2014 Entry & Exit Security Gate
**Specification:** [`core/level-0-security/neo.md`](core/level-0-security/neo.md)

The highest security layer in the MATRIX hierarchy. Neo operates at two absolute gates:

1. **Entry Gate:** before any prompt, tool, script, or knowledge base triggers Levels 1\u20134.
2. **Exit Gate:** before any result produced by Levels 1\u20134 is delivered to the user or promoted to `main`.

**Security Defenses (CrowdStrike-inspired):**
| Defense | Mechanism | Trigger |
|---------|-----------|---------|
| **Fail-Closed** | `ARCHMATRIX_NEO_FAILURE_MODE=closed` | Internal errors, malformed payloads, PII, integrity violation |
| **Post-Tool Injection Guard** | `scan_tool_output()` on every tool return | Indirect prompt injection via tool output |
| **PII Checksum Validation** | Luhn (credit card), Mod-11 (CPF), SSN, ISO 7064 Mod-97 (IBAN) | Any input containing candidate patterns |
| **Unicode Anti-Obfuscation** | NFKD fold, zero-width detection, BiDi controls, Tag smuggling (U+E0000\u2013U+E007F) | Any string containing invisible/control characters |
| **Secret Detection** | Regex-based: AWS keys, API keys (`sk-...`, `mr-...`), GitHub tokens, OpenAI keys, Google keys, Stripe keys, PEM | Any input with secret patterns |
| **Destructive Command Gate** | Semantic detection of `rm -rf`, `format /Q`, `diskpart`, `wipefs`, pipe-to-shell | Shell tool arguments |
| **Core/ Protection** | Traversal guard + case-swap guard | Any write to `core/` directory |
| **L4 Entity Protection** | Orphan detection + lifecycle check | Any write/delete to `plugins/`/`agents/` |
| **Commit Message Audit** | No destructive command examples in commit messages | All git commit messages |
| **Bypass Logging** | JSONL log of all pre-commit bypasses | `ARCHMATRIX_ALLOW_CORE_COMMIT=1` |

**Safe Learning Protocol:** Evolves with `Morpheus` + `Bugs` + `Trinity` through `scripts/neo_learning.py` and `core/level-0-security/neo-knowledge/` (`learned_signatures.json`, `neo_manifest.json`, `lessons-learned.md`) under 7 invariants: monotonicity, SHA-256 cryptographic integrity, anti-ReDoS pattern safety, precision (positive/negative/zero-false-sample requirements), zero real secrets stored, triple approval with Keymaster clearance, and strict writing (incidents record only fingerprint, never raw secrets).

---

### Level 1 \u2014 Orchestration & Optimization

#### `Oracle` \u2014 Token-Aware Triage & Routing
**Specification:** [`core/level-1-orchestration/oracle.md`](core/level-1-orchestration/oracle.md)

Acts after `Neo` at entry. Classifies activity type, selects the appropriate Mangaba Router model, decides `single` vs `parallel` execution, and injects only relevant rules. Optimizes token economy by loading context only when necessary.

**Context Tier Strategy:**
| Tier | Context Loaded | Token Cost | When Used |
|------|---------------|------------|-----------|
| `full` | All relevant SKILL.md/AGENT.md + rules | High | Security, deployment, destructive ops |
| `minimal` | Only controller guidelines | Low | Routine tasks, simple queries |

**Implementation:** `context_router.py` (269 lines) \u2014 keyword triage with pre-computed heavy/light indices, scoring, and fail-closed defaults.

#### `Architect` \u2014 Thematic Section Manager
**Specification:** [`core/level-1-orchestration/architect.md`](core/level-1-orchestration/architect.md)

Allocates/creates thematic sections and updates `_registry.json`. Connected to all levels via `Tank` + `Keymaster`.

**Section Allocation Rules:**
- No `skill-###` or `agent-###` can live loose in `plugins/` or `agents/` root
- If a compatible section exists (by process, theme, and domain controller), the entity is allocated there
- Otherwise, `Architect` creates a new section in `kebab-case` with `_section.json` and `SECTION_CONTEXT.md`
- Auto-organization: `python scripts/organize_catalog.py` discovers local skills/agents, audits secrets with `Neo`, and allocates each entity to the correlated thematic section

---

### Level 2 \u2014 Governance & Evolution

#### `Morpheus` \u2014 Continuous Learning Mentor
**Specification:** [`core/level-2-governance/morpheus.md`](core/level-2-governance/morpheus.md)

Forces improvement of Level 4 entities, researches safe sources with external audit, and connects via `Tank` + `Keymaster`.

**Learning Protocol:**
- Forces `lessons-learned.md` entries after errors or feedback
- Records lessons with **Contrast Evidence** (before vs. after) in the Harness\u00b2 extension protocol
- Manages `runs.jsonl` reflection notes with adoption status
- Runs `neo_learning.py` (`review`/`propose`/`approve`/`eval`) for Neo's safe evolution
- Safe research: no external network, isolated execution, safe values only

#### `Trinity` \u2014 Scope & Behavior Fiscal
**Specification:** [`core/level-2-governance/trinity.md`](core/level-2-governance/trinity.md)

Enforces correct execution, thematic adherence, and guardrails over Level 4. Detects scope creep, blocks out-of-scope requests, and validates section\u2194controller matching.

**Enforcement Mechanisms:**
- Orphan path blocking (prevents writing to unregistered entities)
- Section\u2194controller validation (ensures entities belong to their assigned section)
- Scope drift detection (flags when tasks exceed declared purpose)
- Lifecycle enforcement (prevents operations on deprecated entities)

#### `Smith` \u2014 Containment, Rollback & Quarantine
**Specification:** [`core/level-2-governance/smith.md`](core/level-2-governance/smith.md)

Executes containment, Git-based rollback, and quarantine on Level 4 entities triggered by `Neo`/`Trinity`.

**Actions:**
- Isolates compromised entities
- Reverts problematic changes via Git
- Creates quarantine branches for investigation
- Manages entity status transitions: `active` \u2192 `quarantine` \u2192 `deprecated`

---

### Level 3 \u2014 Domain Coordinators & Infrastructure

#### Infrastructure Coordinators

| Controller | Role | Key Responsibilities |
|------------|------|---------------------|
| **`Tank`** | State & Handoff Coordination | Manages session state, `Handoff.md`, compression (40%/60%), SIPOC payloads, transversal bus for `Morpheus`/`Architect` |
| **`Bugs`** | QA & Evolutional Feedback | Captures failures, verifies pre-production tests, issues technical feedback; manages Issue Templates; validates `PASS`/`WARN`/`BLOCK` verdicts |
| **`Keymaster`** | Permissions, Keys & Clearance | Validates `allowed_tools`, protects `core/`, authorizes communications on the `Tank` bus, manages model quotas |
| **`Twins`** | Multi-Provider Broker | Opt-in (IDE-agnostic) broker of external models and token quotas under `Oracle` + `Trinity` via `Tank` and `Cypher` |

#### Domain Controllers (8 Specialized Domains)

| Controller | Domain | Coordination Focus |
|------------|--------|-------------------|
| **`Niobe`** | Data, Analytics, BI, SQL/BigQuery, formal norms, documentation | Analytical rigor, data traceability, SQL contracts (T&M with NTE, PCO\u2013CO), claim prevention |
| **`Cypher`** | Software engineering, AI/LLM, automation, APIs, cloud/deploy, databases, QA, security | Modular code, strict typing, Ponytail discipline (minimal complete change, zero bloat), Scrum 2020/hybrid, SOA/ESB/BPMS architecture, versioned rules, pre-production tests |
| **`Merovingian`** | Creative, visual design, presentations, UI/UX aesthetics, narrative, entertainment, media | Aesthetic coherence with Unslop standard (quiet chrome, authorial direction), iterative flow without excessive bureaucracy, anti-scope-creep |
| **`Brown`** | Advertising, marketing, journalism, propaganda | Factual verification, neutrality on controversial topics, stakeholder management (4 flows), scope creep blocking |
| **`Jones`** | Finance, economics, accounting | Numeric precision, explicit assumptions, EVM (CPI/SPI), VE/TVD, silent reserves, cost history integrity |
| **`Jackson`** | General sciences (physics, chemistry, biology, bioinformatics), scientific development | Methodological rigor (iterative Three Points/Monte Carlo/cause-root), primary sources, radical transparency on deviations |
| **`Johnson`** | Process management (BPM/BPMN, Lean, Six Sigma), KPI tracking (KPIs, OKRs, SLAs) | End-to-end BPM CBOK (AS-IS\u2192TO-BE, outside-in), process owner, minimal handoffs, formula, baseline, target, PDCA |
| **`Thompson`** | 3D models, CAD, BIM methodology, engineering projects (civil, mechanical, safety, electrical, hydraulic), Architecture, Urbanism, Interior Design | Explicit units, Hard/ICAT/ICD interfaces, PDRI, VE/TVD, PCO\u2192CO, normative compliance |

#### Quality & Security Coordinators

| Controller | Role | Description |
|------------|------|-------------|
| **`Mouse`** | Multi-Dimensional Critic | Constructive criticism across dimensions (`MUST`/`SHOULD`/`NIT`, `arquivo:linha` evidence, concrete alternatives, and *What Works Well*) |
| **`Swarm`** | Adversarial Red-Team | Adversarial agent under `Smith`'s command; tests the project to find security flaws, edge cases, and failure points |

---

## Skills Catalog

### Starter Skills (Included)

| Section | Controller | Skill | Description |
|---------|-----------|-------|-------------|
| `example-data-analytics` | `niobe` | `skill-001` (`data-quality-checklist`) | Data quality validation checklist for analytics pipelines |
| `example-software-engineering` | `cypher` | `skill-002` (`clean-code-review`) | Clean code review with Ponytail discipline and pre-production test verification |
| `example-creative-design` | `merovingian` | `skill-003` (`visual-direction-brief`) | Visual direction brief for creative projects |

### Domain Skills (Pre-Built)

| Section | Skill | Description |
|---------|-------|-------------|
| `bim-coordination` | `skill-004` | BIM coordination workflow with IFC validation and clash detection |
| `mep-coordination` | `skill-005` | MEP (Mechanical, Electrical, Plumbing) coordination with system clash analysis |
| `structural-calc` | `skill-006` | Structural calculations with explicit units, Hard/ICAT/ICD interfaces, PDRI |
| `hvac-loads` | `skill-007` | HVAC load calculations with ASHRAE methodology |
| `ifc-bim-authoring` | `skill-008` | IFC/BIM authoring with schema validation |
| `ifc-quantities` | `skill-009` | IFC quantity takeoff with measurement traceability |
| `financial-audit` | `skill-010` | Financial audit with EVM verification, silent reserve management, numeric precision |
| `red-team-ops` | `skill-011` | Red team operations with adversarial testing protocols |

### Learning & Coordination Skills

| Skill | Description |
|-------|-------------|
| `matrix-learning-protocol` | Harness\u00b2-style learning protocol with Contrast Evidence, reflection notes in `runs.jsonl`, and efficacy measurement |
| `matrix-parallel-dispatch` | Fan-Out / Fan-In parallel task orchestration via `detect_parallel_tracks()` |
| `matrix-safe-research` | Safe external research with no-network isolation, safe values, and source auditing |
| `handoff` | `Handoff.md` management for session start/creation/project open |

### Design & Quality Skills (Harness\u00b2 Extended)

| Section | Skill | Description |
|---------|-------|-------------|
| `example-creative-design` | `skill-004` (`design-delivery-gate`) | **Delivery Gate** combining anti-slop hard gates + taste-skill design rules + impeccable commands + hallmark validation. Includes: Hard Gate Checklist (10 anti-slop rules), 10 taste-skill design rules, 24 impeccable design commands, Liveliness Dials (ENERGY/RHYTHM/MOTION 1\u20133), Floor/Reflex/Finish validation workflow |
| `example-creative-design` | `skill-005` (`text-humanization`) | **Anti-AI-Writing Filter** implementing 26 human writing patterns from 6 groups: Staging (5 patterns), Rhythm by Rule (6 patterns), Anti-Inflation (7 patterns), Plain Formatting (2 rules), No Chat Residue (4 cleanups), Right Reader (1 rule). Preserves facts/numbers/quotes as invariants |

---

## Framework Pipeline & Hook Sequence

ARCHMATRIX processes every interaction through a deterministic pipeline:

```
User/Task
  \u2502
  \u2576
  \u25bc
\u250c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2510
\u2502 L0 \u2014 Neo (Entry)     \u2502 Security gate: secrets, PII, injection,   \u2502
\u2502                       \u2502 Unicode obfuscation, destructive commands \u2502
\u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u253c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2518
                           \u2502 approved \u2192
                           \u2576
\u250c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2510
\u2502 L1 \u2014 Oracle + Architect  \u2502 Triage, routing, token economy,      \u2502
\u2502                            \u2502 section allocation, context tier     \u2502
\u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u253c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2518
                           \u2502 optimized context \u2192
                           \u2576
\u250c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2510
\u2502 L2 \u2014 Morpheus + Trinity  \u2502 Scope enforcement, rollback,          \u2502
\u2502    + Smith                 \u2502 continuous learning                  \u2502
\u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u253c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2518
                           \u2502 scoped task \u2192
                           \u2576
\u250c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2510
\u2502 L3 \u2014 Domain Controllers \u2502 Handoff coordination, QA,              \u2502
\u2502    (Niobe/Cypher/.../Tank) \u2502 permissions, feedback, domain rules  \u2502
\u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u253c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2518
                           \u2502 coordinated task \u2192
                           \u2576
\u250c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2510
\u2502 L4 \u2014 Execution          \u2502 Section-level skills & agents         \u2502
\u2502                         \u2502 perform the actual work                \u2502
\u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u253c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2518
                           \u2502 result \u2192
                           \u2576
\u250c\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2510
\u2502 L0 \u2014 Neo (Exit)        \u2502 Final audit: no secrets, PII, or      \u2502
\u2502                         \u2502 injection in output before delivery    \u2502
\u2514\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2518
```

**Full pipeline reference:** [FRAMEWORK_PIPELINE.md](docs/FRAMEWORK_PIPELINE.md)

---

## Quick Start (3 Steps in Any IDE / AI Model)

### 1. Use this repository as a template and clone locally
```bash
git clone https://github.com/<your-user>/ARCHMATRIX.git
cd ARCHMATRIX
```

### 2. Validate structure, inventory, Neo knowledge, and hooks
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

### 3. Activate Levels 0\u20133 Autonomy in Your IDE and Organize Your Skills/Agents

- **Unified Autonomy Installation (Antigravity, Claude Code hooks, Cursor, Gemini CLI, Codex + Git Hooks):**
  ```bash
  # Preview what will be configured in your IDE and Git locally:
  python scripts/install_archmatrix.py --dry-run

  # Install Levels 0\u20133 autonomy + verify live functioning:
  python scripts/install_archmatrix.py

  # Or install autonomy while automatically organizing your skills and agents into sections:
  python scripts/install_archmatrix.py --organize

  # Optional: include the extra visual monitor (Lumen Monitor, requires Node.js >= 22.5):
  python scripts/install_archmatrix.py --with-lumen-monitor
  # (Use `--skip-lumen-deps` for offline sync without running `npm ci --omit=dev`)
  ```

- **Antigravity Bridge Only** (portable `archmatrix-governance` plugin + optional monitor):
  ```bash
  python scripts/sync_antigravity_bridge.py --with-lumen-monitor
  ```
  Installs the portable `archmatrix-governance` plugin in `~/.gemini/config/plugins/archmatrix-governance/`, registers your clone path in `~/.archmatrix/config.json`, and (when `--with-lumen-monitor` is provided) installs the `lumen-monitor` visual viewer in `~/.gemini/config/plugins/lumen-monitor/`.

- **Automatic Thematic Organization** (any IDE):
  ```bash
  # Preview automatic classification without modifying files:
  python scripts/organize_catalog.py --discover --dry-run
  # Import discovered or explicit sources into thematic sections:
  python scripts/organize_catalog.py --discover
  python scripts/organize_catalog.py --source /path/to/your-skills --reorganize-existing
  ```

- **Manual Adapters** (Claude Code, Cursor, Windsurf, Gemini CLI, Codex, or Copilot):
  See [`integrations/universal-adapters/`](integrations/universal-adapters/README.md) if you prefer to copy files manually for a specific project.

### Lumen Monitor (Optional Extra Artifact \u2014 Visual Monitoring)

ARCHMATRIX includes the optional **Lumen Monitor** artifact at [`integrations/antigravity-plugin/lumen-monitor/`](integrations/antigravity-plugin/lumen-monitor/plugin.json), an interactive MCP App dashboard for real-time visual monitoring within Antigravity (`aux_pane` or `global`):

- **L0\u2013L4 Optical Map:** displays the `ARCHMATRIX` hub, 17 core agents (Levels 0\u20133), Level 4 skills/plugins, and colored activity beams (*receiving*, *sending*, *protecting/blocking*).
- **Token & Context Monitor:** track in real-time the active model, tokens spent, and context window occupancy per activity.
- **Safe optional installation:** activated via `--with-lumen-monitor` (requires Node.js >= 22.5 for `dist/server.mjs` and `npm ci --omit=dev`; `hooks/telemetry.mjs` does not record raw shell arguments).

---

## Personal AI Assistant Integration (OpenJarvis)

ARCHMATRIX supports integration with **OpenJarvis** ([`open-jarvis/openjarvis`](https://github.com/open-jarvis/openjarvis)), a personal assistant framework built with Python + Rust + Tauri + Ollama, to extend autonomous task execution:

| OpenJarvis Feature | ARCHMATRIX Integration |
|-------------------|----------------------|
| 8 native agents (morning_digest, deep_research, operative, ...) | Each agent maps to an ARCHMATRIX L4 skill under the appropriate domain controller |
| 3 modes (on-demand, scheduled, continuous) | Scheduled/continuous modes coordinate through `Tank` handoff + `Keymaster` permission gates |
| Local Ollama execution | Routes through Mangaba Router MCP for model selection; local Ollama as fallback |
| Skills catalog | Imported via `organize_catalog.py` into thematic sections |
| Local learning loop | Feeds into `Morpheus` learning protocol + `neo_learning.py` efficacy lab |
| Privacy by default | Aligns with `Neo` security gate (no secrets, PII protection) |
| Energy/FLOPs/latency/price evaluation | Complements `Oracle` token economy with hardware-level metrics |

**Setup:** Clone `open-jarvis` alongside ARCHMATRIX and use `organize_catalog.py --source <open-jarvis-skills-path>` to import its skills into the ARCHMATRIX catalog.

---

## Repository Structure

```text
ARCHMATRIX/
\u251c\u2500\u2500 assets/
\u2502   \u2514\u2500\u2500 archmatrix-icon.png
\u251c\u2500\u2500 .github/
\u2502   \u251c\u2500\u2500 CODEOWNERS
\u2502   \u251c\u2500\u2500 PULL_REQUEST_TEMPLATE.md
\u2502   \u251c\u2500\u2500 dependabot.yml
\u2502   \u251c\u2500\u2500 ISSUE_TEMPLATE/
\u2502   \u2502   \u251c\u2500\u2500 bugs-learning-feedback.yml
\u2502   \u2502   \u251c\u2500\u2500 config.yml
\u2502   \u2502   \u251c\u2500\u2500 new-entity.yml
\u2502   \u2502   \u251c\u2500\u2500 quarantine-incident.yml
\u2502   \u2502   \u2514\u2500\u2500 safe-research-request.yml
\u2502   \u2514\u2500\u2500 workflows/
\u2502       \u2514\u2500\u2500 matrix-guardrails.yml        # Auto CI (GitHub Actions)
\u251c\u2500\u2500 core/
\u2502   \u251c\u2500\u2500 enforcement_inventory.json   # Verifiable mechanism inventory (code vs prompt)
\u2502   \u251c\u2500\u2500 level-0-security/            # Neo + neo-knowledge/ (safe additive learning)
\u2502   \u251c\u2500\u2500 level-1-orchestration/       # Oracle, Architect
\u2502   \u251c\u2500\u2500 level-2-governance/          # Morpheus, Trinity, Smith
\u2502   \u2514\u2500\u2500 level-3-domain-controllers/  # Tank, Bugs, Keymaster, Niobe, Cypher, Merovingian, Brown, Jones, Jackson, Johnson, Thompson
\u251c\u2500\u2500 plugins/
\u2502   \u251c\u2500\u2500 _registry.json
\u2502   \u2514\u2500\u2500 <section-slug>/              # _section.json, SECTION_CONTEXT.md, skill-###/
\u251c\u2500\u2500 agents/
\u2502   \u251c\u2500\u2500 _registry.json
\u2502   \u2514\u2500\u2500 <section-slug>/              # _section.json, SECTION_CONTEXT.md, agent-###/
\u251c\u2500\u2500 integrations/
\u2502   \u251c\u2500\u2500 antigravity-plugin/
\u2502   \u2502   \u251c\u2500\u2500 archmatrix-governance/   # Portable plugin with hooks.json + 17 subagents
\u2502   \u2502   \u2514\u2500\u2500 lumen-monitor/           # Optional extra visual observability artifact (MCP App)
\u2502   \u2514\u2500\u2500 universal-adapters/          # SOURCE.md -> CLAUDE.md, .cursorrules, GEMINI.md, AGENTS.md
\u251c\u2500\u2500 scripts/
\u2502   \u251c\u2500\u2500 install_archmatrix.py        # Unified installer for Levels 0\u20133 autonomy
\u2502   \u251c\u2500\u2500 neo_learning.py              # Safe Neo <-> Morpheus protocol & Efficacy Lab (`eval`)
\u2502   \u251c\u2500\u2500 neo_mcp_scanner.py           # MCP scanner & anti-Trojan Source / rug-pull catalog (SRI)
\u2502   \u251c\u2500\u2500 organize_catalog.py          # Automatic organizer into thematic sections
\u2502   \u251c\u2500\u2500 sync_adapters.py             # Single-source generator/verifier (SOURCE.md)
\u2502   \u251c\u2500\u2500 sync_antigravity_bridge.py   # Multi-OS Antigravity bridge installer
\u2502   \u251c\u2500\u2500 test_install_archmatrix.py   # Autonomy installer test suite
\u2502   \u251c\u2500\u2500 test_matrix_hooks.py         # Hooks (Levels 0\u20133) test suite
\u2502   \u251c\u2500\u2500 test_neo_crowdstrike.py      # CrowdStrike-inspired defenses test suite
\u2502   \u251c\u2500\u2500 test_neo_learning.py         # Neo <-> Morpheus, inventory & baseline tests
\u2502   \u251c\u2500\u2500 test_organize_catalog.py     # Section organizer test suite
\u2502   \u2514\u2500\u2500 validate_matrix.py           # Structural validator, inventory, baseline & Neo scan
\u251c\u2500\u2500 docs/
\u2502   \u251c\u2500\u2500 ARCHITECTURE.md
\u2502   \u251c\u2500\u2500 END_TO_END_EXAMPLE.md
\u2502   \u251c\u2500\u2500 FRAMEWORK_PIPELINE.md        # Hook sequence & L0\u2013L4 pipeline reference
\u2502   \u251c\u2500\u2500 MIGRATION_GUIDE.md
\u2502   \u2514\u2500\u2500 MORPHEUS_EVOLUTION_PROTOCOL.md
\u251c\u2500\u2500 .gitignore
\u251c\u2500\u2500 CONTRIBUTING.md
\u251c\u2500\u2500 LICENSE                          # MIT
\u251c\u2500\u2500 README.md
\u251c\u2500\u2500 README.en.md
\u2514\u2500\u2500 SECURITY.md
```

---

## Documentation

- [ARCHMATRIX Architecture](docs/ARCHITECTURE.md)
- [End-to-End Example (Routing \u2192 Error/Incident \u2192 Learning \u2192 Verdict)](docs/END_TO_END_EXAMPLE.md)
- [Continuous Evolution Protocol (`Morpheus` + `Bugs` + `Neo`)](docs/MORPHEUS_EVOLUTION_PROTOCOL.md)
- [Migration & Cataloging Guide](docs/MIGRATION_GUIDE.md)
- [Framework Pipeline & Hook Sequence](docs/FRAMEWORK_PIPELINE.md)
- [Multi-IDE & Multi-LLM Adapters](integrations/universal-adapters/README.md)
- [Contribution Guide](CONTRIBUTING.md)
- [Security & Quarantine Policy](SECURITY.md)

The automatic GitHub Actions CI is active at [`.github/workflows/matrix-guardrails.yml`](.github/workflows/matrix-guardrails.yml), running `scripts/validate_matrix.py` and `scripts/test_matrix_hooks.py` on `push`/`pull_request` to `main` and on demand (`workflow_dispatch`).

---

## Performance & Limits

- The Python hook engine invocation adds approximately **100\u2013200 ms** per tool call on IDEs with hooks active.
- Oracle L1 triage: approximately **50 ms** (keyword scoring, no file reads).
- Neo L0 detection: approximately **100 ms** (regex batch, no network).
- Prompt injection detection works as a **good-faith heuristic alarm**, not an absolute semantic barrier.
- `validate_matrix.py` accepts `--baseline` for gradual adoption on legacy repositories.

---

## Gradual Adoption with Baseline (`--baseline`)

To adopt `validate_matrix.py` on an existing repository without fixing all legacy structural issues on day one:

```bash
python scripts/validate_matrix.py --write-baseline .archmatrix-baseline.json
python scripts/validate_matrix.py --baseline .archmatrix-baseline.json
```

Baselined structural findings return `[ARCHMATRIX VERDICT] WARN` (exit `0`), while any **new** structural issue or **any** Neo security violation returns `[ARCHMATRIX VERDICT] BLOCK` (exit `1`).

---

## License

Distributed under the **MIT** License. See [`LICENSE`](LICENSE).
