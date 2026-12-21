# Security & Quarantine Policy — ARCHMATRIX

Repository security is governed by **Level 0 (`Neo` — Entry & Exit Gate)**, supported by **Level 3 (`Keymaster`)**, tested adversarially by **Level 3 (`Swarm`)**, and enforced by **Level 2 (`Smith`)**.

## 1. Non-Negotiable Rules

- **Zero committed secrets:** never commit API keys, OAuth tokens, cloud credentials, passwords, personal data, or `.env` files to `core/`, `plugins/`, `agents/`, `integrations/`, `rust/`, or `docs/`.
- **Entry & Exit Audit (`Neo`):** prompts, tool arguments, `knowledge/` bases, and final outputs are scanned for credentials, PII, Unicode obfuscation, and *prompt injection*.
- **Least Privilege (`Keymaster`):** every Skill or Agent must declare only the `allowed_tools` strictly required in `manifest.json` along with its matching `security_clearance` (`level-1`, `level-2`, or `level-3`).
- **Core Protection (`core/`):** Level 4 entities (`plugins/` and `agents/`) must not modify Level 0–3 rules or specifications without explicit authorization.
- **21 "Vibe-Coded" App Defenses:** all generated code must adhere to [`core/governance-knowledge/security-vibe-coded-guide.md`](core/governance-knowledge/security-vibe-coded-guide.md) and pass `archmatrix-fast scan-security`.

## 2. Quarantine & Rollback Protocol (`Smith`)

When credential exposure, *prompt injection*, or severe scope *drift* is detected:

1. Open an issue using the **Quarantine Incident** template (`quarantine-incident.yml`).
2. Set `"status": "quarantine"` in the affected entity's `manifest.json` and update `plugins/_registry.json` or `agents/_registry.json` so `Oracle` stops selecting it.
3. Revert the offending commit on `main` using `git revert <sha>`.
4. Restore `"active"` only after remediation and full validation (`python scripts/validate_matrix.py` + `Neo`/`Trinity` review).

## 3. Safe Learning Invariants (`Neo`) & Guarantee Limits

- **Additive-only learning:** `scripts/neo_learning.py` lets `Neo` learn new patterns in `core/level-0-security/neo-knowledge/learned_signatures.json` without disabling or weakening built-in rules.
- **Integrity & anti-ReDoS validation:** signatures require triple approval (`morpheus`, `bugs`, `trinity`), synthetic repeated samples (`"A*36"`), zero false positives on the benign corpus, ReDoS timing checks (sanitized environment), and runtime `integrity_sha256` verification.
- **Defense in depth:** supports `fail-closed` mode (`--neo-failure-mode closed`), indirect prompt-injection guards on tool outputs (`PostToolUse`), checksum-validated PII (Luhn, CPF Mod-11, SSN, IBAN Mod-97), Unicode/*Trojan Source* blocking, MCP anti-*rug pull* scanning (`scripts/neo_mcp_scanner.py`), and fast native Rust scanning (`rust/archmatrix-fast`).
- **Transparency on limits:** regex-based prompt-injection detection is a **best-effort heuristic alarm**, not an absolute semantic barrier; pair `validate_matrix.py` with dedicated scanners such as `gitleaks` or `detect-secrets` in critical repositories.

## 4. Responsible Disclosure

If you find a security vulnerability, credential leak, or guardrail bypass in this repository, **do not open a public issue**. Use **GitHub Private Vulnerability Reporting** under **Security → Advisories → Report a vulnerability**.
