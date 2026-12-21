# Consulting Storyline, Sourcing & Structured Problem-Solving Guide

Distilled operational patterns adapted for ARCHMATRIX agents and skills from [`brianlee0113/hire-your-mck`](https://github.com/brianlee0113/hire-your-mck) (MIT License). Zero third-party scripts are executed; principles are applied directly inside ARCHMATRIX governance and L3 domain controllers.

## 1. Rule Priority Hierarchy (`B > A > G`)

When formatting, structuring, or reviewing executive deliverables, resolve conflicts in strict order:
1. **B (Core / Author Non-Negotiables):** Decision clarity, reading order, single-topic discipline, no duplicate info, explicit basis for estimates.
2. **A (Empirical Evidence):** Measured standards across real deliverables (concise titles, unit lines, highlight discipline, chart-type diversity).
3. **G (General Consulting Practice):** Horizontal/vertical logic, MECE decomposition, Pyramid Principle (Answer first → Arguments → Evidence).

## 2. Action Titles & Horizontal Logic

- **Implication, not readout:** Every section heading or slide title must state the *judgment/implication* for the decision, not a topic label or raw chart readout.
  - *Bad (Label):* `AI adoption by firm size`
  - *Bad (Readout):* `Small firms use AI at 24.3% vs 43.6% for large firms`
  - *Good (Implication):* `Small firms adopt AI at half the rate of large ones, leaving most of our core market open`
- **Horizontal test:** Reading only the titles in sequence must convey the complete argument with no logic leaps.
- **No repetitive templates:** Vary sentence shapes (single clause, colon lead, dash, contrast); avoid ending every title with `", so ..."`.

## 3. Source Verification & "Receipt for Every Number" (`V-01` – `V-06`)

Every factual number cited in a report, model, or presentation must carry verifiable provenance:

| Rule | Requirement | Verification |
|---|---|---|
| **V-01 Verbatim Excerpt** | Every external value includes the exact source excerpt containing that figure (or rounding). Computed values record formula + inputs. | Fail-closed if missing or mismatched. |
| **V-02 Exact Definition Match** | Match currency, period, geography, and population (e.g., nominal vs real, fiscal vs calendar). | Convert currencies via documented rate/date. |
| **V-03 Source Tiering** | **T1** primary (official stats, regulators, filings, peer-reviewed, company disclosures). **T2** established research/surveys. **T3** secondary reporting (must cite primary). **T4** non-citable (blogs, vendor marketing, SEO/AI pages). | Reject T4 for numerical claims; warn on T3 headline figures. |
| **V-04 Recency** | Sources ≥ 4 years old require a newer edition or explicit `recency_ok` justification. | Warn on stale sources. |
| **V-05 Re-Verification** | Re-check source URLs/files before finalizing (`match` / `not_found` / `unreachable`). | Never fabricate missing data. |
| **V-06 Dual Corroboration** | Key headline/decision numbers in deep analyses require 2 independent sources; `> 2%` delta needs a reconciliation note. | Grades: **A** (T1/T2 corroborated), **B** (excerpt verified), **C** (T3/unverified footnote), **E** (estimate with live formula). |

## 4. Seven-Step Problem Solving & Issue Trees (`P-01`, `T-01` – `T-04`)

1. **P-01 Problem Statement:** One outcome-focused, measurable, time-bound sentence owned by the decision maker; explicitly list success criteria, deadline, required accuracy, and out-of-scope items.
2. **T-01 Hypotheses as Branches:** 3–5 MECE Level-1 branches, each phrased as a *testable hypothesis* (not a label), mapping 1:1 to executive summary items and report sections.
3. **T-02 Deliberate Pruning:** Score leaf nodes on *Importance × Ability to Influence*; record `cut_reason` for pruned branches in an appendix ("what we did not pursue").
4. **T-03 Complete Evidence:** Every kept leaf has a workplan and at least one evidence artifact.
5. **T-04 Evidence Rewrites Titles:** Mark every hypothesis `confirmed`, `revised`, or `refuted`. Never leave a refuted hypothesis standing as a heading; rewrite the governing thought from verdicts.

## 5. No Duplication & Transparent Estimates (`B-05`, `B-08`, `B-13`)

- **Zero padding:** Sidebars, callouts, and summaries must never repeat raw chart values or trivial sums/differences — add driver explanations, expected impact, or implications.
- **Show basis:** Every estimate displays its formula, assumptions, and (when built from ≥ 3 inputs) a sensitivity/tornado range showing which drivers move the outcome most.

## 6. Three-Checkpoint Human-in-the-Loop (HITL) Workflow

1. **Checkpoint 1 — Brief Alignment:** Confirm audience, decision, source material, and output format via targeted multiple-choice questions.
2. **Checkpoint 2 — Storyline Approval:** Approve governing thought, executive summary, action titles, and issue tree *before* expensive data gathering (cheapest point to pivot).
3. **Checkpoint 3 — Gap Resolution:** When data is missing, present concrete options (recommended basis, user upload, wider search) instead of guessing; mark unresolved placeholders explicitly.

## 7. Hybrid Deterministic + LLM Critic QA Pattern

Combine two complementary layers inside a bounded retry loop (`MAX_QA_RETRIES = 2`):
- **Deterministic checks (code):** Schema validation, arithmetic recomputation, source tiering, unit consistency, missing fields → hard `error` blocks delivery.
- **Qualitative critic (LLM):** Action-title implication test, horizontal logic, MECE gaps, visual hierarchy → `warning` or targeted revision feedback.
- **Parallel Fan-Out:** Execute independent tracks (e.g., *Strategist* + *Data Analyst*) concurrently before merging in a synthesis step (`Composer`).

## ARCHMATRIX Controller Mapping

| Controller | Adopted Principles |
|---|---|
| **Brown (L3)** | Action titles, horizontal logic, `B > A > G`, 3-checkpoint HITL briefs |
| **Merovingian (L3)** | No duplication (`B-05`), layout reading order (`B-02`), Unslop visual discipline |
| **Niobe (L3)** | Source Verification (`V-01` – `V-06`), T1–T4 tiering, A/B/C/E evidence grading |
| **Jones (L3)** | Live estimate basis (`B-08`), ≥ 3-input sensitivity/tornado models (`B-13`) |
| **Jackson (L3)** | Seven-Step Problem Solving, MECE issue trees, hypothesis-to-verdict (`T-04`) |
| **Bugs & Mouse (L3)** | Hybrid deterministic + LLM critic QA loop with bounded retries |
| **Oracle & Tank (L1/L3)** | Parallel Strategist + Analyst fan-out and compact structured handoffs |
