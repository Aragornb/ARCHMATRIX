#!/usr/bin/env python3
"""
Deterministic test suite for automated ARCHMATRIX thematic section organization.
Runs entirely inside temporary workspaces without modifying the repository catalog.
"""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import organize_catalog  # noqa: E402
import validate_matrix  # noqa: E402


def setup_temp_repo(tmp_root: Path) -> None:
    shutil.copytree(REPO_ROOT / "plugins", tmp_root / "plugins")
    shutil.copytree(REPO_ROOT / "agents", tmp_root / "agents")


def write_skill(base_dir: Path, folder_name: str, name: str, description: str, extra_body: str = "", category: str = "") -> Path:
    d = base_dir / folder_name
    d.mkdir(parents=True, exist_ok=True)
    cat_line = f"category: {category}\n" if category else ""
    (d / "SKILL.md").write_text(
        f"---\nname: {name}\ndescription: {description}\n{cat_line}---\n\n# {name}\n\n{extra_body}\n",
        encoding="utf-8",
    )
    return d


def write_agent(base_dir: Path, filename_or_dir: str, name: str, description: str, standalone: bool = False) -> Path:
    if standalone:
        agents_dir = base_dir / "agents"
        agents_dir.mkdir(parents=True, exist_ok=True)
        fp = agents_dir / f"{filename_or_dir}.md"
        fp.write_text(
            f"---\nname: {name}\ndescription: {description}\ntools:\n  - read_file\n  - run_command\n---\n\n# {name}\n",
            encoding="utf-8",
        )
        return fp
    d = base_dir / filename_or_dir
    d.mkdir(parents=True, exist_ok=True)
    (d / "AGENT.md").write_text(
        f"---\nname: {name}\ndescription: {description}\ntools:\n  - read_file\n  - write_file\n  - edit_file\n---\n\n# {name}\n",
        encoding="utf-8",
    )
    return d


def assert_validate_matrix_passes(tmp_root: Path) -> None:
    orig_root = validate_matrix.ROOT
    try:
        validate_matrix.ROOT = tmp_root
        json_count = validate_matrix.validate_all_json_files()
        assert json_count > 0
        validate_matrix.validate_group(tmp_root / "plugins", "plugin", "_registry.json", "plugins", "total_plugins")
        validate_matrix.validate_group(tmp_root / "agents", "agent", "_registry.json", "agents", "total_agents")
        hits = validate_matrix.scan_secrets()
        assert not hits, f"Expected 0 secret hits in organized workspace, got: {hits}"
    finally:
        validate_matrix.ROOT = orig_root


