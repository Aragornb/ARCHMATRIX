# Agentic AI Cryptography, Identity & Secrets Guide

Operational security guide for ARCHMATRIX agents (**Neo L0**, **Keymaster L3**, **Cypher L3**, **Tank L3**, **Swarm L3**, **Bugs L3**, **Smith L2**), grounded in four industry-standard open-source projects and the **Zero-Trust Rust Harness** architecture:

- **[`mcginty/snow`](https://github.com/mcginty/snow)** — Noise Protocol Framework (Rev. 34) in Rust
- **[`RustCrypto`](https://github.com/RustCrypto)** — Pure-Rust audited primitives (`aes-gcm`, `chacha20poly1305`, `hkdf`, `sha2`, `zeroize`, `subtle`, alongside `ed25519-dalek` / `x25519-dalek`)
- **[`hashicorp/vault`](https://github.com/hashicorp/vault)** — Dynamic short-lived secrets, leases/TTL/revocation, Transit EaaS, and key rotation
- **[`spiffe/spire`](https://github.com/spiffe/spire)** — Workload identity (`spiffe://`), node/workload attestation, and short-lived X.509-SVID / JWT-SVID rotation

---

## 1. Threat Model for Agentic AI Systems (Zero Trust)

Never trust an agent based on a plaintext label (`agent_id: "orchestrator"`). Assume a hostile environment:

| Threat | Description | Primary Control |
|---|---|---|
| **Agent Spoofing** | Attacker impersonates an orchestrator or L3 controller | `SPIFFE ID` + `Ed25519` signature / Noise `XX` or `IK` mutual auth |
| **Message Tampering** | Tool-call arguments modified in transit | AEAD (`AES-256-GCM` / `ChaCha20-Poly1305`) + signature binding metadata |
| **Prompt / Context Leak** | API keys or private keys accidentally passed into LLM context | **Golden Rule:** LLM never sees private keys; crypto lives in Rust harness |
| **Replay Attack** | Re-sending a valid past envelope (`"authorize access"`) | Timestamp clock-skew window + seen-nonce deduplication ledger |
| **RAM / Core-Dump Residual Keys** | Secret keys lingering in freed heap/stack memory | `zeroize` / `ZeroizeOnDrop` volatile wipe (`0x00`) |
| **Static Secret Sprawl** | Long-lived `.env` / PATs committed or leaked | Vault dynamic secrets (leases/TTL) + SPIRE short-lived SVIDs |

---

## 2. The Golden Rule of Harness Isolation

> **The LLM must NEVER see, hold, or receive private keys or raw long-lived credentials.**
>
> The LLM emits structured *intents* (JSON/text). The **Rust runtime harness** surrounding the agent validates the intent, attaches cryptographic identity, signs/encrypts, transmits, and wipes ephemeral key material from memory on drop.

---

## 3. Core Architecture Pillars (4 Reference Repositories)

### A. [`mcginty/snow`](https://github.com/mcginty/snow) — Encrypted Agent-to-Agent Channels (Noise Protocol)
- Use explicit Noise Protocol strings: `Noise_<Pattern>_<DH>_<Cipher>_<Hash>` (e.g., `Noise_XX_25519_ChaChaPoly_BLAKE2s` or `Noise_IK_25519_AESGCM_SHA256`).
- **Pattern selection:**
  - `XX` — Mutual authentication when neither agent knows the other's static key in advance.
  - `IK` — Low-latency mutual auth when the initiator already knows the responder's static public key (e.g., L4 worker → `Tank` bus).
  - `NK` — Server-authenticated anonymous initiator (never use `NN` in production without out-of-band pinning — vulnerable to MitM).
- **Forward secrecy:** Ephemeral X25519 DH keys ensure past sessions stay confidential even if a long-term static key is later compromised.
- Follow the strict state machine: handshake (`write_message` / `read_message`) → transport mode.

### B. [`RustCrypto`](https://github.com/RustCrypto) (+ `dalek`) — Audited Cryptographic Primitives
- **Signing / Authenticity:** `ed25519-dalek` (EdDSA over Curve25519; bind `sender_id | timestamp | nonce | ciphertext` into every signature).
- **Key Exchange:** `x25519-dalek` for ephemeral Diffie-Hellman shared secrets.
- **AEAD Encryption:** `aes-gcm` (`AES-256-GCM`) or `chacha20poly1305` — **never reuse a nonce under the same key**.
- **Key Derivation:** `hkdf` (`HKDF-SHA256`, RFC 5869) with explicit domain-separated `info` context (e.g., `b"archmatrix:session:v1:tank->cypher"`).
- **Constant-Time Verification:** Never compare MACs, signatures, or tokens with `==` — use constant-time comparison (`subtle::ConstantTimeEq`).
- **Memory Hygiene:** Wrap all secret keys and session keys in `ZeroizeOnDrop` (`zeroize` crate) so RAM is overwritten with `0x00` when dropped.

### C. [`hashicorp/vault`](https://github.com/hashicorp/vault) — Secrets & Key Lifecycle
- **Dynamic Secrets & Leases:** Prefer on-demand, short-TTL credentials (DB, AWS, GCP, RabbitMQ) tied to a **lease**. Renew before expiry; revoke immediately on compromise or task completion.
- **Transit Secrets Engine (EaaS):** Use Transit for encryption, signing, HMAC, and key rotation (`auto_rotate_period`) without exposing raw master keys to agent code. Note: Transit does **not** issue leases because it does not store encrypted data; manage ciphertexts and `min_decryption_version` explicitly.
- **Static Role Rotation:** When legacy accounts cannot be ephemeral, enforce automated `rotation_period`.
- **Auditability:** Keep audit devices enabled and forbid secret values in logs or agent transcripts.

### D. [`spiffe/spire`](https://github.com/spiffe/spire) — Zero-Trust Workload Identity
- **SPIFFE ID format:** `spiffe://<trust-domain>/archmatrix/l<level>/<agent-name>` (e.g., `spiffe://local.archmatrix/l3/tank`).
- **SVIDs (Short-Lived Verifiable Identities):**
  - **X.509-SVID** for Layer-4 mTLS between agent runtimes.
  - **JWT-SVID** for Layer-7 HTTP/API/MCP authentication.
- **Attestation over Static Keys:** Verify node identity (Node Attestation) and running process/pod (Workload Attestation, e.g., `k8s_psat`) before issuing SVIDs via the local Workload API socket.
- **CI/CD Secretless Flow:** Exchange GitHub Actions OIDC tokens for short-lived SVIDs or Vault tokens — zero long-lived PATs in repository secrets.

---

## 4. Implementation in ARCHMATRIX (`rust/archmatrix-fast/src/crypto.rs`)

ARCHMATRIX's Rust engine (`rust/archmatrix-fast`) provides verified runtime primitives:

### 4.1 Symmetric Primitives (Zero-Dependency Core)
- `sha256` (FIPS 180-4) — verified against NIST vectors.
- `hmac_sha256` (RFC 2104) — verified against RFC 4231 vectors.
- `hkdf_sha256_32` (RFC 5869 Extract + Expand) — verified against RFC 5869 vectors.
- `ct_eq` — constant-time byte slice comparison (timing-safe).
- `ZeroizedKey<const N: usize>` — volatile `0x00` wipe + `SeqCst` fence on `Drop`.
- `NonceReplayWindow` — timestamp skew check + bounded seen-nonce dedup ledger.
- `SignedAgentEnvelope` — authenticated envelope binding `spiffe_id`, `sender_id`, `timestamp_utc`, `nonce_hex`, `payload_sha256`, and `mac_hex`.

### 4.2 CSPRNG Nonce Generation (Phase 1 — Audit Improvement)
- `generate_nonce_hex()` — 16-byte random nonce via OS CSPRNG (`getrandom`).
- `generate_and_check_nonce()` — generates nonce + validates against replay window atomically.
- 1000-nonce uniqueness verified in test suite (collision probability ~2^-128).

### 4.3 AEAD Encryption (Phase 2 — Audit Improvement)
- `encrypt()` / `decrypt()` — ChaCha20-Poly1305 AEAD with domain-separated HKDF key derivation.
- `seal_encrypted()` — combines AEAD encryption with `SignedAgentEnvelope` MAC binding.
- `open_encrypted()` — verifies envelope MAC + timestamp window, then decrypts.
- Tamper detection: any byte modification causes AEAD authentication failure.
- Wrong-key rejection: decryption with different session key fails.

### 4.4 Cargo Dependencies
- `getrandom = "0.2"` — OS CSPRNG (Windows `BCryptGenRandom`, Linux `/dev/urandom`, macOS `SecRandomCopyBytes`).
- `chacha20poly1305 = "0.10"` — AEAD from RustCrypto.
- `generic-array = "0.14"` — cryptographic key/nonce types.
- `rand_core = "0.6"` — CSPRNG traits.

> **Production Boundary:** For **networked multi-host agent deployments**, add `ed25519-dalek` (signatures), `x25519-dalek` (key exchange), `snow` (Noise Protocol XX/IK handshake), Vault SDK (dynamic secrets), and SPIRE Workload API client (SVIDs).

---

## 5. Mandatory Anti-Pattern Checklist (Agents & Skills)

- [ ] **No private keys or long-lived tokens** inside prompts, `.env`, or LLM context.
- [ ] **No `NN` (unauthenticated) Noise handshakes** or unsigned JWTs (`alg: none`).
- [ ] **No nonce reuse** with AES-GCM / ChaCha20-Poly1305 under the same key.
- [ ] **No non-constant-time comparisons** (`==`) on HMACs, signatures, or OTPs.
- [ ] **No unexpiring agent sessions** — enforce short TTLs, HKDF context separation, and timestamp + nonce replay windows.
- [ ] **No static shared secrets** across environments when Vault dynamic secrets or SPIRE SVIDs are available.

---

## ARCHMATRIX Controller Mapping

| Controller | Cryptography & Secrets Responsibility |
|---|---|
| **Neo (L0)** | Blocks secrets/private keys/JWTs from entering prompts or leaving outputs; enforces prompt-leak isolation |
| **Keymaster (L3)** | Enforces `SPIFFE ID` identity, Vault lease/TTL clearance, and PoLP separation between LLM and harness keys |
| **Cypher (L3)** | Applies `RustCrypto`/`snow`/Vault/SPIRE patterns in generated code; forbids custom crypto and nonce reuse |
| **Tank (L3)** | Carries authenticated `SignedAgentEnvelope` with `spiffe_id`, timestamp, and anti-replay nonce on the IPC bus |
| **Swarm (L3)** | Probes spoofing, tampering, replay attacks, timing leaks, and static-secret exposure |
| **Bugs (L3)** | Blocks merge on missing `zeroize`, weak RNG, unverified signatures, or hardcoded secrets |
| **Smith (L2)** | Executes immediate lease revocation, key rotation, and quarantine on suspected key compromise |
