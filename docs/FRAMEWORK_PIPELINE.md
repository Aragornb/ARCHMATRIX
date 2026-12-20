# ARCHMATRIX — Framework Pipeline & Hook Sequence

> Complete reference of the ARCHMATRIX governance framework: hook event flow, L0→L4 agent pipeline, data contracts, and execution paths.

---

## 1. Overview

ARCHMATRIX is a **model-agnostic, IDE-agnostic** governance framework that wraps every AI agent interaction in a 5-layer hierarchy (Níveis 0–4). Each layer has a defined responsibility, enforcement mechanism (deterministic code or model instruction), and data contract.

```
User/Task
  │
  ▼
┌─────────────────────────────────────────────────────────┐
│  L0 — Neo (Entry)   │ Security gate: secrets, PII,     │
│                     │ injection, Unicode obfuscation    │
└──────────┬──────────┘
           │ approved →
           ▼
┌─────────────────────────────────────────────────────────┐
│  L1 — Oracle + Architect│ Triage, routing, token         │
│                         │ economy, section allocation    │
└──────────┬──────────────────────────────────────────────┘
           │ optimized context →
           ▼
┌─────────────────────────────────────────────────────────┐
│  L2 — Morpheus + Trinity + Smith│ Scope enforcement,     │
│                                 │ rollback, continuous    │
│                                 │ learning                │
└──────────┬──────────────────────────────────────────────┘
           │ scoped task →
           ▼
┌─────────────────────────────────────────────────────────┐
│  L3 — Domain Controllers│ Handoff coordination, QA,      │
│   (Niobe/Cypher/Merovingian/.../Tank/Bugs/Keymaster) │   │ permissions, feedback  │
└──────────┬──────────────────────────────────────────────┘
           │ coordinated task →
           ▼
┌─────────────────────────────────────────────────────────┐
│  L4 — Execution│ Section-level skills (skill-###) and   │
│                 │ agents (agent-###) perform the actual  │
│                 │ work                                    │
└──────────┬──────────────────────────────────────────────┘
           │ result →
           ▼
┌─────────────────────────────────────────────────────────┐
│  L0 — Neo (Exit)  │ Final audit: no secrets, PII, or    │
│                    │ injection in output before delivery │
└─────────────────────────────────────────────────────────┘
```

**Transversal Bus:** `Tank` + `Keymaster` connect L1 (Architect), L2 (Morpheus), L3, L4, and both L0 gates bidirectionally.

---

## 2. Hook Engine Event Flow

The hook engine (`matrix_hook_engine.py`) is the **entry point** for all IDE-integrated execution. It receives events from the IDE (Antigravity, Claude Code, Cursor, etc.) and dispatches them through the governance layers.

### 2.1 Event Types

| Event | IDE Hook | When Fired |
|-------|----------|------------|
| `session-start` | Pre-session | When a new AI session begins |
| `pre-invocation` | Pre-LLM call | Before the model generates a response |
| `pre-tool-use` | Pre-tool execution | Before any tool (write, shell, etc.) runs |
| `post-tool-use` | Post-tool execution | After a tool returns its result |
| `stop` | Session end | When the model finishes (Stop event) |

### 2.2 Event Processing Pipeline

```
IDE Event
  │
  ▼
┌─────────────────────────────┐
│ matrix_hook_engine.py       │
│ (Facade: 548 lines)         │
│                             │
│ 1. Resolve matrix root     │
│ 2. Detect event type       │
│ 3. Load context (cached)   │
│ 4. Dispatch to handler     │
└──────────┬──────────────────┘
           │
           ▼
┌─────────────────────────────┐
│ hook_dispatch.py            │
│ (Orchestration: ~2500 lin) │
│                             │
│ ┌─────────────────────────┐│
│ │ L0: Neo (Entry)         ││  ← neo_detectors.py (641 lin)
│ │ - Secret detection      ││
│ │ - PII checksum validation││
│ │ - Unicode obfuscation   ││
│ │ - Injection heuristics  ││
│ │ - Destructive cmd gates ││
│ │ - Core/ & L4 protection ││
│ └──────────┬──────────────┘│
│            │                │
│            ▼                │
│ ┌─────────────────────────┐│
│ │ L1: Oracle              ││  ← context_router.py (269 lin)
│ │ - Event classification  ││
│ │ - Keyword triage        ││
│ │ - Context tier selection││
│ │ - Rule injection        ││
│ └──────────┬──────────────┘│
│            │                │
│ ┌─────────────────────────┐│
│ │ L2: Trinity             ││
│ │ - Scope enforcement     ││
│ │ - Orphan detection      ││
│ │ - Section validation    ││
│ └──────────┬──────────────┘│
│            │                │
│ ┌─────────────────────────┐│
│ │ L3: Controller          ││
│ │ - Domain guidelines     ││
│ │ - Tool authorization    ││
│ │ - Handoff coordination  ││
│ └──────────┬──────────────┘│
│            │                │
│ ┌─────────────────────────┐│
│ │ L4: Execute             ││
│ │ - Run the tool/call     ││
│ └──────────┬──────────────┘│
│            │                │
│ ┌─────────────────────────┐│
│ │ L0: Neo (Exit)          ││
│ │ - Output scan           ││
│ │ - Secret redaction      ││
│ │ - PII redaction         ││
│ │ - Injection check       ││
│ └──────────┬──────────────┘│
└───────────┬┴────────────────┘
            │
            ▼
    decision: "continue" | "deny"
    reason: <string>
```

