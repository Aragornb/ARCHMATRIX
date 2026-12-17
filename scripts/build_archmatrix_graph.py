#!/usr/bin/env python3
"""
Builds the ARCHMATRIX Neural Network & Knowledge Graph (`graphify-out/graph.json`,
`graphify-out/GRAPH_REPORT.md`, and offline 3D viewer `graphify-out/graph.html`)
for `integrations/antigravity-plugin/archmatrix-governance`:

1. Real usage telemetry: counts actual node & edge activations (integers only,
   zero secrets or payloads) from PLUGIN_DATA JSONL logs.
2. Clean primary view: separates `primary` (owner/delegation) from `transversal`
   edges; transversal edges appear on click.
3. Four decision planes: Neo/Hooks/L1 -> L2 Governance -> L3 Controllers ->
   L4 Sections, Skills, Agents & Opt-in External Providers.
4. End-to-end demand paths: highlights real workflows from start to finish with
   numbered steps and animated signal propagation.

Maintained by Architect (`core/level-1-orchestration/architect.md`).
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_ROOT = Path(__file__).resolve().parent.parent


def _norm_id(prefix: str, value: str) -> str:
    cleaned = "".join(c if c.isalnum() else "_" for c in value.lower()).strip("_")
    while "__" in cleaned:
        cleaned = cleaned.replace("__", "_")
    return f"{prefix}_{cleaned}" if prefix else cleaned


def _extract_frontmatter_description(root: Path, rel_path: str) -> str:
    path = root / rel_path
    if not path.is_file():
        return ""
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    desc_lines: list[str] = []
    in_desc = False
    for line in lines[1:45]:
        if line.strip() == "---":
            break
        if line.startswith("description:"):
            rest = line[len("description:") :].strip()
            if rest in (">", "|", ">-", "|-"):
                in_desc = True
                continue
            return rest.strip('"').strip("'")
        if in_desc:
            if line.startswith((" ", "\t")):
                desc_lines.append(line.strip())
            else:
                break
    return " ".join(desc_lines).strip()


def _resolve_plugin_data_dir(plugin_data: Path | None = None) -> Path:
    if plugin_data is not None:
        return plugin_data
    env_dir = os.environ.get("PLUGIN_DATA", "").strip()
    if env_dir:
        return Path(env_dir)
    return Path.home() / ".gemini" / "antigravity" / "plugin_data" / "archmatrix-governance"


def _load_optin_twins_providers() -> list[dict[str, Any]]:
    env_override = os.environ.get("ARCHMATRIX_TWINS_PROVIDERS_PATH", "").strip()
    cfg_path = Path(env_override) if env_override else (Path.home() / ".archmatrix" / "twins-providers.json")
    if not cfg_path.is_file():
        return []
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and isinstance(data.get("providers"), list):
            return [p for p in data["providers"] if isinstance(p, dict) and p.get("id") and p.get("enabled", True)]
    except Exception:
        pass
    return []


def collect_real_telemetry(plugin_data: Path | None = None) -> tuple[Counter[str], Counter[tuple[str, str]]]:
    """Read real activation counts (integers only, zero secrets/payloads) from local plugin_data."""
    node_hits: Counter[str] = Counter()
    edge_hits: Counter[tuple[str, str]] = Counter()
    data_dir = _resolve_plugin_data_dir(plugin_data)

    def bump_node(nid: str, n: int = 1) -> None:
        if nid:
            node_hits[nid] += n

    def bump_edge(src: str, dst: str, n: int = 1) -> None:
        if src and dst and src != dst:
            edge_hits[(src, dst)] += n

    tank_audit = data_dir / "tank_audit.jsonl"
    if tank_audit.is_file():
        for line in tank_audit.read_text(encoding="utf-8", errors="replace").splitlines():
            if not line.strip():
                continue
            try:
                rec = json.loads(line)
            except Exception:
                continue
            ev = str(rec.get("event") or "")
            if ev in ("SessionStart", "SessionStartHandoff"):
                bump_node("hook_sessionstart")
                bump_node("agent_neo")
                bump_node("agent_tank")
                bump_edge("hook_sessionstart", "agent_neo")
                bump_edge("hook_sessionstart", "agent_tank")
            elif ev == "PreInvocation":
                bump_node("hook_preinvocation")
                bump_node("agent_neo")
                bump_node("agent_oracle")
                bump_node("agent_architect")
                bump_edge("hook_preinvocation", "agent_neo")
                bump_edge("hook_preinvocation", "agent_oracle")
                bump_edge("hook_preinvocation", "agent_architect")
                bump_edge("agent_neo", "agent_oracle")
                bump_edge("agent_neo", "agent_architect")
                ctrl = str(rec.get("domainController") or "").strip().lower()
                if ctrl:
                    bump_node(f"agent_{ctrl}")
                    bump_node("agent_trinity")
                    bump_edge("agent_oracle", "agent_trinity")
                    bump_edge("agent_trinity", f"agent_{ctrl}")
                sec = str(rec.get("section") or "").strip()
                if sec:
                    sec_nid = _norm_id("psec", sec)
                    bump_node(sec_nid)
                    bump_edge("agent_architect", sec_nid)
                    if ctrl:
                        bump_edge(f"agent_{ctrl}", sec_nid)
                for sk in rec.get("activeFrameworkSkills") or []:
                    sk_l = str(sk).lower()
                    if "ponytail" in sk_l:
                        bump_node("skill_ponytail")
                        bump_edge("agent_cypher", "skill_ponytail")
                    elif "unslop" in sk_l:
                        bump_node("skill_unslop")
                        bump_edge("agent_merovingian", "skill_unslop")
                    elif "skill-inspector" in sk_l or "skillspector" in sk_l:
                        bump_node("skill_skill_inspector")
                        bump_edge("agent_neo", "skill_skill_inspector")
                    elif "handoff" in sk_l:
                        bump_node("skill_handoff")
                        bump_edge("agent_tank", "skill_handoff")
                tw = rec.get("twinsOffload")
                if isinstance(tw, dict) and tw.get("offload"):
                    bump_node("agent_twins")
                    bump_edge("hook_preinvocation", "agent_twins")
                    pid = str(tw.get("provider_id") or "").strip()
                    if pid:
                        pnid = _norm_id("extprov", pid)
                        bump_node(pnid)
                        bump_edge("agent_twins", pnid)
                if rec.get("executionMode") == "parallel":
                    bump_node("skill_matrix_parallel_dispatch")
                    bump_edge("agent_tank", "skill_matrix_parallel_dispatch")
            elif ev == "PreToolUse":
                bump_node("hook_pretooluse")
                bump_node("agent_neo")
                bump_node("agent_keymaster")
                bump_edge("hook_pretooluse", "agent_neo")
                bump_edge("hook_pretooluse", "agent_keymaster")
            elif ev == "PostToolUse":
                bump_node("hook_posttooluse")
                bump_node("agent_neo")
                bump_edge("hook_posttooluse", "agent_neo")
                if rec.get("hadError"):
                    bump_node("agent_bugs")
                    bump_edge("hook_posttooluse", "agent_bugs")
                if rec.get("twinsOffloadUsed"):
                    bump_node("agent_twins")
                    bump_edge("hook_posttooluse", "agent_twins")
            elif ev in ("Stop", "StopExitScan", "StopAlert"):
                bump_node("hook_stop")
                bump_node("agent_neo")
                bump_edge("hook_stop", "agent_neo")
                if ev == "StopAlert":
                    bump_node("agent_smith")
                    bump_edge("hook_stop", "agent_smith")

    neo_inc = data_dir / "neo_incidents.jsonl"
    if neo_inc.is_file():
        cnt = sum(1 for ln in neo_inc.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())
        if cnt:
            bump_node("agent_neo", cnt)
            bump_node("agent_smith", cnt)
            bump_edge("agent_neo", "agent_smith", cnt)

    bugs_q = data_dir / "bugs_feedback_queue.jsonl"
    if bugs_q.is_file():
        cnt = sum(1 for ln in bugs_q.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())
        if cnt:
            bump_node("agent_bugs", cnt)
            bump_node("agent_morpheus", cnt)
            bump_edge("agent_bugs", "agent_morpheus", cnt)

    tc_fb = data_dir / "twins_cypher_feedback.jsonl"
    if tc_fb.is_file():
        cnt = sum(1 for ln in tc_fb.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip())
        if cnt:
            bump_node("agent_twins", cnt)
            bump_node("agent_cypher", cnt)
            bump_edge("agent_twins", "agent_cypher", cnt)

    return node_hits, edge_hits


def build_graph(root: Path = DEFAULT_ROOT, plugin_data: Path | None = None) -> dict[str, Any]:
    root = root.resolve()
    node_hits, edge_hits = collect_real_telemetry(plugin_data)
    nodes: dict[str, dict[str, Any]] = {}
    links: list[dict[str, Any]] = []
    seen_links: set[tuple[str, str, str]] = set()

    def add_node(
        node_id: str,
        label: str,
        file_type: str,
        source_file: str,
        **extra: Any,
    ) -> str:
        if node_id not in nodes:
            entry: dict[str, Any] = {
                "id": node_id,
                "label": label,
                "file_type": file_type,
                "source_file": source_file,
                "usage_count": int(node_hits.get(node_id, 0)),
            }
            for k, v in extra.items():
                if v is not None:
                    entry[k] = v
            nodes[node_id] = entry
        return node_id

    def add_edge(
        source: str,
        target: str,
        relation: str,
        source_file: str,
        edge_tier: str = "primary",
        confidence: str = "EXTRACTED",
        confidence_score: float = 1.0,
        weight: float = 1.0,
    ) -> None:
        key = (source, target, relation)
        if key in seen_links or source not in nodes or target not in nodes:
            return
        seen_links.add(key)
        uc = int(edge_hits.get((source, target), 0) + edge_hits.get((target, source), 0))
        links.append(
            {
                "source": source,
                "target": target,
                "relation": relation,
                "edge_tier": edge_tier,
                "usage_count": uc,
                "confidence": confidence,
                "confidence_score": confidence_score,
                "source_file": source_file,
                "weight": round(weight + min(4.0, uc * 0.05), 2),
            }
        )

    # 1. Core Agents (L0-L3)
    agent_levels = {
        "neo": 0,
        "oracle": 1,
        "architect": 1,
        "morpheus": 2,
        "trinity": 2,
        "smith": 2,
        "tank": 3,
        "keymaster": 3,
        "bugs": 3,
        "twins": 3,
        "mouse": 3,
        "swarm": 3,
        "niobe": 3,
        "cypher": 3,
        "merovingian": 3,
        "brown": 3,
        "jones": 3,
        "jackson": 3,
        "johnson": 3,
        "thompson": 3,
    }
    bridge_rel = "integrations/antigravity-plugin/archmatrix-governance"
    for agent_name, level in agent_levels.items():
        rel_path = f"{bridge_rel}/agents/{agent_name}.md"
        add_node(
            f"agent_{agent_name}",
            f"{agent_name.capitalize()} (L{level})",
            "concept",
            rel_path,
            layer=f"L{level}",
            entity_kind="core_agent",
            parent_controller=agent_name if level == 3 else None,
            description=_extract_frontmatter_description(root, rel_path),
        )

    for agent_name, level in agent_levels.items():
        if agent_name != "oracle":
            add_edge("agent_oracle", f"agent_{agent_name}", "sees_and_routes_level", "core/level-1-orchestration/oracle.md", "transversal")
        if agent_name != "architect":
            add_edge("agent_architect", f"agent_{agent_name}", "indexes_and_structures", "core/level-1-orchestration/architect.md", "transversal")
        if agent_name != "morpheus":
            add_edge("agent_morpheus", f"agent_{agent_name}", "enforces_learning_protocol_on", f"{bridge_rel}/skills/matrix-learning-protocol/SKILL.md", "transversal")
        if level == 3:
            add_edge("agent_trinity", f"agent_{agent_name}", "monitors_scope_of", "core/level-2-governance/trinity.md", "transversal")
            add_edge("agent_smith", f"agent_{agent_name}", "supervises_containment_of", "core/level-2-governance/smith.md", "transversal")
            if agent_name != "tank":
                add_edge("agent_tank", f"agent_{agent_name}", "routes_sipoc_communication_with", "core/level-3-domain-controllers/tank.md", "transversal")

    # 2. Lifecycle Hooks (Plane 0)
    hooks_rel = f"{bridge_rel}/hooks.json"
    hook_descs = {
        "SessionStart": "Abre a sessão: aciona Neo (integridade) e Tank (Handoff.md quando aplicável).",
        "PreInvocation": "Portão de entrada: Neo audita segurança, Oracle roteia via _registry.json e Twins avalia provedores opt-in.",
        "PreToolUse": "Valida argumentos no Neo e permissões/core/ no Keymaster antes da execução.",
        "PostToolUse": "Inspeciona saída no Neo, registra falhas no Bugs e telemetria no Twins.",
        "Stop": "Portão de saída: Neo audita saída final, Smith contém alertas críticos e Morpheus cobra aprendizado.",
    }
    hooks_path = root / hooks_rel
    if hooks_path.is_file():
        hooks_data = json.loads(hooks_path.read_text(encoding="utf-8"))
        hooks_map = hooks_data.get("archmatrix-level-0-to-3") or hooks_data.get("hooks") or {}
        for hook_name in hooks_map:
            add_node(
                _norm_id("hook", hook_name),
                f"Hook: {hook_name}",
                "code",
                hooks_rel,
                entity_kind="hook",
                description=hook_descs.get(hook_name, f"Hook de ciclo de vida {hook_name} do ARCHMATRIX."),
            )

    hook_wiring = [
        ("hook_sessionstart", "agent_neo", "triggers_security_gate", "primary"),
        ("hook_sessionstart", "agent_tank", "triggers_handoff_check", "primary"),
        ("hook_preinvocation", "agent_neo", "audits_input", "primary"),
        ("hook_preinvocation", "agent_oracle", "routes_via_registry", "primary"),
        ("hook_preinvocation", "agent_architect", "verifies_catalog_and_graph", "primary"),
        ("hook_preinvocation", "agent_twins", "checks_token_offload", "primary"),
        ("hook_pretooluse", "agent_neo", "scans_tool_args", "primary"),
        ("hook_pretooluse", "agent_keymaster", "validates_clearance", "primary"),
        ("hook_posttooluse", "agent_neo", "scans_tool_output", "primary"),
        ("hook_posttooluse", "agent_bugs", "captures_failures", "primary"),
        ("hook_posttooluse", "agent_twins", "logs_model_telemetry", "transversal"),
        ("hook_stop", "agent_neo", "audits_final_output", "primary"),
        ("hook_stop", "agent_smith", "triggers_containment_if_alert", "primary"),
        ("hook_stop", "agent_morpheus", "enforces_learning", "primary"),
    ]
    for src, dst, rel, tier in hook_wiring:
        add_edge(src, dst, rel, hooks_rel, tier)

    # 3. Core Hierarchy & Collaborations
    core_edges = [
        ("agent_neo", "agent_oracle", "releases_validated_input_to", "primary"),
        ("agent_neo", "agent_architect", "approves_catalog_changes", "primary"),
        ("agent_oracle", "agent_trinity", "dispatches_lean_plan_to", "primary"),
        ("agent_oracle", "agent_morpheus", "signals_coverage_gaps_to", "primary"),
        ("agent_trinity", "agent_tank", "enforces_scope_via", "primary"),
        ("agent_smith", "agent_swarm", "commands_adversarial_probing", "primary"),
        ("agent_swarm", "agent_smith", "reports_breakage_diagnostics_to", "primary"),
        ("agent_tank", "agent_keymaster", "validates_clearance_with", "primary"),
        ("agent_twins", "agent_tank", "exchanges_sipoc_payloads_with", "primary"),
        ("agent_twins", "agent_cypher", "exchanges_code_feedback_with", "primary"),
        ("agent_bugs", "agent_morpheus", "triggers_lesson_recording", "primary"),
        ("agent_architect", "agent_oracle", "provides_registry_and_graph_to", "transversal"),
        ("agent_trinity", "agent_smith", "escalates_drift_to", "transversal"),
        ("agent_morpheus", "agent_tank", "transports_learning_via", "transversal"),
        ("agent_architect", "agent_tank", "transports_catalog_updates_via", "transversal"),
        ("agent_bugs", "agent_smith", "triggers_containment_on_failure", "transversal"),
        ("agent_neo", "agent_smith", "triggers_containment_on_breach", "transversal"),
        ("agent_keymaster", "agent_smith", "triggers_containment_on_violation", "transversal"),
        ("agent_smith", "agent_cypher", "orders_security_hardening_to", "transversal"),
        ("agent_smith", "agent_architect", "syncs_quarantine_registry_with", "transversal"),
        ("agent_mouse", "agent_bugs", "shares_findings_with", "transversal"),
        ("agent_mouse", "agent_morpheus", "feeds_constructive_critique_to", "transversal"),
        ("agent_mouse", "agent_cypher", "critiques_code_and_arch_of", "transversal"),
        ("agent_mouse", "agent_merovingian", "critiques_ui_design_of", "transversal"),
        ("agent_mouse", "agent_swarm", "escalates_suspected_flaws_to", "transversal"),
        ("agent_twins", "agent_oracle", "aligns_token_economy_with", "transversal"),
        ("agent_twins", "agent_trinity", "aligns_guardrails_with", "transversal"),
        ("agent_brown", "agent_neo", "validates_pii_and_claims_with", "transversal"),
        ("agent_brown", "agent_mouse", "submits_copy_and_campaigns_to", "transversal"),
        ("agent_brown", "agent_merovingian", "aligns_narrative_and_visuals_with", "transversal"),
        ("agent_brown", "agent_niobe", "validates_audience_denominators_with", "transversal"),
        ("agent_brown", "agent_jones", "validates_campaign_roi_with", "transversal"),
    ]
    for src, dst, rel, tier in core_edges:
        add_edge(src, dst, rel, "core/governance-knowledge/UNIVERSAL_CHARTER.md", tier)

    # 4. Core / Governance Skills
    bridge_skills = [
        ("skill_handoff", "Handoff.md", f"{bridge_rel}/skills/handoff/SKILL.md", "agent_tank", "tank"),
        ("skill_matrix_parallel_dispatch", "Parallel Dispatch", f"{bridge_rel}/skills/matrix-parallel-dispatch/SKILL.md", "agent_tank", "tank"),
        ("skill_matrix_safe_research", "Safe Research", f"{bridge_rel}/skills/matrix-safe-research/SKILL.md", "agent_morpheus", "bugs"),
        ("skill_matrix_learning_protocol", "Learning Protocol", f"{bridge_rel}/skills/matrix-learning-protocol/SKILL.md", "agent_morpheus", "bugs"),
        ("skill_graph_neural_network", "Neural Graph", "scripts/build_archmatrix_graph.py", "agent_architect", "cypher"),
    ]
    for sid, label, sfile, owner, parent_ctrl in bridge_skills:
        desc = _extract_frontmatter_description(root, sfile)
        if not desc and sid == "skill_graph_neural_network":
            desc = "Rede neural interativa 3D do ARCHMATRIX (agentes, skills, hooks, telemetria e fluxos de demanda), mantida pelo Architect."
        add_node(sid, label, "document", sfile, entity_kind="core_skill", parent_controller=parent_ctrl, description=desc)
        add_edge(owner, sid, "operates_skill", sfile, "primary")
        add_edge("agent_oracle", sid, "triages_skill", "core/level-1-orchestration/oracle.md", "transversal")
        add_edge("agent_architect", sid, "catalogs_skill", "core/level-1-orchestration/architect.md", "transversal")

    add_edge("agent_mouse", "skill_graph_neural_network", "checks_cross_impact_in", "core/level-3-domain-controllers/mouse.md", "transversal")
    add_edge("agent_swarm", "skill_graph_neural_network", "maps_attack_surfaces_in", "core/level-3-domain-controllers/swarm.md", "transversal")

    # 4b. Recommended Skill Packs (core/governance-knowledge/recommended-skills-matrix.json)
    rec_matrix_rel = "core/governance-knowledge/recommended-skills-matrix.json"
    rec_matrix_path = root / rec_matrix_rel
    rec_matrix = json.loads(rec_matrix_path.read_text(encoding="utf-8")) if rec_matrix_path.is_file() else {}
    for pack in rec_matrix.get("skill_packs") or []:
        if not isinstance(pack, dict) or not pack.get("id"):
            continue
        pack_id = str(pack["id"])
        sid = _norm_id("skill_pack", pack_id)
        primary_l3 = str(pack.get("primary_l3") or "cypher")
        correlated_l3 = [str(x) for x in (pack.get("correlated_l3") or [])]
        skills_list = [str(x) for x in (pack.get("skills") or [])]
        desc = str(pack.get("description") or "").strip()
        if skills_list:
            desc = f"{desc} Skills: {', '.join(skills_list)}." if desc else f"Skills: {', '.join(skills_list)}."
        add_node(
            sid,
            str(pack.get("display_name") or pack_id),
            "document",
            rec_matrix_rel,
            entity_kind="core_skill",
            parent_controller=primary_l3,
            description=desc,
            skills=skills_list,
            correlated_l3=correlated_l3,
        )
        add_edge(f"agent_{primary_l3}", sid, "owns_skill_pack", rec_matrix_rel, "primary")
        for corr in correlated_l3:
            if corr != primary_l3:
                add_edge(f"agent_{corr}", sid, "collaborates_on_skill_pack", rec_matrix_rel, "transversal")
        add_edge("agent_oracle", sid, "routes_skill_pack", rec_matrix_rel, "transversal")

    # 5. Tiering & Opt-in External Providers (Twins -> Hydrogen / Opt-in Gateways)
    twins_file = f"{bridge_rel}/orchestrators/twins-providers.json"
    add_node(
        "tier_hydrogen",
        "Hydrogen Tier (Local Fast)",
        "concept",
        f"{bridge_rel}/executors/hydrogen-loop.json",
        entity_kind="external_provider",
        parent_controller="twins",
        description="Tier econômico local (IDE-agnostic, loop<=3) usado para execução L4 e fallback transparente do Twins.",
    )
    add_edge("agent_twins", "tier_hydrogen", "falls_back_to", f"{bridge_rel}/executors/hydrogen-loop.json", "primary")
    add_edge("agent_oracle", "tier_hydrogen", "routes_l4_execution_to", f"{bridge_rel}/executors/hydrogen-loop.json", "transversal")

    for prov in _load_optin_twins_providers():
        pid = str(prov["id"])
        pnid = _norm_id("extprov", pid)
        add_node(
            pnid,
            str(prov.get("display_name") or pid),
            "concept",
            "~/.archmatrix/twins-providers.json",
            entity_kind="external_provider",
            parent_controller="twins",
            description=f"Provedor externo opt-in ({prov.get('transport', 'mcp')}) gerenciado pelo Twins.",
        )
        add_edge("agent_twins", pnid, "routes_offload_to", twins_file, "primary")
        add_edge("agent_oracle", pnid, "evaluates_quota_of", twins_file, "transversal", "INFERRED", 0.95)

    # 6. Thematic Sections, Skills & L4 Agents from _registry.json
    for reg_rel, list_key, prefix in (
        ("plugins/_registry.json", "plugins", "psec"),
        ("agents/_registry.json", "agents", "asec"),
    ):
        reg_path = root / reg_rel
        if not reg_path.is_file():
            continue
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        for sec in reg.get("sections", []):
            sec_id = sec["section_id"]
            ctrl = sec.get("domain_controller", "cypher")
            nid = _norm_id(prefix, sec_id)
            add_node(
                nid,
                f"{sec_id} ({sec.get('entity_count', 0)})",
                "concept",
                reg_rel,
                domain_controller=ctrl,
                parent_controller=ctrl,
                entity_kind="section",
                description=f"Seção temática '{sec.get('title', sec_id)}' com {sec.get('entity_count', 0)} entidade(s), sob coordenação de {ctrl}.",
            )
            add_edge(f"agent_{ctrl}", nid, "coordinates_section", reg_rel, "primary")
            add_edge("agent_architect", nid, "catalogs_section", reg_rel, "transversal")
            add_edge("agent_oracle", nid, "triages_section", reg_rel, "transversal", "INFERRED", 0.95)

        for item in reg.get(list_key, []):
            ent_id = item["id"]
            ent_nid = _norm_id("l4", ent_id)
            sec_nid = _norm_id(prefix, item["section"])
            ctrl = item.get("domain_controller", "cypher")
            alias = item.get("alias") or ent_id
            triggers = list(item.get("triggers") or [])
            doc_file = "SKILL.md" if list_key == "plugins" else "AGENT.md"
            ent_desc = _extract_frontmatter_description(root, f"{item['path']}/{doc_file}")
            if not ent_desc:
                ent_desc = f"Entidade Nível 4 ({alias}) da seção {item['section']}, coordenada por {ctrl}."
            add_node(
                ent_nid,
                f"{ent_id}: {alias}",
                "document",
                item["path"],
                entity_kind="l4_agent",
                parent_controller=ctrl,
                triggers=triggers[:6],
                description=ent_desc,
            )
            add_edge(f"agent_{ctrl}", ent_nid, "supervises_domain_of", reg_rel, "primary")
            add_edge(sec_nid, ent_nid, "contains_l4_entity", reg_rel, "transversal")
            add_edge("agent_oracle", ent_nid, "triages_l4_entity", "core/level-1-orchestration/oracle.md", "transversal")
            add_edge("agent_architect", ent_nid, "catalogs_l4_entity", "core/level-1-orchestration/architect.md", "transversal")
            add_edge("agent_morpheus", ent_nid, "enforces_learning_protocol_on", f"{bridge_rel}/skills/matrix-learning-protocol/SKILL.md", "transversal")
            add_edge("agent_smith", ent_nid, "supervises_containment_of", "core/level-2-governance/smith.md", "transversal")
            add_edge(ent_nid, "agent_mouse", "reviewed_by", "core/level-3-domain-controllers/mouse.md", "transversal")
            add_edge(ent_nid, "agent_bugs", "verified_by", "core/level-3-domain-controllers/bugs.md", "transversal")

    # 7. End-to-End Real Demand Paths
    demand_paths = [
        {
            "id": "demand_code_engineering",
            "label": "Código, API & Refatoração (Cypher + Mouse + Bugs)",
            "steps": ["hook_preinvocation", "agent_neo", "agent_oracle", "agent_architect", "agent_trinity", "agent_cypher", "tier_hydrogen", "agent_mouse", "agent_bugs", "hook_stop", "agent_neo"],
        },
        {
            "id": "demand_twins_offload",
            "label": "Offload Multi-Provedor (Oracle → Twins → Tank → Cypher)",
            "steps": ["hook_preinvocation", "agent_neo", "agent_oracle", "agent_architect", "agent_twins", "agent_tank", "agent_cypher", "tier_hydrogen", "hook_stop", "agent_neo"],
        },
        {
            "id": "demand_redteam_chaos",
            "label": "Teste Adversarial & Contenção (Swarm → Smith)",
            "steps": ["hook_preinvocation", "agent_neo", "agent_smith", "agent_swarm", "agent_mouse", "agent_smith", "agent_cypher", "agent_morpheus", "hook_stop", "agent_neo"],
        },
        {
            "id": "demand_ui_ux_design",
            "label": "UI/UX & Design Visual (Merovingian + Mouse)",
            "steps": ["hook_preinvocation", "agent_neo", "agent_oracle", "agent_merovingian", "agent_mouse", "hook_stop", "agent_neo"],
        },
        {
            "id": "demand_marketing_comms",
            "label": "Publicidade, Marketing & Comunicação (Brown)",
            "steps": ["hook_preinvocation", "agent_neo", "agent_oracle", "agent_brown", "agent_merovingian", "agent_mouse", "agent_niobe", "agent_jones", "hook_stop", "agent_neo"],
        },
        {
            "id": "demand_data_contracts",
            "label": "Dados, Analytics & Contratos (Niobe)",
            "steps": ["hook_preinvocation", "agent_neo", "agent_oracle", "agent_niobe", "agent_bugs", "hook_stop", "agent_neo"],
        },
        {
            "id": "demand_science_research",
            "label": "Pesquisa Científica & Literatura (Jackson)",
            "steps": ["hook_preinvocation", "agent_neo", "agent_oracle", "agent_jackson", "agent_bugs", "hook_stop", "agent_neo"],
        },
        {
            "id": "demand_bim_cad_3d",
            "label": "3D, CAD & BIM (Thompson)",
            "steps": ["hook_preinvocation", "agent_neo", "agent_oracle", "agent_thompson", "agent_mouse", "hook_stop", "agent_neo"],
        },
        {
            "id": "demand_skill_research",
            "label": "Pesquisa Segura & Catalogação (Morpheus + Architect)",
            "steps": ["hook_preinvocation", "agent_neo", "agent_morpheus", "skill_matrix_safe_research", "agent_bugs", "agent_architect", "skill_graph_neural_network", "hook_stop", "agent_neo"],
        },
        {
            "id": "demand_session_handoff",
            "label": "Continuidade de Projeto (Handoff.md)",
            "steps": ["hook_sessionstart", "agent_neo", "agent_tank", "skill_handoff", "hook_stop", "agent_neo"],
        },
    ]

    commit_sha = "workspace"
    if (root / ".git").exists():
        proc = subprocess.run(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(root),
            text=True,
            encoding="utf-8",
            capture_output=True,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            commit_sha = proc.stdout.strip()

    return {
        "directed": True,
        "multigraph": False,
        "graph": {
            "name": "ARCHMATRIX Governance Neural Network",
            "maintainer": "architect",
            "built_at_commit": commit_sha,
            "demand_paths": demand_paths,
            "telemetry_total_node_activations": int(sum(node_hits.values())),
            "telemetry_total_edge_activations": int(sum(edge_hits.values())),
        },
        "nodes": list(nodes.values()),
        "links": links,
    }


def render_graph_report(graph_data: dict[str, Any]) -> str:
    """Render a deterministic Markdown architecture & topology report (no external CLI required)."""
    nodes = graph_data.get("nodes", [])
    links = graph_data.get("links", [])
    meta = graph_data.get("graph", {})
    node_by_id = {n["id"]: n for n in nodes}

    deg: Counter[str] = Counter()
    for l in links:
        deg[l["source"]] += 1
        deg[l["target"]] += 1

    inferred = [l for l in links if l.get("confidence") == "INFERRED"]
    extracted = len(links) - len(inferred)
    ext_pct = round((extracted * 100) / max(1, len(links)))
    inf_pct = 100 - ext_pct

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    lines = [
        f"# Graph Report - ARCHMATRIX ({today})",
        "",
        "## Summary",
        f"- {len(nodes)} nodes · {len(links)} edges · {len(meta.get('demand_paths', []))} end-to-end demand paths",
        f"- Extraction: {ext_pct}% EXTRACTED · {inf_pct}% INFERRED",
        f"- Telemetry: {meta.get('telemetry_total_node_activations', 0)} node activations · {meta.get('telemetry_total_edge_activations', 0)} edge activations",
        "",
        "## Graph Freshness",
        f"- Built from commit: `{meta.get('built_at_commit', 'workspace')}`",
        "- Run `python scripts/build_archmatrix_graph.py` after catalog or agent changes.",
        "",
        "## God Nodes (most connected abstractions)",
    ]
    for idx, (nid, count) in enumerate(deg.most_common(10), 1):
        lbl = node_by_id.get(nid, {}).get("label", nid)
        lines.append(f"{idx}. `{lbl}` - {count} edges")

    lines.extend(["", "## Layer & Domain Hubs"])
    for layer in ("L0", "L1", "L2", "L3"):
        layer_nodes = [n["label"] for n in nodes if n.get("entity_kind") == "core_agent" and n.get("layer") == layer]
        lines.append(f"- **{layer}:** {', '.join(layer_nodes)}")

    if inferred:
        lines.extend(["", "## Inferred Triage & Provider Bridges"])
        for l in inferred[:10]:
            s_lbl = node_by_id.get(l["source"], {}).get("label", l["source"])
            t_lbl = node_by_id.get(l["target"], {}).get("label", l["target"])
            lines.append(f"- `{s_lbl}` --{l['relation']}--> `{t_lbl}` [INFERRED]")

    lines.append("")
    return "\n".join(lines)


def render_3d_html(graph_data: dict[str, Any]) -> str:
    """Render a self-contained, offline 3D rotatable neural network HTML viewer."""
    payload = json.dumps(graph_data, ensure_ascii=False)
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>ARCHMATRIX Neural Network 3D</title>
<style>
  :root {{
    --bg: #0b0f17;
    --panel: #111722;
    --border: rgba(255, 255, 255, 0.08);
    --text: #e6edf5;
    --text-dim: #9aa7b8;
    --accent: #38bdf8;
    --signal: #f43f5e;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    background: var(--bg);
    color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Inter, sans-serif;
    display: flex;
    height: 100vh;
    overflow: hidden;
    font-variant-numeric: tabular-nums;
  }}
  #stage-wrap {{
    position: relative;
    flex: 1;
    overflow: hidden;
    cursor: grab;
  }}
  #stage-wrap:active {{ cursor: grabbing; }}
  canvas {{ display: block; width: 100%; height: 100%; }}
  #hud-top {{
    position: absolute;
    top: 14px;
    left: 14px;
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    align-items: center;
    background: rgba(17, 23, 34, 0.88);
    border: 1px solid var(--border);
    padding: 8px 12px;
    border-radius: 8px;
    backdrop-filter: blur(8px);
    font-size: 12px;
    color: var(--text-dim);
  }}
  #hud-top strong {{ color: var(--text); font-weight: 600; }}
  .btn {{
    background: rgba(255, 255, 255, 0.05);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 12px;
    cursor: pointer;
  }}
  .btn:hover {{ background: rgba(56, 189, 248, 0.16); border-color: rgba(56, 189, 248, 0.45); }}
  .btn.active {{ background: rgba(56, 189, 248, 0.22); border-color: var(--accent); color: #fff; }}
  #hud-legend {{
    position: absolute;
    bottom: 14px;
    left: 14px;
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
    background: rgba(17, 23, 34, 0.86);
    border: 1px solid var(--border);
    padding: 8px 12px;
    border-radius: 8px;
    font-size: 11px;
    color: var(--text-dim);
  }}
  .leg {{ display: flex; align-items: center; gap: 5px; }}
  .dot {{ width: 9px; height: 9px; border-radius: 50%; display: inline-block; }}
  #sidebar {{
    width: 340px;
    background: var(--panel);
    border-left: 1px solid var(--border);
    display: flex;
    flex-direction: column;
    overflow: hidden;
  }}
  .side-block {{
    padding: 12px 14px;
    border-bottom: 1px solid var(--border);
  }}
  .side-label {{
    font-size: 11px;
    color: var(--text-dim);
    margin-bottom: 6px;
    font-weight: 600;
  }}
  input, select {{
    width: 100%;
    background: var(--bg);
    border: 1px solid var(--border);
    color: var(--text);
    padding: 7px 10px;
    border-radius: 6px;
    font-size: 12px;
    outline: none;
  }}
  input:focus, select:focus {{ border-color: var(--accent); }}
  #search-results {{
    max-height: 130px;
    overflow-y: auto;
    margin-top: 6px;
  }}
  .item {{
    padding: 5px 8px;
    border-radius: 5px;
    font-size: 12px;
    cursor: pointer;
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }}
  .item:hover {{ background: rgba(255, 255, 255, 0.06); }}
  #inspector {{
    flex: 1;
    overflow-y: auto;
    padding: 14px;
    font-size: 12px;
    line-height: 1.55;
  }}
  .kv {{ margin-bottom: 6px; color: var(--text-dim); }}
  .kv b {{ color: var(--text); }}
  .desc-box {{
    margin: 8px 0 10px;
    padding: 8px 10px;
    background: rgba(56, 189, 248, 0.08);
    border: 1px solid rgba(56, 189, 248, 0.22);
    border-radius: 6px;
    color: #dbe7f3;
    line-height: 1.5;
  }}
  .rel-list {{ margin-top: 6px; display: flex; flex-direction: column; gap: 4px; }}
  .rel-chip {{
    padding: 5px 8px;
    border: 1px solid var(--border);
    border-radius: 6px;
    cursor: pointer;
    font-size: 11px;
    color: var(--text-dim);
  }}
  .rel-chip:hover {{ border-color: var(--accent); color: var(--text); }}
  .rel-chip span {{ color: var(--accent); font-weight: 500; }}
  .step-badge {{
    display: inline-block;
    min-width: 18px;
    text-align: center;
    background: var(--signal);
    color: #fff;
    border-radius: 9px;
    font-size: 10px;
    font-weight: 600;
    margin-right: 6px;
    padding: 0 5px;
  }}
</style>
</head>
<body>
<div id="stage-wrap">
  <canvas id="canvas"></canvas>
  <div id="hud-top">
    <strong>ARCHMATRIX 3D Neural Network</strong>
    <span id="stats"></span>
    <button class="btn active" id="btn-autorotate">Auto-girar</button>
    <button class="btn" id="btn-labels">Rótulos: Foco</button>
    <button class="btn" id="btn-reset">Resetar câmera</button>
  </div>
  <div id="hud-legend">
    <div class="leg"><i class="dot" style="background:#ef4444"></i>Plano 0: Neo / Hooks / L1</div>
    <div class="leg"><i class="dot" style="background:#a855f7"></i>Plano 1: Governança (L2)</div>
    <div class="leg"><i class="dot" style="background:#38bdf8"></i>Plano 2: Controladores (L3)</div>
    <div class="leg"><i class="dot" style="background:#22c55e"></i>Skills & Provedores</div>
    <div class="leg"><i class="dot" style="background:#64748b"></i>L4 & Seções</div>
    <div class="leg"><i class="dot" style="background:#f43f5e"></i>Sinal de Demanda (início → fim)</div>
  </div>
</div>
<aside id="sidebar">
  <div class="side-block">
    <div class="side-label">Rastrear demanda real (início → fim)</div>
    <select id="demand-filter">
      <option value="">Visão estrutural (dono e delegação)</option>
    </select>
  </div>
  <div class="side-block">
    <div class="side-label">Buscar agente, skill, seção ou trigger</div>
    <input id="search" type="text" placeholder="Ex: mouse, swarm, twins, niobe..." />
    <div id="search-results"></div>
  </div>
  <div id="inspector">
    <div class="kv">A vista padrão mostra apenas <b>dono e delegação</b> com espessura/brilho pelo <b>uso real</b>. Clique em qualquer nó para revelar as conexões transversais e a descrição.</div>
  </div>
</aside>
<script>
const GRAPH = {payload};
const DEMAND_PATHS = (GRAPH.graph && GRAPH.graph.demand_paths) || [];

const KIND_COLOR = {{
  core_agent_L0: "#ef4444",
  core_agent_L1: "#f59e0b",
  core_agent_L2: "#a855f7",
  core_agent_L3: "#38bdf8",
  hook: "#10b981",
  core_skill: "#22c55e",
  external_provider: "#f97316",
  section: "#64748b",
  l4_agent: "#94a3b8",
}};

function nodeColor(n) {{
  if (n.entity_kind === "core_agent") return KIND_COLOR["core_agent_" + (n.layer || "L3")] || "#38bdf8";
  return KIND_COLOR[n.entity_kind] || "#64748b";
}}

function nodeRadius(n) {{
  const base =
    n.entity_kind === "core_agent"
      ? (n.layer === "L0" ? 12 : (n.layer === "L1" || n.layer === "L2" ? 9.5 : 8))
      : (n.entity_kind === "hook" || n.entity_kind === "core_skill" ? 6.5 : (n.entity_kind === "external_provider" ? 6 : 5));
  const boost = Math.min(4.5, Math.log1p(n.usage_count || 0) * 0.7);
  return base + boost;
}}

function shortLabel(n) {{
  return n.label
    .replace(/\\s*\\(L\\d\\)$/, "")
    .replace(/^Hook:\\s*/, "")
    .slice(0, 24);
}}

const l3Controllers = GRAPH.nodes
  .filter(n => n.entity_kind === "core_agent" && n.layer === "L3")
  .map(n => n.id.replace(/^agent_/, ""));

const controllerAngles = {{}};
l3Controllers.forEach((c, i) => {{
  controllerAngles[c] = (2 * Math.PI * i) / Math.max(1, l3Controllers.length);
}});

const childBuckets = {{}};
GRAPH.nodes.forEach(n => {{
  if (n.entity_kind !== "core_agent" && n.entity_kind !== "hook") {{
    const p = n.parent_controller || "cypher";
    if (!childBuckets[p]) childBuckets[p] = [];
    childBuckets[p].push(n.id);
  }}
}});

const l1Nodes = GRAPH.nodes.filter(n => n.entity_kind === "core_agent" && n.layer === "L1").map(n => n.id);
const l2Nodes = GRAPH.nodes.filter(n => n.entity_kind === "core_agent" && n.layer === "L2").map(n => n.id);
const hookNodes = GRAPH.nodes.filter(n => n.entity_kind === "hook").map(n => n.id);

const nodes = GRAPH.nodes.map(n => {{
  let x = 0, y = 0, z = 0;
  if (n.entity_kind === "core_agent" && n.layer === "L0") {{
    x = 0; y = -265; z = 0;
  }} else if (n.entity_kind === "core_agent" && n.layer === "L1") {{
    const i = l1Nodes.indexOf(n.id);
    const ang = (2 * Math.PI * i) / Math.max(1, l1Nodes.length) + 0.4;
    x = 130 * Math.cos(ang); y = -195; z = 130 * Math.sin(ang);
  }} else if (n.entity_kind === "hook") {{
    const i = hookNodes.indexOf(n.id);
    const ang = (2 * Math.PI * i) / Math.max(1, hookNodes.length);
    x = 245 * Math.cos(ang); y = -195; z = 245 * Math.sin(ang);
  }} else if (n.entity_kind === "core_agent" && n.layer === "L2") {{
    const i = l2Nodes.indexOf(n.id);
    const ang = (2 * Math.PI * i) / Math.max(1, l2Nodes.length) + 0.5;
    x = 195 * Math.cos(ang); y = -80; z = 195 * Math.sin(ang);
  }} else if (n.entity_kind === "core_agent" && n.layer === "L3") {{
    const cname = n.id.replace(/^agent_/, "");
    const ang = controllerAngles[cname] || 0;
    x = 325 * Math.cos(ang); y = 70; z = 325 * Math.sin(ang);
  }} else {{
    const p = n.parent_controller || "cypher";
    const baseAng = controllerAngles[p] !== undefined ? controllerAngles[p] : 0;
    const bucket = childBuckets[p] || [n.id];
    const pos = bucket.indexOf(n.id);
    const count = bucket.length;
    const ring = Math.floor(pos / 6);
    const inRing = pos % 6;
    const spread = Math.min(0.42, count * 0.065);
    const ang = baseAng + (count > 1 ? ((inRing / Math.max(1, Math.min(5, count - 1))) - 0.5) * spread : 0);
    const rad = 360 + ring * 68 + (n.entity_kind === "l4_agent" ? 30 : 0);
    x = rad * Math.cos(ang);
    y = 220 + ring * 26;
    z = rad * Math.sin(ang);
  }}
  return {{
    ...n,
    short: shortLabel(n),
    x, y, z,
    color: nodeColor(n),
    r: nodeRadius(n),
  }};
}});

const nodeById = Object.fromEntries(nodes.map(n => [n.id, n]));
const links = (GRAPH.links || []).filter(l => nodeById[l.source] && nodeById[l.target]);

const adjOut = {{}}, adjIn = {{}};
nodes.forEach(n => {{ adjOut[n.id] = []; adjIn[n.id] = []; }});
links.forEach(l => {{
  adjOut[l.source].push(l);
  adjIn[l.target].push(l);
}});

const totalUsage = (GRAPH.graph && GRAPH.graph.telemetry_total_node_activations) || 0;
const primaryCount = links.filter(l => l.edge_tier === "primary").length;
document.getElementById("stats").textContent = `${{nodes.length}} nós · ${{primaryCount}} fluxos principais (${{links.length}} total) · ${{totalUsage}} acionamentos reais`;

const demandSelect = document.getElementById("demand-filter");
DEMAND_PATHS.forEach(d => {{
  const opt = document.createElement("option");
  opt.value = d.id;
  opt.textContent = d.label;
  demandSelect.appendChild(opt);
}});

const canvas = document.getElementById("canvas");
const ctx = canvas.getContext("2d");
const wrap = document.getElementById("stage-wrap");

let width = 800, height = 600;
function resize() {{
  const dpr = window.devicePixelRatio || 1;
  width = wrap.clientWidth;
  height = wrap.clientHeight;
  canvas.width = width * dpr;
  canvas.height = height * dpr;
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}}
window.addEventListener("resize", resize);
resize();

let yaw = 0.55, pitch = 0.24, zoom = 1.4, panX = 0, panY = 0;
let autoRotate = true;
let labelMode = "focus";
let selectedId = null;
let hoveredId = null;
let activeDemandId = "";
let signalPhase = 0;
let projected = [];

function getActiveDemand() {{
  return DEMAND_PATHS.find(d => d.id === activeDemandId) || null;
}}

function project(n) {{
  const cy = Math.cos(yaw), sy = Math.sin(yaw);
  const cp = Math.cos(pitch), sp = Math.sin(pitch);
  const x1 = n.x * cy - n.z * sy;
  const z1 = n.x * sy + n.z * cy;
  const y2 = n.y * cp - z1 * sp;
  const z2 = n.y * sp + z1 * cp;
  const fov = 960 * zoom;
  const depth = Math.max(140, fov + z2 + 230);
  const scale = fov / depth;
  return {{
    node: n,
    sx: width / 2 + panX + x1 * scale,
    sy: height / 2 + panY + y2 * scale,
    z: z2,
    scale,
  }};
}}

function draw() {{
  if (autoRotate) yaw += 0.0024;
  signalPhase = (signalPhase + 0.018) % 1;
  ctx.clearRect(0, 0, width, height);

  const demand = getActiveDemand();
  const demandSteps = demand ? demand.steps.filter(id => nodeById[id]) : [];
  const demandNodeSet = new Set(demandSteps);
  const demandStepIndex = {{}};
  demandSteps.forEach((id, i) => {{ if (!(id in demandStepIndex)) demandStepIndex[id] = i + 1; }});

  let selectedNeighbors = null;
  if (!demand && selectedId) {{
    selectedNeighbors = new Set([selectedId]);
    for (const l of adjOut[selectedId] || []) selectedNeighbors.add(l.target);
    for (const l of adjIn[selectedId] || []) selectedNeighbors.add(l.source);
  }}

  const projMap = {{}};
  projected = nodes.map(n => {{
    const p = project(n);
    projMap[n.id] = p;
    return p;
  }});

  for (const l of links) {{
    const isSelectedEdge = selectedId && (l.source === selectedId || l.target === selectedId);
    if (l.edge_tier === "transversal" && !isSelectedEdge) continue;

    const a = projMap[l.source], b = projMap[l.target];
    const usage = l.usage_count || 0;
    const usageWidth = 0.85 + Math.min(3.4, Math.log1p(usage) * 0.65);

    ctx.beginPath();
    ctx.moveTo(a.sx, a.sy);
    ctx.lineTo(b.sx, b.sy);

    if (demand) {{
      ctx.strokeStyle = "rgba(148, 163, 184, 0.06)";
      ctx.lineWidth = 0.7;
      ctx.setLineDash([]);
    }} else if (selectedId) {{
      if (isSelectedEdge) {{
        ctx.strokeStyle = l.edge_tier === "primary" ? "rgba(56, 189, 248, 0.85)" : "rgba(168, 85, 247, 0.55)";
        ctx.lineWidth = l.edge_tier === "primary" ? Math.max(1.6, usageWidth) : 1.1;
        ctx.setLineDash(l.edge_tier === "transversal" ? [4, 4] : []);
      }} else {{
        ctx.strokeStyle = "rgba(148, 163, 184, 0.05)";
        ctx.lineWidth = 0.6;
        ctx.setLineDash([]);
      }}
    }} else {{
      const alpha = Math.min(0.75, 0.18 + Math.log1p(usage) * 0.11);
      ctx.strokeStyle = usage > 0 ? `rgba(56, 189, 248, ${{alpha.toFixed(2)}})` : "rgba(148, 163, 184, 0.16)";
      ctx.lineWidth = usageWidth;
      ctx.setLineDash([]);
    }}
    ctx.stroke();
  }}
  ctx.setLineDash([]);

  if (demandSteps.length >= 2) {{
    const segCount = demandSteps.length - 1;
    const activeFloat = signalPhase * segCount;
    for (let i = 0; i < segCount; i++) {{
      const a = projMap[demandSteps[i]];
      const b = projMap[demandSteps[i + 1]];
      ctx.beginPath();
      ctx.moveTo(a.sx, a.sy);
      ctx.lineTo(b.sx, b.sy);
      ctx.strokeStyle = "rgba(244, 63, 94, 0.88)";
      ctx.lineWidth = 2.6;
      ctx.stroke();

      const localT = activeFloat - i;
      if (localT >= 0 && localT <= 1) {{
        const px = a.sx + (b.sx - a.sx) * localT;
        const py = a.sy + (b.sy - a.sy) * localT;
        ctx.beginPath();
        ctx.arc(px, py, 5.5, 0, Math.PI * 2);
        ctx.fillStyle = "#ffffff";
        ctx.fill();
        ctx.beginPath();
        ctx.arc(px, py, 10, 0, Math.PI * 2);
        ctx.fillStyle = "rgba(244, 63, 94, 0.42)";
        ctx.fill();
      }}
    }}
  }}

  projected.sort((a, b) => b.z - a.z);
  for (const p of projected) {{
    const n = p.node;
    const inDemand = demand ? demandNodeSet.has(n.id) : false;
    const inSelected = selectedNeighbors ? selectedNeighbors.has(n.id) : true;
    const isHot = demand ? inDemand : inSelected;
    const rad = Math.max(2.5, n.r * p.scale * 1.1);
    const usage = n.usage_count || 0;

    ctx.globalAlpha = isHot ? Math.min(1, Math.max(0.48, p.scale * 1.05)) : 0.1;

    if (isHot && (usage > 0 || inDemand)) {{
      ctx.beginPath();
      ctx.arc(p.sx, p.sy, rad + Math.min(9, Math.log1p(usage) * 1.6 + (inDemand ? 4 : 0)), 0, Math.PI * 2);
      ctx.fillStyle = inDemand ? "rgba(244, 63, 94, 0.28)" : "rgba(56, 189, 248, 0.18)";
      ctx.fill();
    }}

    ctx.beginPath();
    ctx.arc(p.sx, p.sy, rad, 0, Math.PI * 2);
    ctx.fillStyle = inDemand ? "#f43f5e" : n.color;
    ctx.fill();

    if (n.id === selectedId || n.id === hoveredId || inDemand) {{
      ctx.lineWidth = 2;
      ctx.strokeStyle = "#ffffff";
      ctx.stroke();
    }}

    const showLabel =
      n.id === hoveredId ||
      n.id === selectedId ||
      inDemand ||
      (selectedId && isHot && p.z < 240) ||
      (!demand && !selectedId && labelMode === "core" && n.entity_kind === "core_agent" && p.z < 140) ||
      (!demand && !selectedId && labelMode === "focus" && n.entity_kind === "core_agent" && (n.layer === "L0" || n.layer === "L1" || n.layer === "L2"));

    if (showLabel) {{
      const prefix = inDemand ? `${{demandStepIndex[n.id]}}. ` : "";
      ctx.fillStyle = (n.id === hoveredId || inDemand) ? "#ffffff" : "#d8e2ef";
      ctx.font = `${{n.entity_kind === "core_agent" || inDemand ? "600 11px" : "10px"}} -apple-system, BlinkMacSystemFont, sans-serif`;
      ctx.fillText(prefix + n.short, p.sx + rad + 5, p.sy + 3);
    }}
  }}
  ctx.globalAlpha = 1;
  requestAnimationFrame(draw);
}}

function escHtml(s) {{
  return String(s || "").replace(/[&<>"']/g, c => ({{ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }}[c]));
}}

function inspectDemand(d) {{
  const el = document.getElementById("inspector");
  const steps = d.steps.filter(id => nodeById[id]);
  el.innerHTML = `
    <div class="kv"><b>Fluxo da Demanda</b></div>
    <div class="desc-box">${{escHtml(d.label)}} — caminho completo do começo ao fim (${{steps.length}} etapas com propagação de sinal).</div>
    <div class="rel-list">
      ${{steps.map((id, i) => `<div class="rel-chip" data-id="${{id}}"><span class="step-badge">${{i + 1}}</span>${{escHtml(nodeById[id].label)}}</div>`).join("")}}
    </div>
  `;
  el.querySelectorAll(".rel-chip").forEach(c => c.addEventListener("click", () => {{
    activeDemandId = "";
    demandSelect.value = "";
    inspectNode(c.dataset.id);
  }}));
}}

function inspectNode(id) {{
  selectedId = id;
  const n = nodeById[id];
  if (!n) return;
  const out = adjOut[id] || [];
  const inc = adjIn[id] || [];
  const primOut = out.filter(l => l.edge_tier === "primary");
  const primIn = inc.filter(l => l.edge_tier === "primary");
  const transOut = out.filter(l => l.edge_tier === "transversal");
  const transIn = inc.filter(l => l.edge_tier === "transversal");
  const el = document.getElementById("inspector");
  const descBlock = n.description ? `<div class="desc-box">${{escHtml(n.description)}}</div>` : "";
  const trigBlock = Array.isArray(n.triggers) && n.triggers.length
    ? `<div class="kv"><b>Triggers:</b> ${{escHtml(n.triggers.join(", "))}}</div>`
    : "";
  el.innerHTML = `
    <div class="kv"><b>${{escHtml(n.label)}}</b></div>
    ${{descBlock}}
    <div class="kv"><b>Acionamentos reais:</b> ${{n.usage_count || 0}}</div>
    <div class="kv"><b>Tipo:</b> ${{escHtml(n.entity_kind || n.file_type)}} ${{n.parent_controller ? "· Pai: " + escHtml(n.parent_controller) : ""}}</div>
    ${{trigBlock}}
    <div class="kv"><b>Fonte:</b> ${{escHtml(n.source_file)}}</div>
    <div class="side-label" style="margin-top:12px">Dono & Delegação (${{primOut.length + primIn.length}})</div>
    <div class="rel-list">
      ${{primOut.map(l => `<div class="rel-chip" data-id="${{l.target}}"><span>${{escHtml(l.relation)}}</span> → ${{escHtml(nodeById[l.target]?.label || l.target)}} ${{l.usage_count ? "(" + l.usage_count + "x)" : ""}}</div>`).join("")}}
      ${{primIn.map(l => `<div class="rel-chip" data-id="${{l.source}}">${{escHtml(nodeById[l.source]?.label || l.source)}} → <span>${{escHtml(l.relation)}}</span> ${{l.usage_count ? "(" + l.usage_count + "x)" : ""}}</div>`).join("")}}
    </div>
    <div class="side-label" style="margin-top:12px">Transversais (${{transOut.length + transIn.length}})</div>
    <div class="rel-list">
      ${{transOut.map(l => `<div class="rel-chip" data-id="${{l.target}}"><span>${{escHtml(l.relation)}}</span> → ${{escHtml(nodeById[l.target]?.label || l.target)}}</div>`).join("")}}
      ${{transIn.map(l => `<div class="rel-chip" data-id="${{l.source}}">${{escHtml(nodeById[l.source]?.label || l.source)}} → <span>${{escHtml(l.relation)}}</span></div>`).join("")}}
    </div>
  `;
  el.querySelectorAll(".rel-chip").forEach(c => c.addEventListener("click", () => inspectNode(c.dataset.id)));
}}

let dragging = false, panning = false, moved = false, lastX = 0, lastY = 0;
canvas.addEventListener("mousedown", e => {{
  dragging = true;
  moved = false;
  panning = e.button === 2 || e.shiftKey;
  lastX = e.clientX;
  lastY = e.clientY;
}});
canvas.addEventListener("contextmenu", e => e.preventDefault());
window.addEventListener("mousemove", e => {{
  if (!dragging) {{
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    let found = null;
    for (let i = projected.length - 1; i >= 0; i--) {{
      const p = projected[i];
      const rad = Math.max(7, p.node.r * p.scale * 1.4);
      if (Math.hypot(mx - p.sx, my - p.sy) <= rad) {{ found = p.node.id; break; }}
    }}
    hoveredId = found;
    wrap.style.cursor = found ? "pointer" : "grab";
    return;
  }}
  const dx = e.clientX - lastX, dy = e.clientY - lastY;
  if (Math.abs(dx) > 2 || Math.abs(dy) > 2) moved = true;
  lastX = e.clientX; lastY = e.clientY;
  if (panning) {{
    panX += dx; panY += dy;
  }} else {{
    yaw += dx * 0.007;
    pitch = Math.max(-1.45, Math.min(1.45, pitch + dy * 0.007));
  }}
}});
window.addEventListener("mouseup", e => {{
  if (dragging && !moved) {{
    const rect = canvas.getBoundingClientRect();
    const mx = e.clientX - rect.left, my = e.clientY - rect.top;
    for (let i = projected.length - 1; i >= 0; i--) {{
      const p = projected[i];
      const rad = Math.max(7, p.node.r * p.scale * 1.4);
      if (Math.hypot(mx - p.sx, my - p.sy) <= rad) {{
        activeDemandId = "";
        demandSelect.value = "";
        inspectNode(p.node.id);
        break;
      }}
    }}
  }}
  dragging = false;
}});
canvas.addEventListener("wheel", e => {{
  e.preventDefault();
  zoom = Math.max(0.4, Math.min(4.5, zoom * (e.deltaY > 0 ? 0.92 : 1.08)));
}}, {{ passive: false }});

document.getElementById("btn-autorotate").addEventListener("click", e => {{
  autoRotate = !autoRotate;
  e.target.classList.toggle("active", autoRotate);
}});
document.getElementById("btn-labels").addEventListener("click", e => {{
  labelMode = labelMode === "focus" ? "core" : "focus";
  e.target.textContent = labelMode === "focus" ? "Rótulos: Foco" : "Rótulos: Core";
  e.target.classList.toggle("active", labelMode === "core");
}});
document.getElementById("btn-reset").addEventListener("click", () => {{
  yaw = 0.55; pitch = 0.24; zoom = 1.4; panX = 0; panY = 0;
  selectedId = null; hoveredId = null; activeDemandId = ""; demandSelect.value = "";
}});
demandSelect.addEventListener("change", e => {{
  activeDemandId = e.target.value;
  selectedId = null;
  const d = getActiveDemand();
  if (d) inspectDemand(d);
}});

const searchInput = document.getElementById("search");
const searchRes = document.getElementById("search-results");
searchInput.addEventListener("input", () => {{
  const q = searchInput.value.trim().toLowerCase();
  if (!q) {{ searchRes.innerHTML = ""; return; }}
  const hits = nodes.filter(n =>
    n.label.toLowerCase().includes(q) ||
    n.id.toLowerCase().includes(q) ||
    (Array.isArray(n.triggers) && n.triggers.some(t => t.toLowerCase().includes(q)))
  ).slice(0, 15);
  searchRes.innerHTML = hits.map(h => `<div class="item" data-id="${{h.id}}">${{escHtml(h.label)}}</div>`).join("");
  searchRes.querySelectorAll(".item").forEach(el => el.addEventListener("click", () => {{
    activeDemandId = "";
    demandSelect.value = "";
    inspectNode(el.dataset.id);
  }}));
}});

requestAnimationFrame(draw);
</script>
</body>
</html>
"""


