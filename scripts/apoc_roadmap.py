#!/usr/bin/env python3
"""Apoc L3 — Autonomous PMO & Roadmap Orchestrator runtime engine.

Implements:
- Dedicated template registry loading & project-type recommendation
- 10-state task machine with strict transition invariants
- Human-gate & retry-limit (>2 -> BLOCKED_HUMAN) enforcement
- Trinity (L2) ROUTE_DEVIATION alert emitter
- Tank (L3) SIPOC progress & handoff envelope emitter
- TASK_DISPATCH / TASK_REPORT processing & dependency unlocking
- Dual output (JSON state + concise executive Markdown)
- decisions_log.md append helper
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
TEMPLATES_DIR = ROOT / "core" / "level-3-domain-controllers" / "apoc-knowledge" / "templates"
DECISIONS_LOG = ROOT / "core" / "level-3-domain-controllers" / "apoc-knowledge" / "decisions_log.md"

VALID_STATES = (
    "BACKLOG",
    "WAITING_DEPS",
    "READY",
    "IN_PROGRESS",
    "NEEDS_REVIEW",
    "REWORK_REQUIRED",
    "BLOCKED_AGENT",
    "BLOCKED_HUMAN",
    "DONE",
    "CANCELLED",
)

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "BACKLOG": {"WAITING_DEPS", "READY", "CANCELLED"},
    "WAITING_DEPS": {"READY", "BLOCKED_HUMAN", "CANCELLED"},
    "READY": {"IN_PROGRESS", "BLOCKED_AGENT", "BLOCKED_HUMAN", "CANCELLED"},
    "IN_PROGRESS": {"NEEDS_REVIEW", "BLOCKED_AGENT", "BLOCKED_HUMAN", "CANCELLED"},
    "NEEDS_REVIEW": {"DONE", "REWORK_REQUIRED", "BLOCKED_HUMAN", "CANCELLED"},
    "REWORK_REQUIRED": {"IN_PROGRESS", "BLOCKED_HUMAN", "CANCELLED"},
    "BLOCKED_AGENT": {"READY", "IN_PROGRESS", "BLOCKED_HUMAN", "CANCELLED"},
    "BLOCKED_HUMAN": {"READY", "IN_PROGRESS", "NEEDS_REVIEW", "CANCELLED"},
    "DONE": set(),
    "CANCELLED": set(),
}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def list_templates(templates_dir: Path = TEMPLATES_DIR) -> list[dict[str, Any]]:
    templates: list[dict[str, Any]] = []
    if not templates_dir.is_dir():
        return templates
    for path in sorted(templates_dir.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        templates.append(
            {
                "project_type": data["project_type"],
                "title": data.get("title", data["project_type"]),
                "description": data.get("description", ""),
                "keywords": data.get("keywords", []),
                "milestones": data.get("milestones", []),
                "task_count": len(data.get("tasks", [])),
                "path": str(path),
            }
        )
    return templates


def load_template(project_type: str, templates_dir: Path = TEMPLATES_DIR) -> dict[str, Any]:
    candidate = templates_dir / f"{project_type}.json"
    if not candidate.is_file():
        raise FileNotFoundError(f"Unknown roadmap template '{project_type}' in {templates_dir}")
    return json.loads(candidate.read_text(encoding="utf-8"))


def recommend_template(description: str, templates_dir: Path = TEMPLATES_DIR) -> dict[str, Any]:
    text = description.lower()
    best: tuple[int, dict[str, Any]] | None = None
    for tpl in list_templates(templates_dir):
        score = sum(1 for kw in tpl.get("keywords", []) if kw.lower() in text)
        if tpl["project_type"] == "custom":
            continue
        if best is None or score > best[0]:
            best = (score, tpl)
    if best and best[0] > 0:
        return {"recommended_type": best[1]["project_type"], "score": best[0], "title": best[1]["title"]}
    custom = load_template("custom", templates_dir)
    return {"recommended_type": "custom", "score": 0, "title": custom.get("title", "Custom Project Roadmap")}


def init_roadmap(
    project_type: str,
    project_id: str,
    project_name: str,
    templates_dir: Path = TEMPLATES_DIR,
) -> dict[str, Any]:
    tpl = load_template(project_type, templates_dir)
    tasks: list[dict[str, Any]] = []
    for raw in tpl.get("tasks", []):
        deps = raw.get("dependencies", [])
        initial_status = "READY" if not deps else "WAITING_DEPS"
        tasks.append(
            {
                "id": raw["id"],
                "milestone": raw["milestone"],
                "title": raw["title"],
                "owner_agent": raw["owner_agent"],
                "dependencies": list(deps),
                "blocking_downstream": list(raw.get("blocking_downstream", [])),
                "status": initial_status,
                "priority": raw.get("priority", "MEDIUM"),
                "retry_count": 0,
                "max_retries": int(raw.get("max_retries", 2)),
                "human_gate": bool(raw.get("human_gate", False)),
                "inputs": dict(raw.get("inputs", {})),
                "expected_outputs": list(raw.get("expected_outputs", [])),
                "acceptance_criteria": list(raw.get("acceptance_criteria", [])),
                "artifacts": [],
            }
        )

    state: dict[str, Any] = {
        "project_id": project_id,
        "project_name": project_name,
        "project_type": project_type,
        "version": "1.0",
        "updated_at": utc_now_iso(),
        "overall_progress_pct": 0,
        "current_milestone": tpl.get("milestones", [""])[0],
        "critical_path_task_ids": [t["id"] for t in tasks if t["priority"] == "CRITICAL"],
        "tasks": tasks,
    }
    return state


def _find_task(state: dict[str, Any], task_id: str) -> dict[str, Any]:
    for task in state.get("tasks", []):
        if task["id"] == task_id:
            return task
    raise KeyError(f"Task '{task_id}' not found in project '{state.get('project_id')}'")


def _recompute_progress(state: dict[str, Any]) -> None:
    tasks = state.get("tasks", [])
    active = [t for t in tasks if t["status"] != "CANCELLED"]
    if not active:
        state["overall_progress_pct"] = 100
        return
    done_count = sum(1 for t in active if t["status"] == "DONE")
    state["overall_progress_pct"] = round((done_count / len(active)) * 100)
    for t in active:
        if t["status"] != "DONE":
            state["current_milestone"] = t["milestone"]
            break
    state["updated_at"] = utc_now_iso()


def build_trinity_deviation_alert(
    state: dict[str, Any],
    task_id: str,
    deviation_type: str,
    severity: str,
    reason: str,
    recommended_action: str,
) -> dict[str, Any]:
    return {
        "message_type": "ROUTE_DEVIATION",
        "source": "apoc",
        "target": "trinity",
        "project_id": state["project_id"],
        "task_id": task_id,
        "deviation_type": deviation_type,
        "severity": severity,
        "reason": reason,
        "recommended_action": recommended_action,
        "timestamp_utc": utc_now_iso(),
    }


def build_tank_progress_envelope(state: dict[str, Any]) -> dict[str, Any]:
    tasks = state.get("tasks", [])
    return {
        "schema": "archmatrix.sipoc.v1",
        "source": "apoc",
        "target": "tank",
        "level": 3,
        "event": "roadmap_progress",
        "project_id": state["project_id"],
        "project_type": state["project_type"],
        "overall_progress_pct": state["overall_progress_pct"],
        "current_milestone": state["current_milestone"],
        "critical_path_task_ids": state.get("critical_path_task_ids", []),
        "ready_tasks": [t["id"] for t in tasks if t["status"] == "READY"],
        "in_progress_tasks": [t["id"] for t in tasks if t["status"] == "IN_PROGRESS"],
        "blocked_tasks": [t["id"] for t in tasks if t["status"] in ("BLOCKED_AGENT", "BLOCKED_HUMAN")],
        "done_tasks": [t["id"] for t in tasks if t["status"] == "DONE"],
        "timestamp_utc": utc_now_iso(),
    }


def build_task_dispatch(state: dict[str, Any], task_id: str, context_summary: str = "") -> dict[str, Any]:
    task = _find_task(state, task_id)
    attempt = task["retry_count"] + 1
    return {
        "message_type": "TASK_DISPATCH",
        "idempotency_key": f"{state['project_id']}:{task['id']}:attempt_{attempt}",
        "project_id": state["project_id"],
        "task_id": task["id"],
        "owner_agent": task["owner_agent"],
        "attempt": attempt,
        "objective": task["title"],
        "context_summary": context_summary or f"Projeto {state['project_name']} ({state['project_type']})",
        "inputs": task.get("inputs", {}),
        "expected_outputs": task.get("expected_outputs", []),
        "acceptance_criteria": task.get("acceptance_criteria", []),
        "deadline_policy": "report_status_upon_completion_or_blocker",
    }


def transition_task(
    state: dict[str, Any],
    task_id: str,
    new_status: str,
    *,
    human_approved: bool = False,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    """Transition a task respecting all invariants. Returns (updated_state, alerts)."""
    if new_status not in VALID_STATES:
        raise ValueError(f"Invalid status '{new_status}'")
    task = _find_task(state, task_id)
    old_status = task["status"]
    alerts: list[dict[str, Any]] = []

    if new_status not in ALLOWED_TRANSITIONS.get(old_status, set()):
        alert = build_trinity_deviation_alert(
            state,
            task_id,
            "skipped_stage",
            "HIGH",
            f"Illegal transition attempted: {old_status} -> {new_status}",
            "Keep task in current state and enforce IN_PROGRESS -> NEEDS_REVIEW -> DONE.",
        )
        alerts.append(alert)
        raise ValueError(alert["reason"])

    if new_status == "DONE" and task.get("human_gate") and not human_approved:
        alert = build_trinity_deviation_alert(
            state,
            task_id,
            "human_gate_bypass",
            "CRITICAL",
            f"Task '{task_id}' requires human_gate=true approval before DONE.",
            "Transition to BLOCKED_HUMAN until explicit human confirmation.",
        )
        alerts.append(alert)
        raise PermissionError(alert["reason"])

    if new_status == "REWORK_REQUIRED":
        task["retry_count"] = int(task.get("retry_count", 0)) + 1
        max_retries = int(task.get("max_retries", 2))
        if task["retry_count"] > max_retries:
            task["status"] = "BLOCKED_HUMAN"
            alerts.append(
                build_trinity_deviation_alert(
                    state,
                    task_id,
                    "rework_exhausted",
                    "HIGH",
                    f"Task '{task_id}' exceeded max_retries ({max_retries}). Escalated to BLOCKED_HUMAN.",
                    "Pause downstream tasks and request human replanning (2 options).",
                )
            )
            _recompute_progress(state)
            return state, alerts

    task["status"] = new_status
    if new_status == "DONE":
        unlock_ready_tasks(state)
    _recompute_progress(state)
    return state, alerts


def unlock_ready_tasks(state: dict[str, Any]) -> list[str]:
    done_ids = {t["id"] for t in state.get("tasks", []) if t["status"] == "DONE"}
    unlocked: list[str] = []
    for task in state.get("tasks", []):
        if task["status"] == "WAITING_DEPS":
            if all(dep in done_ids for dep in task.get("dependencies", [])):
                task["status"] = "READY"
                unlocked.append(task["id"])
    return unlocked


def ingest_task_report(
    state: dict[str, Any],
    report: dict[str, Any],
    *,
    human_approved: bool = False,
) -> dict[str, Any]:
    """Process a TASK_REPORT from an owner agent and emit Trinity alerts + Tank envelope."""
    if report.get("message_type") != "TASK_REPORT":
        raise ValueError("Expected message_type == 'TASK_REPORT'")
    task_id = report["task_id"]
    task = _find_task(state, task_id)
    alerts: list[dict[str, Any]] = []

    if task["status"] == "IN_PROGRESS":
        task["status"] = "NEEDS_REVIEW"

    artifacts = report.get("artifacts_produced", [])
    if artifacts:
        task["artifacts"] = list(artifacts)

    checks = report.get("criteria_self_check", [])
    failed_checks = [c for c in checks if not c.get("passed", False)]
    blockers = report.get("blockers", [])

    if failed_checks or blockers:
        _, rework_alerts = transition_task(state, task_id, "REWORK_REQUIRED")
        alerts.extend(rework_alerts)
    elif task.get("human_gate") and not human_approved:
        task["status"] = "BLOCKED_HUMAN"
        alerts.append(
            build_trinity_deviation_alert(
                state,
                task_id,
                "human_gate_pending",
                "MEDIUM",
                f"Task '{task_id}' passed criteria and awaits explicit human_gate approval.",
                "Present executive decision summary to user before marking DONE.",
            )
        )
    else:
        _, done_alerts = transition_task(state, task_id, "DONE", human_approved=human_approved)
        alerts.extend(done_alerts)

    _recompute_progress(state)
    next_ready = [build_task_dispatch(state, t["id"]) for t in state["tasks"] if t["status"] == "READY"]
    return {
        "state": state,
        "trinity_alerts": alerts,
        "tank_envelope": build_tank_progress_envelope(state),
        "dispatches": next_ready,
    }


def render_executive_summary(state: dict[str, Any]) -> str:
    tasks = state.get("tasks", [])
    blocked = [t for t in tasks if t["status"] in ("BLOCKED_HUMAN", "BLOCKED_AGENT")]
    ready = [t for t in tasks if t["status"] == "READY"]
    crit = state.get("critical_path_task_ids", [])[:3]
    lines = [
        f"### Roadmap Status — {state['project_name']} (`{state['project_type']}`)",
        f"- **Progresso Geral:** `{state['overall_progress_pct']}%` | **Marco Atual:** `{state['current_milestone']}`",
        f"- **Caminho Crítico:** {', '.join(crit) if crit else 'concluído'}",
        f"- **Bloqueios / Decisões Pendentes:** {', '.join(t['id'] + ' (' + t['status'] + ')' for t in blocked) if blocked else 'nenhum'}",
        f"- **Prontas para Despacho:** {', '.join(t['id'] + ' -> ' + t['owner_agent'] for t in ready) if ready else 'nenhuma'}",
    ]
    return "\n".join(lines)


def append_decision_log(
    project: str,
    task_or_milestone: str,
    decision: str,
    reason_or_approver: str,
    log_path: Path = DECISIONS_LOG,
) -> None:
    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    line = f"| {date_str} | {project} | {task_or_milestone} | {decision} | {reason_or_approver} |\n"
    existing = log_path.read_text(encoding="utf-8") if log_path.is_file() else ""
    log_path.write_text(existing + line, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Apoc L3 Roadmap Orchestrator CLI")
    sub = parser.add_subparsers(dest="cmd", required=True)

    sub.add_parser("list-templates", help="List available roadmap templates")

    p_rec = sub.add_parser("recommend", help="Recommend best roadmap template from description")
    p_rec.add_argument("--description", required=True)

    p_init = sub.add_parser("init", help="Initialize roadmap_state.json from template")
    p_init.add_argument("--type", required=True, dest="project_type")
    p_init.add_argument("--project-id", required=True)
    p_init.add_argument("--name", required=True)
    p_init.add_argument("--out", type=Path)

    args = parser.parse_args()
    if args.cmd == "list-templates":
        print(json.dumps(list_templates(), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "recommend":
        print(json.dumps(recommend_template(args.description), indent=2, ensure_ascii=False))
        return 0
    if args.cmd == "init":
        state = init_roadmap(args.project_type, args.project_id, args.name)
        if args.out:
            args.out.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(json.dumps(state, indent=2, ensure_ascii=False))
        print("\n" + render_executive_summary(state))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
