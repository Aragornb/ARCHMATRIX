# OpenJarvis Integration for ARCHMATRIX

> Bridge between [open-jarvis/openjarvis](https://github.com/open-jarvis/openjarvis) and the ARCHMATRIX governance framework.

---

## Overview

**OpenJarvis** is a personal AI framework built with Python + Rust + Tauri + Ollama, designed for local-first execution. It reduces dependency on cloud APIs by running models locally via Ollama, with architecture optimized for **intelligence efficiency** (5.3x improvement from 2023 to 2025).

**ARCHMATRIX** provides governance, security, and organizational structure. Together, they form a **secure, locally-executing personal AI assistant** with full auditability.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  ARCHMATRIX Governance Layer                               │
│  ┌─────────┐  ┌──────────┐  ┌──────────┐  ┌────────────┐  │
│  │  Neo L0 │  │ Oracle L1│  │  L2-L3   │  │  Tank Bus  │  │
│  └────┬────┘  └────┬─────┘  └────┬─────┘  └─────┬──────┘  │
│       │            │              │               │        │
└───────┼────────────┼──────────────┼───────────────┼────────┘
        │            │              │               │
        ▼            ▼              ▼               ▼
┌─────────────────────────────────────────────────────────────┐
│  OpenJarvis Bridge Layer                                     │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  ARCHMATRIX → OpenJarvis Adapter                     │   │
│  │  - Task routing to appropriate agent                 │   │
│  │  - Permission validation via Keymaster               │   │
│  │  - Security audit via Neo                            │   │
│  │  - Token/energy tracking via Oracle                  │   │
│  └──────────────────────────────────────────────────────┘   │
│                              │                               │
│                              ▼                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  OpenJarvis Core                                       │   │
│  │  ┌────────────┐ ┌────────────┐ ┌──────────────────┐  │   │
│  │  │ On-Demand  │ │ Scheduled│ │  Continuous      │  │   │
│  │  │ Agents     │ │ Agents   │ │  Agents          │  │   │
│  │  └────────────┘ └────────────┘ └──────────────────┘  │   │
│  └──────────────────────────────────────────────────────┘   │
│                              │                               │
│                              ▼                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  Local Execution Layer                                 │   │
│  │  - Ollama (local LLM inference)                       │   │
│  │  - Rust extensions (performance-critical ops)         │   │
│  │  - Tauri desktop app (GUI)                            │   │
│  │  - Skills catalog (agentskills.io pattern)            │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```

---

## OpenJarvis Agents → ARCHMATRIX Mapping

| OpenJarvis Agent | Mode | ARCHMATRIX Section | Controller | Skill/Agent |
|-----------------|------|-------------------|------------|-------------|
| `morning_digest` | Scheduled | `example-data-analytics` | `niobe` | `agent-morning-digest` |
| `deep_research` | On-demand | `example-data-analytics` | `jackson` | `agent-deep-research` |
| `monitor_operative` | Continuous | `example-software-engineering` | `cypher` | `agent-monitor- operative` |
| `orchestrator` | On-demand | `example-software-engineering` | `cypher` | `agent-orchestrator` |
| `native_react` | On-demand | `example-software-engineering` | `cypher` | `agent-react` |
| `operative` | Continuous | `example-software-engineering` | `cypher` | `agent-operative` |
| `native_openhands` | On-demand | `example-software-engineering` | `cypher` | `agent-openhands` |
| `simple` | On-demand | `example-data-analytics` | `niobe` | `agent-simple-chat` |

---

## Modes → ARCHMATRIX Integration

### On-Demand Mode
Tasks triggered by user request. Routes through:
1. **Neo L0** → security audit of the request
2. **Oracle L1** → classify and select appropriate agent
3. **Keymaster** → validate tool permissions
4. **OpenJarvis** → dispatch to the selected agent
5. **Neo L0 (Exit)** → audit the result

### Scheduled Mode
Tasks triggered by cron/schedule. Routes through:
1. **Tank** → schedule registration with handoff contract
2. **Keymaster** → validate scheduled permissions
3. **OpenJarvis** → execute on schedule
4. **Bugs** → capture any failures for evolutionary feedback

### Continuous Mode
Persistent monitoring agents. Routes through:
1. **Tank** → continuous state management
2. **Trinity L2** → scope enforcement (prevent drift)
3. **Smith L2** → automatic containment on anomaly detection
4. **Neo L0** → continuous output audit

---

## Skills Integration

OpenJarvis skills follow the `agentskills.io` pattern. ARCHMATRIX imports them via:

```bash
python scripts/organize_catalog.py --source /path/to/open-jarvis-skills --reorganize-existing
```

| OpenJarvis Skill Category | ARCHMATRIX Section | Controller |
|--------------------------|-------------------|------------|
| File management | `example-software-engineering` | `cypher` |
| Web browsing | `example-data-analytics` | `niobe` |
| Code execution | `example-software-engineering` | `cypher` |
| Research | `example-data-analytics` | `jackson` |
| Communication | `example-creative-design` | `brown` |
| System monitoring | `example-software-engineering` | `cypher` |

---

## Energy & Token Tracking

OpenJarvis evaluates agents by energy/FLOPs/latency/price. ARCHMATRIX complements this with token economy:

| Metric | Source | Purpose |
|--------|--------|---------|
| Token consumption | Oracle L1 | Context window management |
| Energy/FLOPs | OpenJarvis | Hardware efficiency |
| Latency | OpenJarvis | User experience |
| Cost | OpenJarvis | Budget management |
| Efficacy (TP/FP/TN/FN) | Neo L0 efficacy lab | Security measurement |

---

## Setup

### 1. Clone OpenJarvis alongside ARCHMATRIX

```bash
# Assuming both are in ~/Projects/
git clone https://github.com/open-jarvis/openjarvis.git ~/Projects/openjarvis
```

### 2. Install Ollama (local LLM)

```bash
# Windows: https://ollama.com/download/windows
# macOS: brew install ollama
# Linux: curl -fsSL https://ollama.com/install.sh | sh
```

### 3. Import OpenJarvis skills into ARCHMATRIX

```bash
cd ARCHMATRIX
python scripts/organize_catalog.py --source ~/Projects/openjarvis/skills --reorganize-existing
```

### 4. Install ARCHMATRIX autonomy

```bash
python scripts/install_archmatrix.py --organize
```

### 5. Configure the bridge

Create `~/.archmatrix/config.json`:

```json
{
  "archmatrix_root": "/path/to/ARCHMATRIX",
  "openjarvis_path": "/path/to/openjarvis",
  "ollama_base_url": "http://localhost:11434",
  "default_mode": "on-demand",
  "energy_tracking": true
}
```

---

## Security Alignment

| OpenJarvis Feature | ARCHMATRIX Alignment |
|-------------------|---------------------|
| Local-first execution | Neo L0: no secrets leave the machine |
| Ollama local models | Oracle L1: no external model routing needed |
| Privacy by default | Neo L0: PII checksum validation, redaction |
| Skills catalog | Architect L1: automatic section organization |
| Learning loop | Morpheus L2: lessons-learned protocol |
| Energy evaluation | Oracle L1: token economy + hardware metrics |

---

## Limitations & Considerations

1. **No external network**: OpenJarvis is designed for local execution. ARCHMATRIX's Neo L0 will block any attempt to send data to external endpoints.
2. **Model selection**: OpenJarvis uses Ollama locally. For cloud models, route through Mangaba Router MCP as configured in the ARCHMATRIX framework.
3. **Continuous mode**: Persistent agents require careful scope enforcement by Trinity L2 to prevent drift.
4. **Rust extensions**: OpenJarvis's Rust components require a Rust toolchain. ARCHMATRIX's Python hooks are independent.

---

## References

- [OpenJarvis GitHub](https://github.com/open-jarvis/openjarvis)
- [agentskills.io Specification](https://agentskills.io)
- [ARCHMATRIX Framework Pipeline](FRAMEWORK_PIPELINE.md)
- [ARCHMATRIX Architecture](ARCHITECTURE.md)