def build_and_write(
    root: Path = DEFAULT_ROOT,
    out_dir: Path | None = None,
    plugin_data: Path | None = None,
) -> dict[str, Any]:
    root = root.resolve()
    target_dir = out_dir or (root / "integrations" / "antigravity-plugin" / "archmatrix-governance" / "graphify-out")
    target_dir.mkdir(parents=True, exist_ok=True)

    graph = build_graph(root=root, plugin_data=plugin_data)
    graph_path = target_dir / "graph.json"
    graph_path.write_text(json.dumps(graph, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    report_path = target_dir / "GRAPH_REPORT.md"
    report_path.write_text(render_graph_report(graph), encoding="utf-8")

    html_path = target_dir / "graph.html"
    html_path.write_text(render_3d_html(graph), encoding="utf-8")

    return {
        "graph_path": str(graph_path),
        "report_path": str(report_path),
        "html_path": str(html_path),
        "nodes_count": len(graph["nodes"]),
        "links_count": len(graph["links"]),
        "demand_paths_count": len(graph["graph"]["demand_paths"]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build ARCHMATRIX neural network graph, report, and 3D HTML viewer.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--out-dir", type=Path, default=None)
    parser.add_argument("--plugin-data", type=Path, default=None)
    args = parser.parse_args(argv)

    summary = build_and_write(root=args.root, out_dir=args.out_dir, plugin_data=args.plugin_data)
    print(
        f"[ARCHITECT GRAPH] Built {summary['nodes_count']} nodes, {summary['links_count']} links, "
        f"{summary['demand_paths_count']} demand paths -> {summary['graph_path']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
