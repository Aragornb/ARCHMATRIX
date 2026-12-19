# Process Governance (Consolidated)

## 1. Scope
This file is the single source for process governance in ARCHMATRIX.
All PMBOK/BPM construction-management norms (WBS, EVM, PDRI, TVD, BPMS, SOA, battery limits, etc.) are **retired** — they are theater content that no agent executes.
Retired date: 2026-12-19 (Mouse L3 finding F5).

## 2. Five Inviolable Rules (from UNIVERSAL_CHARTER.md)
1. **Zero-Verbal-Change** — no change without formal record and approval.
2. **Anti-Scope-Creep** — deliver only what is requested.
3. **Single Source of Truth** — operate on current sources only.
4. **Handoff & Closed Loop** — signal interface changes with ACK.
5. **Escalation** — contain secondary risks early.

## 3. Change Gates
| Trigger | Gate | Authority |
|---|---|---|
| Scope boundary change | Formal change request (Zero-Verbal-Change) | Trinity (L2) |
| Process step reordering | Change order (CO) | Tank (L3) |
| Critical scope violation | Smith containment (immediate) | Smith (L2) |
| Interface artifact update | ACK via Tank handoff | Sending agent |

No verbal changes. Every change must be recorded in the relevant agent log.

## 4. Risk Management
- **Proactive escalation**: flag risks at detection, do not wait for review.
- **Smith containment**: critical scope/behavior violations escalate to Smith immediately.
- **Secondary risks**: assess impact of mitigation actions before executing.

## 5. Interface Management
- All interfaces go through **Tank** (L3 communication bus).
- **Closed-loop**: sender posts, receiver ACKs. No ACK = no delivery.
- **Artifacts**: ICD (Interface Control Document), IDR (Interface Definition Record) — minimal, agent-readable.

## 6. Scope Management
- **Anti-scope-creep**: reject autonomous expansion of deliverables.
- **Traceability**: minimal traceability matrix (ID, desc, owner, status, gate, link).
- **Value engineering**: only when explicitly requested; no autonomous optimization.

## 7. Contract Management
- Contract lifecycle: 5 stages (initiation, planning, execution, monitoring, closure).
- Contract types: Fixed Price, Cost-Reimbursable, Time & Materials (with NTE).
- Claims prevention: document all changes; no verbal agreements.

## 8. Communication & Orchestration
- All handoffs go through Tank with explicit ACK.
- Handoff.md required at project start/open.
- Compact at 40%/60% token thresholds.
- Escalate to Carbon when execution loop exceeds 3 cycles.

## 9. References
- UNIVERSAL_CHARTER.md — 5 Inviolable Rules (source of truth).
- core/level-3-domain-controllers/tank.md — Tank handoff protocol.
- Retired: projects-and-processes-master.md, interface-management-manual.md, contracts-risks-orchestration.md, scope-and-change-management-manual.md (2026-12-19).
