# 19 Architecture & Resilience Fundamentals Guide

Operational engineering guide for ARCHMATRIX agents (**Cypher L3**, **Thompson L3**, **Johnson L3**, **Bugs L3**, **Swarm L3**, **Tank L3**). Every production service, API, pipeline, and multi-agent integration must account for these 19 fundamentals.

## Block 1 — Traffic, Edge & Performance

| # | Concept | Actionable Directive | Owner |
|---|---|---|---|
| 1 | **Rate Limiting** | Protect public, auth, and high-cost (LLM) endpoints with *Token Bucket* or *Sliding Window*; return `429 Too Many Requests` + `Retry-After`. (`archmatrix-fast::resilience::TokenBucket`) | Cypher, Neo |
| 2 | **Caching** | Define explicit invalidation + **TTL** before caching. Never store sensitive per-user data under global keys. (`archmatrix-fast::resilience::TtlCache`) | Cypher |
| 3 | **Load Balancing** | Keep services stateless (no local in-memory sessions) with real health checks for horizontal scale. | Cypher, Thompson |
| 4 | **Reverse Proxies** | Terminate TLS, compress responses (Gzip/Brotli), hide internal topology, emit security headers. | Cypher, Neo |
| 5 | **API Gateways** | Centralize cross-cutting concerns (routing, auth, rate limiting, observability) at the gateway. | Cypher, Keymaster |

## Block 2 — Delivery, Packaging & Orchestration

| # | Concept | Actionable Directive | Owner |
|---|---|---|---|
| 6 | **CI/CD** | Block merge if tests, linters, typechecks, or secret scans fail; ship small, fast-rollback releases. | Bugs, Smith |
| 7 | **Docker** | Multi-stage builds, pinned base image tags (no `:latest` in prod), run as non-root user. | Cypher |
| 8 | **Kubernetes** | Explicit CPU/memory `requests` & `limits`, `livenessProbe` + `readinessProbe`. Avoid K8s if Compose/PaaS suffices. | Cypher |
| 9 | **Service Discovery** | Never hardcode internal IPs; use internal DNS, env vars, or orchestrator registries. | Cypher, Tank |

## Block 3 — Resilience & Fault Tolerance

| # | Concept | Actionable Directive | Owner |
|---|---|---|---|
| 10 | **Circuit Breakers** | Open circuit on dependency error threshold and return fast fallback to stop cascading failures. (`archmatrix-fast::resilience::CircuitBreaker`) | Cypher, Tank, Twins |
| 11 | **Timeouts** | Every HTTP, DB, and queue call MUST set explicit connect and read timeouts. | Cypher, Bugs |
| 12 | **Retries** | Retry *only* transient errors (`408`/`429`/`502`/`503`/`504`) on idempotent ops; bounded max attempts; never retry `400`/`401`/`404`. | Cypher, Tank |
| 13 | **Exponential Backoff + Jitter** | Increase delay exponentially with random/deterministic jitter to prevent thundering herds. (`archmatrix-fast::resilience::RetryPolicy`) | Cypher, Twins |
| 14 | **Idempotency** | Require `Idempotency-Key` or DB unique constraints for payments, orders, webhooks, and retried commands. (`archmatrix-fast::resilience::IdempotencyLedger`) | Cypher, Jones |

## Block 4 — Async Communication & Consistency

| # | Concept | Actionable Directive | Owner |
|---|---|---|---|
| 15 | **Message Queues** | Offload slow/failure-prone work (email, video, long AI jobs) to queues with a **Dead Letter Queue (DLQ)**. | Johnson, Cypher |
| 16 | **Pub/Sub** | Decouple single events (`user_created`) from multiple independent subscribers (analytics, CRM, email). | Tank, Cypher |
| 17 | **Event-Driven Architecture** | Name events in past tense (`OrderPaid`), version payload schemas, design for eventual consistency and at-least-once delivery. | Johnson, Tank |
| 18 | **Distributed Transactions** | Avoid synchronous 2PC locking; prefer eventual consistency via **Outbox** or **Saga**. | Cypher, Niobe |
| 19 | **Saga Pattern** | Define explicit compensating/rollback actions for every step in multi-service workflows. | Smith, Johnson, Cypher |

## Native Rust Implementation (`rust/archmatrix-fast`)

The zero-dependency Rust engine implements core runtime primitives directly:
- `TokenBucket` (#1 Rate Limiting)
- `TtlCache` (#2 Caching with TTL)
- `CircuitBreaker` (#10 Closed/Open/HalfOpen)
- `RetryPolicy` (#12/#13 Transient-only + Exponential Backoff + Jitter)
- `IdempotencyLedger` (#14 TTL-scoped deduplication)
- `SipocEnvelope` (#17 Versioned event envelope `archmatrix.sipoc.v1` for Tank L3 IPC)