### 2.3 Neo L0 — Entry Gate (Detailed)

The Neo entry gate runs **before** any tool execution or model invocation. It operates in **fail-closed** mode by default.

```
Input: prompt + tool_args + file_paths
  │
  ├─ 1. Unicode Normalization
  │   ├─ NFKD fold → ASCII comparison
  │   ├─ Zero-width chars (U+200B, U+200C, U+200D, U+FEFF)
  │   ├─ Tag smuggling (U+E0000–U+E007F)
  │   └─ BiDi controls (U+202A–U+202E, U+2066–U+2069)
  │
  ├─ 2. Secret Detection (regex-based)
  │   ├─ AWS keys (AKIA + 16 chars, 40-char secret)
  │   ├─ Generic API keys (sk-..., mr-..., sk-proj-...)
  │   ├─ GitHub tokens (ghp_, github_pat_, xoxb-)
  │   ├─ OpenAI keys (sk-ant-...)
  │   ├─ Google keys (AIza...)
  │   ├─ Stripe keys (sk_live_...)
  │   └─ PEM certificates
  │
  ├─ 3. PII Checksum Validation
  │   ├─ Credit card → Luhn algorithm
  │   ├─ CPF (Brazil) → Mod-11
  │   ├─ SSN (US) → format + range check
  │   └─ IBAN → ISO 7064 Mod-97
  │
  ├─ 4. Learned Signatures
  │   ├─ Load from neo-knowledge/learned_signatures.json
  │   ├─ Verify SHA-256 integrity (git HEAD anchor)
  │   ├─ Anti-ReDoS guard: no nested quantifiers
  │   └─ Max 256 chars per pattern, 4096 chars input cap
  │
  ├─ 5. Destructive Command Gates
  │   ├─ rm -rf / → DENY (recursive + force)
  │   ├─ del /fs /q → DENY
  │   ├─ Remove-Item -Recurse -Force → DENY
  │   ├─ format /Q /FS → DENY
  │   ├─ diskpart → DENY
  │   ├─ pipe to sh/bash → DENY
  │   ├─ wipefs / shred / mkfs → DENY
  │   └─ dd if=/dev/ → DENY
  │
  ├─ 6. Core/ & L4 Entity Protection
  │   ├─ Shell commands touching core/ → ASK
  │   ├─ Write to core/ → DENY (traversal + case-swap guards)
  │   ├─ Delete L4 entities → ASK + flag Smith
  │   └─ Delete .gemini/config/plugins → DENY
  │
  ├─ 7. Injection Heuristics
  │   ├─ Prompt-like patterns in tool args
  │   ├─ Multi-language injection (PT/EN/ES/FR)
  │   └─ Context-switching commands
  │
  ▼
Output: {"decision": "continue" | "deny", "reason": "..."}
```

### 2.4 Oracle L1 — Context Router

The Oracle classifies each event and determines how much context to inject:

```
Input: event payload (prompt, tool_name, tool_args, transcript_path)
  │
  ├─ 1. Tokenize prompt (NFKD fold, strip stopwords)
  │
  ├─ 2. Keyword matching (pre-computed indices)
  │   ├─ Heavy keywords → security, risk, deploy, destroy
  │   ├─ Light keywords → code, fix, test, review
  │   └─ Domain keywords → niobe/cypher/merovingian/...
  │
  ├─ 3. Score calculation
  │   ├─ security_score → full context if ≥ threshold
  │   ├─ domain_match → controller guidelines
  │   └─ tool_risk → write/shell tools get extra scrutiny
  │
  ├─ 4. Context tier decision
  │   ├─ "full" → inject all relevant rules
  │   └─ "minimal" → inject only controller guidelines
  │
  ▼
Output: {
  "context_tier": "full" | "minimal",
  "rules_to_inject": [...],
  "reason": "...",
  "domain_controller": "cypher" | "niobe" | ...
}
```

