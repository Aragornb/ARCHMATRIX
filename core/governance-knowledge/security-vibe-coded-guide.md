# Security Guide for "Vibe-Coded" Applications (21 Vulnerabilities)

Canonical threat model and defense checklist for ARCHMATRIX security, defense, engineering, and testing agents (**Neo L0**, **Keymaster L3**, **Smith L2**, **Swarm L3**, **Bugs L3**, **Cypher L3**).

## Coverage Matrix

| # | Vulnerability | Attack Vector | Mandatory Defense | Primary Owner | Enforcement |
|---|---|---|---|---|---|
| 1 | **SQL Injection (SQLi)** | Untrusted input concatenated into SQL queries | Parameterized queries / prepared statements / safe ORM | Cypher, Bugs | `archmatrix-fast` (`VC-01`) + Review |
| 2 | **Cross-Site Scripting (XSS)** | Malicious scripts injected into rendered HTML | Contextual output encoding + restrictive CSP | Cypher, Merovingian | `archmatrix-fast` (`VC-02`) + Review |
| 3 | **CSRF** | Forged cross-origin requests using victim cookies | Anti-CSRF tokens, `SameSite=Lax/Strict`, `Origin`/`Referer` check | Cypher, Swarm | Review + E2E Test |
| 4 | **SSRF** | Server coerced to call internal/metadata IPs | URL allowlists, block private/loopback/`169.254.169.254`, disable open redirects | Neo, Cypher | `archmatrix-fast` (`VC-04`) + Review |
| 5 | **Misconfigured CORS** | Wildcard `*` or reflected `Origin` with credentials | Explicit origin allowlist; never combine `*` + `Credentials: true` | Cypher, Swarm | `archmatrix-fast` (`VC-05`) + Review |
| 6 | **Remote Code Execution (RCE)** | Unsafe deserialization, `eval`/`exec`, shell injection | Ban dynamic eval/exec, sanitize OS inputs, least privilege | Neo, Cypher, Keymaster | `archmatrix-fast` (`VC-06`) + PreToolUse HF-004 |
| 7 | **Prompt Injection** | User/tool text hijacks LLM instructions | Separate system/data, treat tool output as untrusted, validate actions | Neo, Trinity | **Code-enforced** (`neo_detectors.py` + `archmatrix-fast`) |
| 8 | **Session Hijacking** | Stolen/predictable cookies or JWTs | `HttpOnly`, `Secure`, `SameSite`, CSPRNG entropy, short TTL, login rotation | Cypher, Neo | Review + Swarm Test |
| 9 | **Exposed API Keys & `.env`** | Secrets in frontend, git repo, or logs | Backend-only secret managers, `.gitignore`, CI scan, immediate rotation | Neo, Keymaster | **Code-enforced** (`SECRET_RE` + `validate_matrix.py` + `archmatrix-fast VC-09`) |
| 10 | **Unauthenticated `/admin` & APIs** | UI-only hiding without server-side auth | Fail-closed server-side auth/authz middleware on every protected route | Keymaster, Swarm | Review + Swarm Test |
| 11 | **Mass Assignment / Role Manipulation** | Direct payload-to-model binding (`role: "admin"`) | Explicit DTOs / allowlists; never accept privilege fields from client | Cypher, Bugs | Review + Unit Test |
| 12 | **Unverified Webhooks** | Spoofed webhook events without signature check | Verify HMAC signature + timestamp freshness (anti-replay) | Cypher, Swarm | Review + Integration Test |
| 13 | **Public Storage Buckets** | Cloud buckets (S3/GCS) readable publicly | Private by default; short-TTL presigned URLs only | Cypher, Keymaster | Config Audit |
| 14 | **No Input Validation** | Missing schema/bounds (e.g., negative quantities) | Strict server-side schemas (Zod/Pydantic/Joi) with min/max/size bounds | Cypher, Bugs | Review + Unit Test |
| 15 | **No File Upload Validation** | Arbitrary executable/oversized uploads | Check magic bytes (not just extension), limit size, rename, store outside webroot | Cypher, Swarm | Review + Test |
| 16 | **Excessive AI Permissions** | Unrestricted DB/API/shell access for agents | PoLP (`allowed_tools`), read-only defaults, HITL for destructive actions | Keymaster, Neo | **Code-enforced** (`PreToolUse` + `core/` lock) |
| 17 | **Privilege Escalation & IDOR** | Mutating object IDs in URL/payload to read/write others' data | Server-side RBAC/ABAC ownership check on every single request | Keymaster, Swarm | Review + Swarm Test |
| 18 | **Authentication Bypass** | Unsigned JWTs, broken reset flows, custom crypto | Battle-tested IdP/libs, enforce signature & algorithm allowlist | Neo, Swarm | `archmatrix-fast` (`VC-18`) + Review |
| 19 | **Client-Side Price Manipulation** | Trusting client-sent prices/totals at checkout | Recompute totals server-side from authoritative database prices | Jones, Cypher, Bugs | Review + Unit Test |
| 20 | **Race Conditions & Non-Idempotency** | Concurrent coupon/balance redemption double-spend | Idempotency keys, transactional DB locks, unique constraints | Cypher, Swarm | `archmatrix-fast` (`IdempotencyLedger`) + Concurrency Test |
| 21 | **Brute Force on Login / OTP** | Unlimited OTP/PIN/login attempts | Rate limiting, temporary lockout, short OTP TTL, CSPRNG generation | Cypher, Neo | `archmatrix-fast` (`TokenBucket`, `VC-21`) + Test |

## Mandatory Usage in Agent Workflows

- **Before writing production code (`Cypher L3`):** Apply defenses 1–21 by default; zero client-side trust for auth, roles, or prices.
- **On every tool call & commit (`Neo L0` + `Keymaster L3`):** Enforce automated scans via `matrix_hook_engine.py` and `archmatrix-fast scan-security <file>`.
- **Adversarial verification (`Swarm L3` → `Smith L2`):** Explicitly probe IDOR, CSRF, CORS, webhooks, race conditions, and fail-closed authz in isolated environments.
- **QA gate (`Bugs L3`):** Block merge on any `CRITICAL` or `HIGH` finding until root cause is fixed and verified by a regression test.
