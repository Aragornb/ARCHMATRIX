# Contributing Guide — ARCHMATRIX

All changes in this repository follow the 5-layer governance pipeline (`Neo` → `Oracle`/`Architect` → `Morpheus`/`Trinity`/`Smith` → Level 3 Controllers → Level 4 Execution) to preserve security, token economy, and thematic section organization.

## Approval Flow

1. **Proposal (`Morpheus` & `Bugs`):** define the goal, controller (`niobe`, `cypher`, `merovingian`, `brown`, `jones`, `jackson`, `johnson`, or `thompson`), thematic `section`, and scope of the new Skill or Agent (use the issue templates managed by `Bugs` under `.github/ISSUE_TEMPLATE/`).
2. **Continuous Learning (Skill/Agent + `Morpheus`):** after error fixes or `Bugs` feedback, the designated Skill or Agent records the lesson in `knowledge/lessons-learned.md` and updates `evolution` in `manifest.json` per [`docs/MORPHEUS_EVOLUTION_PROTOCOL.md`](docs/MORPHEUS_EVOLUTION_PROTOCOL.md).
3. **Standardization & Section (`Architect`):**
   - Place the entity inside an existing thematic section under `plugins/<section-slug>/` or `agents/<section-slug>/` with matching process and domain — or create a new section with `_section.json` and `SECTION_CONTEXT.md`.
   - Assign the next sequential ID (`skill-###` or `agent-###`) without reusing retired IDs.
   - Ensure the required layout: `SKILL.md` (or `AGENT.md`), `manifest.json` (with `"section"` and `"evolution"`), `knowledge/`, and `scripts/`.
   - Update `_section.json`, `SECTION_CONTEXT.md`, and [`plugins/_registry.json`](plugins/_registry.json) / [`agents/_registry.json`](agents/_registry.json).
4. **Technical Validation (`Bugs` & `Neo`):**
   ```bash
   python scripts/validate_matrix.py
   python -m pytest scripts/ -q
   cargo test --manifest-path rust/archmatrix-fast/Cargo.toml
   ```
5. **Scope Compliance (`Trinity` & `Keymaster`):** confirm that `allowed_tools`, `security_clearance`, `section`, and `domain_controller` match the behavior described in `.md` and `SECTION_CONTEXT.md`.

## Branches & Commits

- **Branches:**
  - `feat/<scope>` for new skills, agents, sections, or improvements in `docs/`, `scripts/`, `rust/`, or `integrations/`.
  - `fix/<scope>` for metadata, script, or prompt fixes.
  - `quarantine/<id>` for emergency isolation of compromised entities.
- **Conventional Commits:**
  - `feat(plugin): catalog skill-004 (<alias>) in <section>`
  - `feat(agent): catalog agent-004 (<alias>) in <section>`
  - `fix(core): update domain controller guidelines`
  - `docs(repo): update documentation`
  - `chore(quarantine): isolate skill-###`

## Pull Request Checklist

- [ ] `validate_matrix.py`, `pytest scripts/`, and `cargo test` all exit `0`.
- [ ] No secrets, tokens, API keys, or sensitive personal data added.
- [ ] Thematic section updated with `_section.json`, `SECTION_CONTEXT.md`, and `_registry.json`.
- [ ] Scope restricted to the declared `domain_controller`.
- [ ] Security & resilience compliance checked against [`security-vibe-coded-guide.md`](core/governance-knowledge/security-vibe-coded-guide.md) and [`architecture-resilience-guide.md`](core/governance-knowledge/architecture-resilience-guide.md).