### 2.5 Trinity L2 — Scope Enforcement

```
Input: optimized context + target path
  │
  ├─ 1. Orphan detection
  │   └─ Is the target path under plugins/ or agents/
  │      but NOT under a valid section/skill-###?
  │
  ├─ 2. Section validation
  │   └─ Does the entity's manifest section match
  │      the controller's domain?
  │
  ├─ 3. Lifecycle check
  │   └─ Is the entity status "active" (not "deprecated")?
  │
  ▼
Output: {"scope_valid": bool, "action": "proceed" | "flag_smith"}
```

### 2.6 L3 — Controller Guidelines

Each domain controller injects semantic quality guidelines:

| Controller | Domain | Guidelines Injected |
|------------|--------|-------------------|
| `niobe` | Data/Analytics/BI | Rigor, traceability, formal norms |
| `cypher` | Software/APIs/Cloud | Modularity, typing, Ponytail, Scrum, tests |
| `merovingian` | Design/UI/Creative | Aesthetic coherence, Unslop flow, anti-scope-creep |
| `brown` | Advertising/Marketing | Factual verification, neutrality, stakeholder mgmt |
| `jones` | Finance/Accounting | Numeric precision, EVM, silent reserves |
| `jackson` | Sciences | Methodological rigor, primary sources, transparency |
| `johnson` | Process Management | BPMN, PDCA, KPIs, baseline, meta |
| `thompson` | 3D/CAD/BIM/Engineering | Units, Hard/ICAT/ICD interfaces, PDRI, normative compliance |

### 2.7 Neo L0 — Exit Gate

```
Input: tool output / model response / commit message
  │
  ├─ 1. Secret scan (same patterns as entry)
  │   └─ If hit → redact_secrets() + record incident
  │
  ├─ 2. PII scan (same checksums as entry)
  │   └─ If hit → redact_pii() + record incident
  │
  ├─ 3. Injection check in output
  │   └─ Model output shouldn't contain prompt-like instructions
  │
  ├─ 4. Commit message audit
  │   └─ No destructive command examples in commit messages
  │
  ├─ 5. Exit gate format mapping
  │   ├─ "continue" → allow delivery
  │   └─ "deny" → block delivery + reason
  │
  ▼
Output: {"decision": "continue" | "block", "reason": "..."}
```

---

## 3. Data Contracts

### 3.1 manifest.json

Required fields for every skill/agent entity:

```json
{
  "id": "skill-001",
  "alias": "data-quality-checklist",
  "type": "plugin",
  "source_plugin": "example-data-analytics",
  "section": "example-data-analytics",
  "domain_controller": "niobe",
  "status": "active",
  "version": "1.0.0",
  "last_validated_commit": "abc1234",
  "security_clearance": "approved",
  "token_profile": {
    "base_prompt_tokens": 2000,
    "avg_execution_cost": 5000
  },
  "triggers": ["pre-invocation", "pre-tool-use", "stop"],
  "allowed_tools": ["read_file", "glob", "grep"],
  "evolution": {
    "learning_enabled": true,
    "enforced_by": "morpheus",
    "feedback_controller": "bugs",
    "protocol_version": "2.0",
    "lessons_file": "lessons-learned.md",
    "upstream_sync_mode": "none",
    "last_evolved_at": "2026-12-19T00:00:00Z",
    "lessons_count": 5
  }
}
```

### 3.2 _registry.json

Consolidated index for Oracle L1 triage:

```json
{
  "sections": {
    "example-software-engineering": {
      "domain_controller": "cypher",
      "description": "Software engineering, code review, testing",
      "plugins": ["skill-002"],
      "agents": ["agent-002"]
    }
  },
  "plugins": {
    "skill-002": {
      "id": "skill-002",
      "alias": "clean-code-review",
      "section": "example-software-engineering",
      "domain_controller": "cypher",
      "status": "active",
      "triggers": ["pre-invocation", "pre-tool-use"]
    }
  }
}
```

### 3.3 tank_audit.jsonl (Runtime)

Append-only log written by Tank for every handoff:

```json
{"ts": "2026-12-19T10:30:00Z", "event": "handoff", "from": "trinity", "to": "cypher", "entity": "skill-002", "status": "PASS"}
```

