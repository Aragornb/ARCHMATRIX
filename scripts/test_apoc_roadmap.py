"""Deterministic unit & integration tests for Apoc L3 (Autonomous PMO & Roadmap Orchestrator)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

import apoc_roadmap as apoc

ROOT = Path(__file__).resolve().parent.parent


def test_templates_directory_and_registry() -> None:
    templates = apoc.list_templates()
    types = {t["project_type"] for t in templates}
    assert {"saas_web", "automacao_ia", "produto_fisico_ou_servico", "custom"}.issubset(types)
    for tpl in templates:
        loaded = apoc.load_template(tpl["project_type"])
        assert loaded["milestones"]
        assert loaded["tasks"]


def test_recommend_template() -> None:
    assert apoc.recommend_template("Criar SaaS web B2B com Stripe")["recommended_type"] == "saas_web"
    assert apoc.recommend_template("Construir agente LLM com MCP e automacao")["recommended_type"] == "automacao_ia"
    assert apoc.recommend_template("Orcamento de obra civil BIM/IFC")["recommended_type"] == "produto_fisico_ou_servico"
    assert apoc.recommend_template("Experimento inexplorado")["recommended_type"] == "custom"


def test_state_machine_blocks_skipped_stage() -> None:
    state = apoc.init_roadmap("automacao_ia", "p1", "IA Test")
    with pytest.raises(ValueError, match="Illegal transition"):
        apoc.transition_task(state, "T-101", "DONE", human_approved=True)


def test_human_gate_blocks_done_without_approval() -> None:
    state = apoc.init_roadmap("automacao_ia", "p2", "IA Gate")
    apoc.transition_task(state, "T-101", "IN_PROGRESS")
    apoc.transition_task(state, "T-101", "NEEDS_REVIEW")
    with pytest.raises(PermissionError, match="human_gate=true"):
        apoc.transition_task(state, "T-101", "DONE", human_approved=False)
    apoc.transition_task(state, "T-101", "DONE", human_approved=True)
    # T-201 depends on T-101 and must now be READY
    t201 = next(t for t in state["tasks"] if t["id"] == "T-201")
    assert t201["status"] == "READY"
    assert state["overall_progress_pct"] == 20


def test_rework_exhaustion_escalates_to_blocked_human_and_alerts_trinity() -> None:
    state = apoc.init_roadmap("custom", "p3", "Retry Test")
    apoc.transition_task(state, "T-101", "IN_PROGRESS")
    apoc.transition_task(state, "T-101", "NEEDS_REVIEW")
    # 1st rework
    apoc.transition_task(state, "T-101", "REWORK_REQUIRED")
    apoc.transition_task(state, "T-101", "IN_PROGRESS")
    apoc.transition_task(state, "T-101", "NEEDS_REVIEW")
    # 2nd rework
    apoc.transition_task(state, "T-101", "REWORK_REQUIRED")
    apoc.transition_task(state, "T-101", "IN_PROGRESS")
    apoc.transition_task(state, "T-101", "NEEDS_REVIEW")
    # 3rd rework -> auto BLOCKED_HUMAN + Trinity alert
    state, alerts = apoc.transition_task(state, "T-101", "REWORK_REQUIRED")
    t101 = next(t for t in state["tasks"] if t["id"] == "T-101")
    assert t101["status"] == "BLOCKED_HUMAN"
    assert alerts and alerts[0]["target"] == "trinity"
    assert alerts[0]["deviation_type"] == "rework_exhausted"


def test_ingest_task_report_emits_tank_envelope_and_dispatches() -> None:
    state = apoc.init_roadmap("saas_web", "proj_001", "Meu SaaS")
    apoc.transition_task(state, "T-101", "IN_PROGRESS")
    report = {
        "message_type": "TASK_REPORT",
        "idempotency_key": "proj_001:T-101:attempt_1",
        "project_id": "proj_001",
        "task_id": "T-101",
        "reported_by": "johnson",
        "status": "NEEDS_REVIEW",
        "artifacts_produced": [{"path": "docs/prd.md", "description": "PRD"}],
        "criteria_self_check": [{"criterion": "Escopo definido", "passed": True}],
        "blockers": [],
    }
    res = apoc.ingest_task_report(state, report, human_approved=True)
    assert res["tank_envelope"]["schema"] == "archmatrix.sipoc.v1"
    assert res["tank_envelope"]["source"] == "apoc"
    assert res["tank_envelope"]["target"] == "tank"
    dispatch_ids = {d["task_id"] for d in res["dispatches"]}
    assert {"T-201", "T-301"}.issubset(dispatch_ids)
    summary = apoc.render_executive_summary(res["state"])
    assert "Progresso Geral" in summary


def test_apoc_manifest_and_core_files_exist() -> None:
    manifest = json.loads(
        (ROOT / "core" / "level-3-domain-controllers" / "apoc-knowledge" / "apoc_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["entity"] == "apoc"
    assert manifest["level"] == 3
    assert "trinity" in manifest["integrations"]
    assert "tank" in manifest["integrations"]
    assert (ROOT / "core" / "level-3-domain-controllers" / "apoc.md").is_file()
    assert (ROOT / "integrations" / "antigravity-plugin" / "archmatrix-governance" / "agents" / "apoc.md").is_file()
    assert (
        ROOT
        / "integrations"
        / "antigravity-plugin"
        / "archmatrix-governance"
        / "skills"
        / "roadmap-orchestrator"
        / "SKILL.md"
    ).is_file()
