<p align="center">
  <img src="assets/archmatrix-icon.png" alt="ARCHMATRIX — Red Pill Icon" width="160" />
</p>

# ARCHMATRIX — Open Governance Framework for AI Agents & Skills

![Architecture](https://img.shields.io/badge/Architecture-Levels_0--4-1D76DB)
![Rust Engine](https://img.shields.io/badge/IPC_Engine-Rust_archmatrix--fast-DEA584)
![Compatibility](https://img.shields.io/badge/Compatible-Multi--IDE_%C2%B7_Multi--LLM-2EA44F)
![License](https://img.shields.io/badge/License-MIT-0E8A16)

**ARCHMATRIX** is an open, IDE-agnostic, model-agnostic governance framework to **catalog, protect, route with token economy, accelerate with Rust, and continuously evolve** your AI Skills (`plugins/`) and Agents (`agents/`).

> Works with **Antigravity**, **Claude Code**, **Cursor**, **Windsurf**, **VS Code / GitHub Copilot**, **Gemini CLI**, **OpenAI Codex**, and any AI model able to read Markdown/JSON or execute Python/Rust binaries.

> [!IMPORTANT]
> **Keep your projects in separate directories from the ARCHMATRIX repository.** Connect it via `~/.archmatrix/config.json` so workspace searches do not scan `core/`, `scripts/`, or `integrations/`.

---

## Key Highlights

- **Entry & Exit Security (`Neo` — Level 0):** audits prompts, tool arguments, `knowledge/` bases, and final outputs against secrets, PII (Luhn/CPF/SSN/IBAN), prompt injection, Unicode/*Trojan Source*, and the **21 "Vibe-Coded" vulnerabilities**.
- **Rust Fast-Path Engine (`rust/archmatrix-fast`):** zero-dependency native binary (~377 KB) for sub-millisecond Tank SIPOC IPC (`archmatrix.sipoc.v1`), Neo security scanning, and resilience primitives (`TokenBucket`, `TtlCache`, `CircuitBreaker`, `RetryPolicy`, `IdempotencyLedger`).
  - Measured benchmark (Windows): **14.1× faster cold-start** (`20.34 ms` Rust vs `285.59 ms` Python), **`4.24 µs`** per in-process `pre-tool-use` evaluation, **`27 µs`** static security scan.
- **Token-Economical Routing (`Oracle` & `Architect` — Level 1):** queries lightweight `_registry.json` indexes before loading full `SKILL.md` / `AGENT.md` instructions.
- **Governance & Continuous Evolution (`Morpheus`, `Trinity`, `Smith` — Level 2):** enforces domain boundaries, Git rollback/quarantine, and continuous learning (`lessons-learned.md` + `manifest.json`).
- **Sector Coordination (`Tank`, `Keymaster`, `Bugs`, `Swarm`, `Mouse`, `Twins`, `Apoc` + 8 Domain Controllers — Level 3):** normalizes handoffs, validates `allowed_tools` permissions, runs red-team probes, orchestrates autonomous roadmaps via `Apoc` + `roadmap-orchestrator` templates (`core/level-3-domain-controllers/apoc-knowledge/templates/`), and integrates consulting-grade problem solving & sourcing rules inspired by [`brianlee0113/hire-your-mck`](https://github.com/brianlee0113/hire-your-mck).

---

## Hierarchical Architecture (Levels 0 to 4)

```mermaid
flowchart TD
    U["User / Task"] --> NEO_IN["Level 0: Neo (Entry Security Gate)"]
    NEO_IN --> L1["Level 1: Oracle & Architect (_registry.json Routing)"]
    L1 --> L2["Level 2: Morpheus, Trinity & Smith (Governance & Containment)"]
    L2 --> L3["Level 3: Tank + Keymaster + Bugs + Swarm + 8 Domain Controllers"]
    L3 --> L4["Level 4: Thematic Sections (skill-### / agent-###)"]
    L4 --> NEO_OUT["Level 0: Neo (Exit Security Gate)"]
    NEO_OUT --> U

    RUST["Rust Fast-Path: archmatrix-fast (SIPOC IPC · Security · Resilience)"]
    L3 <--> RUST
    NEO_IN <--> RUST
    NEO_OUT <--> RUST
```

---

## Neural Network Visualization

Interactive 3D visualization of the ARCHMATRIX agent graph (Three.js):

[![Neural Network Graph](https://img.shields.io/badge/View-Neural_Network_Graph-9B59B6?style=for-the-badge&logo=graphviz)](integrations/antigravity-plugin/archmatrix-governance/graphify-out/graph.html)

Open [`graph.html`](integrations/antigravity-plugin/archmatrix-governance/graphify-out/graph.html) locally to explore the 3D graph with node filtering by level, controller sidebar, and interactive controls.

---

## Governance Knowledge Guides

| Guide | Purpose |
|---|---|
| [`core/governance-knowledge/security-vibe-coded-guide.md`](core/governance-knowledge/security-vibe-coded-guide.md) | Defense matrix for all **21 "Vibe-Coded" vulnerabilities** (SQLi, XSS, CSRF, SSRF, CORS, RCE, Prompt Injection, Session Hijacking, Secrets, Auth/Admin, Mass Assignment, Webhooks, Buckets, Input/Upload Validation, Excessive AI Permissions, IDOR, Auth Bypass, Price Manipulation, Race Conditions, OTP Brute Force). |
| [`core/governance-knowledge/architecture-resilience-guide.md`](core/governance-knowledge/architecture-resilience-guide.md) | All **19 Architecture & Resilience Fundamentals** (Rate Limiting, Caching, Load Balancing, Reverse Proxies, API Gateways, CI/CD, Docker, Kubernetes, Service Discovery, Circuit Breakers, Timeouts, Retries, Exponential Backoff + Jitter, Idempotency, Message Queues/DLQ, Pub/Sub, Event-Driven, Distributed Transactions, Saga Pattern). |
| [`core/governance-knowledge/consulting-storyline-and-sourcing.md`](core/governance-knowledge/consulting-storyline-and-sourcing.md) | Distilled consulting principles from `hire-your-mck`: `B > A > G` priority, Action Titles, Source Verification (`V-01`–`V-06`, T1–T4 tiers, A/B/C/E grades), Seven-Step Problem Solving & MECE Issue Trees, 3-Checkpoint HITL workflow, and Hybrid Deterministic + LLM Critic QA. |
| [`core/governance-knowledge/agentic-crypto-and-secrets-guide.md`](core/governance-knowledge/agentic-crypto-and-secrets-guide.md) | Zero-trust Agentic AI cryptography, identity, and secrets guide grounded in `mcginty/snow` (Noise `XX`/`IK`), `RustCrypto` (`Ed25519`/`X25519`/`AES-GCM`/`HKDF`/`zeroize`), `hashicorp/vault` (dynamic leases & Transit), and `spiffe/spire` (`SPIFFE ID` & SVID rotation). |

---

## Quick Start & Verification

```bash
# 1. Validate repository structure, registries, and Neo learned signatures
python scripts/validate_matrix.py

# 2. Run Python test suite
python -m pytest scripts/ -q

# 3. Build, test, and benchmark the zero-dependency Rust IPC & security engine
cargo test --manifest-path rust/archmatrix-fast/Cargo.toml
cargo build --release --manifest-path rust/archmatrix-fast/Cargo.toml
./rust/archmatrix-fast/target/release/archmatrix-fast ipc-roundtrip
./rust/archmatrix-fast/target/release/archmatrix-fast bench 5000
```

### Example: Static Security Scan (`archmatrix-fast`)

```bash
cat app.ts | ./rust/archmatrix-fast/target/release/archmatrix-fast scan-security
```

---

## Repository Structure

```text
ARCHMATRIX/
├── core/
│   ├── level-0-security/          # Neo spec + learned signatures & efficacy dataset
│   ├── level-1-orchestration/     # Oracle & Architect specs
│   ├── level-2-governance/        # Morpheus, Trinity & Smith specs
│   ├── level-3-domain-controllers/# Tank, Keymaster, Bugs, Swarm, Mouse, Twins + 8 domain controllers
│   └── governance-knowledge/      # Universal Charter, Security (21), Resilience (19), Consulting Guide
├── rust/
│   └── archmatrix-fast/           # Zero-dependency Rust accelerator (JSON, Neo, Resilience, SIPOC IPC)
├── plugins/                       # Level 4 thematic skill sections + _registry.json
├── agents/                        # Level 4 thematic agent sections + _registry.json
├── integrations/                  # Antigravity plugin & universal IDE adapters
├── scripts/                       # Validators, Neo learning, MCP scanner, Smith containment, tests
├── docs/                          # Architecture, pipeline, evaluations, improvement plan
├── CONTRIBUTING.md
├── SECURITY.md
└── LICENSE
```

---

## License

MIT License — see [`LICENSE`](LICENSE).