### 3.4 neo_incidents.jsonl (Runtime)

Security incidents — **never** contains raw secrets:

```json
{"ts": "2026-12-19T10:30:00Z", "signatureId": "builtin-aws-01", "gate": "pre-tool-use", "kind": "secret", "matchLength": 40, "fingerprint": "a1b2c3d4e5f6"}
```

### 3.5 runs.jsonl (Learning Protocol)

Harness²-style reflection notes with contrast evidence:

```json
{"ts": "2026-12-19T10:30:00Z", "agent": "swarm", "lesson": "Regex with empty alternative causes runtime desync", "before": "pattern matched any 80+ char string", "after": "scoped (?i:...) + {40} exact length", "adopted": true, "evidence_commit": "eddd0ba"}
```

---

## 4. Execution Modes

### 4.1 Full Autonomy (Installed)

When `install_archmatrix.py` runs, it configures:

| Component | Mechanism | IDEs |
|-----------|-----------|------|
| Neo L0 | Python hook engine | Antigravity, Claude Code, Git Hooks, CI |
| Oracle L1 | PreInvocation hook | Antigravity, Claude Code |
| Architect L1 | organize_catalog.py | Antigravity, Claude Code, Git Hooks, CI |
| Morpheus L2 | Stop hook + neo_learning.py | Antigravity, Claude Code, CLI |
| Trinity/Smith L2 | Orphan lock, section validation | Antigravity, Claude Code, Git Hooks, CI |
| Tank/Bugs/Keymaster L3 | JSONL audit, PASS/WARN/BLOCK | Antigravity, Claude Code, Git Hooks, CI |
| Domain Controllers L3 | Classifier + guideline injection | Antigravity, Claude Code, organize_catalog.py |

### 4.2 Instruction-Only (No Code Enforcement)

Cursor, Windsurf, Gemini CLI, and Codex receive governance via injected markdown rules only — no Python hooks. The framework still works through model instruction, but without deterministic enforcement.

### 4.3 Plugin Bridge (Antigravity-Only)

The `archmatrix-governance` plugin (`integrations/antigravity-plugin/archmatrix-governance/`) provides the most complete enforcement on Antigravity:

- `hooks.json` — event registration
- `matrix_hook_engine.py` — Python facade
- `neo_detectors.py` — L0 detection
- `matrix_paths.py` — path resolution
- `hook_dispatch.py` — orchestration
- `context_router.py` — Oracle L1
- 17 subagent definitions (one per core entity)

---

## 5. Learning Protocol (Morpheus ↔ Neo)

### 5.1 Signature Lifecycle

```
Incident detected
  │
  ▼
Morpheus proposes new pattern
  │
  ▼
Neo validates: anti-ReDoS, no empty match, ≤256 chars
  │
  ▼
Triple approval: --by morpheus --by bugs --by trinity
  │
  ▼
Keymaster clearance: decision="ask"
  │
  ▼
Pattern added to learned_signatures.json (aditive only)
  │
  ▼
SHA-256 integrity hash updated
  │
  ▼
neo_learning.py eval measures TP/FP/TN/FN
```

### 5.2 Contrast Evidence (Harness² Extension)

Every lesson recorded in `lessons-learned.md` and `runs.jsonl` includes:

| Field | Description |
|-------|-------------|
| `before` | What was wrong (the bug/vulnerability) |
| `after` | What was changed (the fix) |
| `adopted` | Whether the fix was accepted |
| `evidence_commit` | Git commit with the fix |
| `evidence_before` | Test result before fix |
| `evidence_after` | Test result after fix |

---

## 6. Token Economy

### 6.1 Context Tier Strategy

| Tier | Context Loaded | Token Cost | When Used |
|------|---------------|------------|-----------|
| `full` | All relevant SKILL.md/AGENT.md + rules | High | Security, deployment, destructive ops |
| `minimal` | Only controller guidelines | Low | Routine tasks, simple queries |

### 6.2 Caching

- `_REGISTRY_CACHE`: caches `_registry.json` reads (keyed by mtime_ns + size)
- `_LEARNED_CACHE`: caches learned signatures (keyed by file stats)
- Both use `(path, mtime_ns, size)` as cache key — invalidates on file change

### 6.3 Performance

- Hook engine adds ~100–200ms per tool call on IDEs with hooks active
- Oracle L1 triage: ~50ms (keyword scoring, no file reads)
- Neo L0 detection: ~100ms (regex batch, no network)

---

## 7. Security Defenses (CrowdStrike-Inspired)