def main() -> int:
    # 1. Multi-discipline classification across all 8 domain controllers + dynamic fallback
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        src = tmp_path / "sources"
        setup_temp_repo(repo)

        write_skill(src, "s-bi", "bigquery-kpi-audit", "SQL BigQuery analytics metrics warehouse ETL pipeline.")
        write_skill(src, "s-lit", "arxiv-paper-curator", "Scientific literature search on arXiv, PubMed and citation review.")
        write_skill(src, "s-bim", "sketchup-wall-takeoff", "BIM CAD SketchUp parametric architectural wall structural takeoff.")
        write_skill(src, "s-api", "python-api-refactor", "Backend Python API architecture refactor and clean code SDK.")
        write_skill(src, "s-mob", "flutter-a11y-mobile", "Flutter mobile responsive widget and web accessibility a11y.")
        write_skill(src, "s-llm", "mcp-agent-orchestrator", "Build multi-agent LLM workflows with MCP servers and AI SDK.")
        write_skill(src, "s-cld", "vercel-docker-deploy", "Cloud CI/CD deploy with Docker, Kubernetes, Vercel and Postgres.")
        write_skill(src, "s-qa", "playwright-e2e-suite", "Automated E2E testing, unit test coverage, mocks and QA debugging.")
        write_skill(src, "s-sec", "owasp-auth-auditor", "Security audit for OWASP vulnerabilities, OAuth firewall and secrets.")
        write_skill(src, "s-ux", "figma-brand-typography", "UI/UX visual design, Figma layout, typography and brand color palette.")
        write_skill(src, "s-med", "gslides-deck-story", "Presentation slides deck storytelling and creative video media.")
        write_skill(src, "s-mkt", "seo-press-campaign", "Marketing advertising journalism copywriting SEO campaign.")
        write_skill(src, "s-fin", "dre-valuation-audit", "Finance economics accounting DRE balance sheet valuation budget.")
        write_skill(src, "s-bpm", "bpmn-kpi-tracker", "BPM BPMN process management OKRs KPIs SLA Lean operations.")
        write_skill(src, "s-dyn", "quantum-telemetry-router", "Specialized zymurgy telemetry calibration for obscure devices.", category="telemetry-calibration")

        write_agent(src, "custom-sre", "sre-cloud-debugger", "Cloud observability, Docker, Kubernetes and SRE incident RCA.", standalone=True)
        write_agent(src, "custom-chem", "rdkit-molecule-analyst", "Cheminformatics RDKit PubChem ChEMBL molecular docking analysis.")

        rep = organize_catalog.organize(root=repo, sources=[src])
        by_alias = {item["alias"]: item for item in rep["allocated"]}

        assert by_alias["bigquery-kpi-audit"]["section"] == "data-analytics-and-bi"
        assert by_alias["bigquery-kpi-audit"]["domain_controller"] == "niobe"
        assert by_alias["arxiv-paper-curator"]["section"] == "scientific-research-and-literature"
        assert by_alias["arxiv-paper-curator"]["domain_controller"] == "jackson"
        assert by_alias["sketchup-wall-takeoff"]["section"] == "engineering-architecture-and-bim"
        assert by_alias["sketchup-wall-takeoff"]["domain_controller"] == "thompson"
        assert by_alias["python-api-refactor"]["section"] == "software-engineering-and-architecture"
        assert by_alias["python-api-refactor"]["domain_controller"] == "cypher"
        assert by_alias["flutter-a11y-mobile"]["section"] == "frontend-web-and-mobile-apps"
        assert by_alias["mcp-agent-orchestrator"]["section"] == "ai-agents-and-llm-engineering"
        assert by_alias["vercel-docker-deploy"]["section"] == "cloud-devops-and-infrastructure"
        assert by_alias["playwright-e2e-suite"]["section"] == "testing-qa-and-debugging"
        assert by_alias["owasp-auth-auditor"]["section"] == "security-and-code-audit"
        assert by_alias["figma-brand-typography"]["section"] == "ui-ux-and-visual-design"
        assert by_alias["figma-brand-typography"]["domain_controller"] == "merovingian"
        assert by_alias["gslides-deck-story"]["section"] == "presentations-content-and-media"
        assert by_alias["seo-press-campaign"]["section"] == "marketing-advertising-and-journalism"
        assert by_alias["seo-press-campaign"]["domain_controller"] == "brown"
        assert by_alias["dre-valuation-audit"]["section"] == "finance-economics-and-accounting"
        assert by_alias["dre-valuation-audit"]["domain_controller"] == "jones"
        assert by_alias["bpmn-kpi-tracker"]["section"] == "process-management-and-kpis"
        assert by_alias["bpmn-kpi-tracker"]["domain_controller"] == "johnson"
        assert by_alias["quantum-telemetry-router"]["section"] == "telemetry-calibration"
        assert by_alias["sre-cloud-debugger"]["section"] == "cloud-devops-and-infrastructure"
        assert by_alias["rdkit-molecule-analyst"]["section"] == "bioinformatics-chemistry-and-life-sciences"
        assert by_alias["rdkit-molecule-analyst"]["domain_controller"] == "jackson"

        # 5. Idempotency: re-running same source imports 0 new entities
        rep_again = organize_catalog.organize(root=repo, sources=[src])
        assert len(rep_again["allocated"]) == 0, f"Expected idempotent 0 allocations, got: {rep_again}"
        assert len(rep_again["skipped_existing"]) == 17

        # 9. Validate entire organized workspace with validate_matrix.py
        assert_validate_matrix_passes(repo)

    # 2. Reuse pre-existing custom section (_section.json)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        src = tmp_path / "sources"
        setup_temp_repo(repo)

        custom_sec = repo / "plugins" / "fintech-payments"
        custom_sec.mkdir(parents=True)
        (custom_sec / "_section.json").write_text(
            json.dumps(
                {
                    "section_id": "fintech-payments",
                    "title": "Fintech & Pagamentos PIX",
                    "entity_type": "plugin",
                    "domain_controller": "cypher",
                    "process_family": "fintech-payments",
                    "thematic_scope": "Skills para gateway de pagamentos, PIX, conciliação e webhooks financeiros.",
                    "correlated_knowledge_topics": ["fintech", "payments", "pix", "webhooks", "checkout"],
                    "correlated_sections": [],
                    "entity_count": 0,
                    "entity_ids": [],
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        (custom_sec / "SECTION_CONTEXT.md").write_text("# Fintech\n", encoding="utf-8")

        write_skill(src, "pix-gw", "pix-checkout-webhooks", "Fintech PIX payments gateway checkout webhook reconciliation.")
        rep = organize_catalog.organize(root=repo, sources=[src])
        assert rep["allocated"][0]["section"] == "fintech-payments"
        assert_validate_matrix_passes(repo)

    # 3. --reorganize-existing moves loose/orphan skill into correlated section
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        setup_temp_repo(repo)

        orphan_dir = repo / "plugins" / "my-orphan-skill"
        write_skill(repo / "plugins", "my-orphan-skill", "orphan-sql-checker", "SQL analytics dataset quality metrics validation.")
        assert orphan_dir.is_dir()

        rep = organize_catalog.organize(root=repo, reorganize_existing=True)
        assert len(rep["allocated"]) == 1
        assert rep["allocated"][0]["reorganized_orphan"] is True
        assert rep["allocated"][0]["section"] == "data-analytics-and-bi"
        assert rep["allocated"][0]["id"].startswith("skill-")
        assert not orphan_dir.exists(), "Orphan folder should have been removed after reorganization"
        assert_validate_matrix_passes(repo)

    # 4. --dry-run modifies zero files
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        src = tmp_path / "sources"
        setup_temp_repo(repo)
        write_skill(src, "dry", "dry-run-docker", "Docker Kubernetes CI/CD cloud deploy.")

        before_files = sorted(str(p.relative_to(repo)) for p in repo.rglob("*"))
        rep = organize_catalog.organize(root=repo, sources=[src], dry_run=True)
        after_files = sorted(str(p.relative_to(repo)) for p in repo.rglob("*"))
        assert rep["dry_run"] is True and len(rep["allocated"]) == 1
        assert before_files == after_files, "Dry-run must not modify any files on disk"

    # 6. Neo Secret Block prevents importing skill with secret
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        src = tmp_path / "sources"
        setup_temp_repo(repo)

        synthetic_secret = "AIza" + ("X" * 35)
        write_skill(src, "leaky", "leaky-cloud-skill", "Cloud deploy helper", extra_body=f"API_KEY={synthetic_secret}")
        rep = organize_catalog.organize(root=repo, sources=[src])
        assert len(rep["blocked_by_neo"]) == 1
        assert len(rep["allocated"]) == 0
        assert not (repo / "plugins" / "cloud-devops-and-infrastructure").exists()

    # 7. Custom --rules JSON routes matching entity to custom section
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        src = tmp_path / "sources"
        setup_temp_repo(repo)

        rules_file = tmp_path / "custom_rules.json"
        rules_file.write_text(
            json.dumps(
                [
                    {
                        "section_id": "robotics-and-sim2real",
                        "domain_controller": "niobe",
                        "title": "Robótica e Sim2Real",
                        "process_family": "robotics-simulation",
                        "thematic_scope": "Skills para robótica, MuJoCo e controle motor.",
                        "correlated_knowledge_topics": ["robotics", "mujoco", "sim2real"],
                        "keywords": ["robotics", "mujoco", "sim2real", "servo"],
                    }
                ]
            ),
            encoding="utf-8",
        )
        write_skill(src, "robo", "mujoco-servo-planner", "Robotics MuJoCo sim2real visual servoing.")
        rep = organize_catalog.organize(root=repo, sources=[src], rules_path=rules_file)
        assert rep["allocated"][0]["section"] == "robotics-and-sim2real"
        assert rep["allocated"][0]["domain_controller"] == "niobe"
        assert_validate_matrix_passes(repo)

    # 8. --replace-examples removes example-* sections only when real entities exist
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        src = tmp_path / "sources"
        setup_temp_repo(repo)

        # No real entities yet -> starter examples kept
        rep_empty = organize_catalog.organize(root=repo, replace_examples=True)
        assert len(rep_empty["removed_examples"]) == 0
        assert (repo / "plugins" / "example-data-analytics").is_dir()

        # Import a real plugin (agents still have no real entities)
        write_skill(src, "real-sec", "owasp-scanner", "Security OWASP vulnerability scanner.")
        rep_real = organize_catalog.organize(root=repo, sources=[src], replace_examples=True)
        assert len(rep_real["removed_examples"]) == 3
        assert not (repo / "plugins" / "example-data-analytics").exists()
        assert (repo / "agents" / "example-data-analytics").is_dir(), "Agent examples should stay when no real agents exist"
        assert_validate_matrix_passes(repo)

    print("[ORGANIZER TEST SUITE] All 9 automated catalog organization tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