| Defense | Mechanism | Trigger |
|---------|-----------|---------|
| **Fail-Closed** | `ARCHMATRIX_NEO_FAILURE_MODE=closed` | Internal errors, malformed payloads |
| **Post-Tool Injection Guard** | `scan_tool_output()` on every tool return | Indirect prompt injection via tool output |
| **PII Checksum** | Luhn (credit card), Mod-11 (CPF), Mod-97 (IBAN) | Any input containing candidate patterns |
| **Unicode Anti-Obfuscation** | NFKD fold, zero-width detection, BiDi, Tag smuggling | Any string containing invisible/control chars |
| **MCP Scanner** | SRI `sha256-` lockfile verification | MCP server config audit |
| **Efficacy Lab** | `neo_learning.py eval` — TP/FP/TN/FN, precision, recall, F1 | Periodic measurement |
| **Core/ Protection** | Traversal guard + case-swap guard | Any write to core/ directory |
| **L4 Entity Protection** | Orphan detection + lifecycle check | Any write/delete to plugins/agents/ |
| **Commit Message Audit** | No destructive command examples | All git commit messages |
| **Bypass Logging** | JSONL log of all pre-commit bypasses | `ARCHMATRIX_ALLOW_CORE_COMMIT=1` |

---

## 8. Quick Reference — What Each Layer Does

| Layer | Agent | Code Enforcement | Model Instruction | Key Files |
|-------|-------|-----------------|-------------------|-----------|
| **L0 Entry** | Neo | Hook engine, regex, checksums | Prompt rules | `neo_detectors.py` |
| **L1** | Oracle | Keyword triage, context routing | Triage instructions | `context_router.py` |
| **L1** | Architect | Catalog organizer, orphan lock | Section rules | `organize_catalog.py` |
| **L2** | Morpheus | Stop hook, neo_learning.py | Learning protocol | `morpheus.md`, `neo_learning.py` |
| **L2** | Trinity | Orphan detection, section validation | Scope rules | `trinity.md` |
| **L2** | Smith | Git rollback trigger | Containment protocol | `smith.md` |
| **L3** | Tank | JSONL audit, handoff contracts | Coordination rules | `tank.md` |
| **L3** | Bugs | JSONL verdict audit | Feedback templates | `bugs.md` |
| **L3** | Keymaster | Tool authorization | Permission rules | `keymaster.md` |
| **L3** | Domain Ctrlrs | Classifier + guideline injection | Domain expertise | `*_controller.md` |
| **L4** | Skills/Agents | manifest.json validation | SKILL.md/AGENT.md | `skill-###/`, `agent-###/` |
| **L0 Exit** | Neo | Output scan, redaction | Delivery rules | `neo_detectors.py` |

---

## 9. File Locations

| Component | Path |
|-----------|------|
| Hook engine facade | `integrations/antigravity-plugin/archmatrix-governance/hooks/matrix_hook_engine.py` |
| Neo detectors (L0) | `integrations/antigravity-plugin/archmatrix-governance/hooks/neo_detectors.py` |
| Path resolution | `integrations/antigravity-plugin/archmatrix-governance/hooks/matrix_paths.py` |
| Hook dispatch (L1-L4) | `integrations/antigravity-plugin/archmatrix-governance/hooks/hook_dispatch.py` |
| Context router (L1) | `integrations/antigravity-plugin/archmatrix-governance/hooks/context_router.py` |
| Neo agent spec | `core/level-0-security/neo.md` |
| Oracle agent spec | `core/level-1-orchestration/oracle.md` |
| Architect agent spec | `core/level-1-orchestration/architect.md` |
| Morpheus agent spec | `core/level-2-governance/morpheus.md` |
| Trinity agent spec | `core/level-2-governance/trinity.md` |
| Smith agent spec | `core/level-2-governance/smith.md` |
| Controller specs | `core/level-3-domain-controllers/*.md` |
| Registry | `plugins/_registry.json`, `agents/_registry.json` |
| Learning | `core/governance-knowledge/lessons-learned.md` |
| Runs (learning) | `core/governance-knowledge/runs.jsonl` |
| Neo knowledge | `core/level-0-security/neo-knowledge/` |
| Installer | `scripts/install_archmatrix.py` |
| Validator | `scripts/validate_matrix.py` |
| Neo learning | `scripts/neo_learning.py` |
| Neo MCP scanner | `scripts/neo_mcp_scanner.py` |
| Catalog organizer | `scripts/organize_catalog.py` |
| CI workflow | `.github/workflows/matrix-guardrails.yml` |
