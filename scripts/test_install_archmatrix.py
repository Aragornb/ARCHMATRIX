#!/usr/bin/env python3
"""
Deterministic test suite for the unified Level 0-3 ARCHMATRIX autonomy installer.
Runs completely inside temporary directories without modifying user home or repo files.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import install_archmatrix  # noqa: E402
import neo_mcp_scanner  # noqa: E402
import validate_matrix  # noqa: E402


def setup_temp_repo(dst_repo: Path) -> None:
    for sub in ("core", "plugins", "agents", "integrations", "scripts"):
        shutil.copytree(REPO_ROOT / sub, dst_repo / sub)
    (dst_repo / ".git" / "hooks").mkdir(parents=True, exist_ok=True)
    # HF-002: the engine validates that matrix_root is a real git top-level;
    # the fixture repo must be initialized or the core gate never engages.
    subprocess.run(["git", "init", "-q", str(dst_repo)], check=True, capture_output=True)


def run_claude_hook(engine_path: Path, event: str, payload: dict, plugin_data: Path, cfg_path: Path) -> dict:
    env = os.environ.copy()
    env["PLUGIN_DATA"] = str(plugin_data)
    env["ARCHMATRIX_CONFIG_PATH"] = str(cfg_path)
    env.pop("ARCHMATRIX_ROOT", None)
    env.pop("MATRIX_ROOT", None)
    proc = subprocess.run(
        [sys.executable, str(engine_path), event, "--format", "claude"],
        input=json.dumps(payload, ensure_ascii=False),
        text=True,
        encoding="utf-8",
        capture_output=True,
        env=env,
        check=True,
    )
    out = proc.stdout.strip()
    return json.loads(out) if out else {}


def main() -> int:
    # 1. --dry-run writes zero files in tmp_home and temp .git/hooks
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        home = tmp_path / "home"
        home.mkdir(parents=True)
        setup_temp_repo(repo)

        rep_dry = install_archmatrix.install_autonomy(
            root=repo,
            home=home,
            ides=["all"],
            install_git_hooks=True,
            dry_run=True,
        )
        assert rep_dry["dry_run"] is True
        assert list(home.rglob("*")) == [], f"Dry-run created files in home: {list(home.rglob('*'))}"
        dry_hook_files = [f for f in (repo / ".git" / "hooks").rglob("*") if f.suffix != ".sample"]
        assert not dry_hook_files, f"Dry-run created git hooks: {dry_hook_files}"

    # 2, 4, 5, 6: Full install (--ide all), preserves pre-existing Claude hook, idempotency, --format claude, verify_autonomy
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        home = tmp_path / "home"
        setup_temp_repo(repo)

        claude_settings = home / ".claude" / "settings.json"
        claude_settings.parent.mkdir(parents=True, exist_ok=True)
        claude_settings.write_text(
            json.dumps(
                {
                    "theme": "dark",
                    "hooks": {
                        "PreToolUse": [
                            {
                                "matcher": "Bash",
                                "hooks": [{"type": "command", "command": "echo user-hook"}],
                            }
                        ]
                    },
                },
                indent=2,
            ),
            encoding="utf-8",
        )

        rep = install_archmatrix.install_autonomy(
            root=repo,
            home=home,
            ides=["all"],
            install_git_hooks=True,
            verify=True,
            dry_run=False,
        )
        assert rep["verification"] and rep["verification"]["all_ok"] is True

        cfg_file = home / ".archmatrix" / "config.json"
        assert cfg_file.is_file()
        cfg = json.loads(cfg_file.read_text(encoding="utf-8"))
        assert cfg["archmatrix_root"] == str(repo.resolve())
        assert cfg["autonomy"]["enabled"] is True
        assert cfg["autonomy"]["levels"] == [0, 1, 2, 3]

        assert (home / ".gemini" / "config" / "plugins" / "archmatrix-governance" / "hooks.json").is_file()
        assert (home / ".cursor" / "rules" / "archmatrix-governance.mdc").is_file()
        assert (home / ".gemini" / "ARCHMATRIX.md").is_file()
        assert (home / ".codex" / "ARCHMATRIX.md").is_file()
        assert (repo / ".git" / "hooks" / "pre-commit").is_file()
        assert (repo / ".git" / "hooks" / "pre-push").is_file()

        # Verify pre-existing user hook preserved
        merged_settings = json.loads(claude_settings.read_text(encoding="utf-8"))
        assert merged_settings["theme"] == "dark"
        pre_groups = merged_settings["hooks"]["PreToolUse"]
        assert any(
            h.get("command") == "echo user-hook"
            for g in pre_groups
            for h in g.get("hooks", [])
        ), "Pre-existing user hook was lost!"
        assert len(pre_groups) == 2

        # 4. Idempotency: second install does not duplicate hooks
        install_archmatrix.install_autonomy(root=repo, home=home, ides=["all"], verify=False)
        merged_again = json.loads(claude_settings.read_text(encoding="utf-8"))
        assert len(merged_again["hooks"]["PreToolUse"]) == 2
        assert len(merged_again["hooks"]["UserPromptSubmit"]) == 1
        assert len(merged_again["hooks"]["Stop"]) == 1

        # 5. Claude Code --format claude subprocess tests
        engine_path = Path(cfg["autonomy"]["hook_engine"])
        pdata = tmp_path / "claude_data"

        c_pre = run_claude_hook(
            engine_path,
            "pre-invocation",
            {"session_id": "claude-1", "prompt": "Refatorar API Python", "cwd": str(repo)},
            pdata,
            cfg_file,
        )
        ctx = c_pre.get("hookSpecificOutput", {}).get("additionalContext", "")
        assert "[ARCHMATRIX L0->L4]" in ctx and "domain=cypher" in ctx, f"Unexpected Claude pre-invocation: {c_pre}"

        synth_secret = "AIza" + ("K" * 35)
        c_sec = run_claude_hook(
            engine_path,
            "pre-tool-use",
            {
                "session_id": "claude-1",
                "prompt": "Gravar",
                "tool_name": "Write",
                "tool_input": {"file_path": "tmp/a.txt", "content": synth_secret},
            },
            pdata,
            cfg_file,
        )
        assert c_sec.get("hookSpecificOutput", {}).get("permissionDecision") == "deny", f"Unexpected Claude secret check: {c_sec}"

        c_core = run_claude_hook(
            engine_path,
            "pre-tool-use",
            {
                "session_id": "claude-1",
                "prompt": "Editar core neo",
                "tool_name": "Edit",
                "tool_input": {"file_path": str(repo / "core" / "level-0-security" / "neo.md")},
            },
            pdata,
            cfg_file,
        )
        assert c_core.get("hookSpecificOutput", {}).get("permissionDecision") == "ask", f"Unexpected Claude core check: {c_core}"

        transcript = tmp_path / "claude_transcript.jsonl"
        transcript.write_text(json.dumps({"text": "ghp_" + ("K" * 36)}) + "\n", encoding="utf-8")
        c_stop = run_claude_hook(
            engine_path,
            "stop",
            {
                "session_id": "claude-2",
                "stop_hook_active": False,
                "transcript_path": str(transcript),
                "prompt": "Concluir",
                "cwd": str(repo),
            },
            pdata,
            cfg_file,
        )
        assert c_stop.get("decision") == "block", f"Unexpected Claude stop exit block: {c_stop}"

    # 3 & 8: Preserves custom non-ARCHMATRIX git hook AND uninstall removes only ARCHMATRIX artifacts
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        home = tmp_path / "home"
        setup_temp_repo(repo)

        custom_pre_commit = repo / ".git" / "hooks" / "pre-commit"
        custom_pre_commit.write_text("#!/usr/bin/env sh\necho custom-user-precommit\n", encoding="utf-8")

        claude_settings = home / ".claude" / "settings.json"
        claude_settings.parent.mkdir(parents=True, exist_ok=True)
        claude_settings.write_text(
            json.dumps(
                {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "echo user-hook"}]}]}}
            ),
            encoding="utf-8",
        )

        rep = install_archmatrix.install_autonomy(root=repo, home=home, ides=["all"], verify=False)
        assert any("pre-commit" in s for s in rep["skipped_git_hooks"])
        assert "custom-user-precommit" in custom_pre_commit.read_text(encoding="utf-8")
        assert (repo / ".git" / "hooks" / "pre-push").is_file()

        uninst = install_archmatrix.uninstall_autonomy(root=repo, home=home)
        assert len(uninst["removed"]) >= 5
        assert custom_pre_commit.is_file(), "Custom user pre-commit must NOT be deleted on uninstall!"
        assert not (repo / ".git" / "hooks" / "pre-push").exists()
        assert not (home / ".archmatrix" / "config.json").exists()
        assert not (home / ".cursor" / "rules" / "archmatrix-governance.mdc").exists()
        assert not (home / ".gemini" / "config" / "plugins" / "archmatrix-governance").exists()

        remaining_claude = json.loads(claude_settings.read_text(encoding="utf-8"))
        assert len(remaining_claude["hooks"]["PreToolUse"]) == 1
        assert remaining_claude["hooks"]["PreToolUse"][0]["hooks"][0]["command"] == "echo user-hook"

    # 7. --organize integration installs bridges AND organizes a source skill into thematic section
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        home = tmp_path / "home"
        src = tmp_path / "src_skills"
        setup_temp_repo(repo)

        skill_dir = src / "docker-sre"
        skill_dir.mkdir(parents=True)
        (skill_dir / "SKILL.md").write_text(
            "---\nname: docker-cloud-ops\ndescription: Docker Kubernetes cloud CI/CD deploy automation.\n---\n\n# Docker Cloud Ops\n",
            encoding="utf-8",
        )

        rep = install_archmatrix.install_autonomy(
            root=repo,
            home=home,
            ides=["antigravity"],
            organize_opts={"sources": [src], "discover": False},
            verify=True,
        )
        assert rep["organized"] and len(rep["organized"]["allocated"]) == 1
        assert rep["organized"]["allocated"][0]["section"] == "cloud-devops-and-infrastructure"

        orig_root = validate_matrix.ROOT
        try:
            validate_matrix.ROOT = repo
            validate_matrix.validate_group(repo / "plugins", "plugin", "_registry.json", "plugins", "total_plugins")
            assert not validate_matrix.scan_secrets()
        finally:
            validate_matrix.ROOT = orig_root

    # 9 & 10. Optional extra artifact: Lumen Monitor dry-run, sync, MCP scan, node_modules preservation & uninstall
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        home = tmp_path / "home"
        home.mkdir(parents=True)
        setup_temp_repo(repo)

        rep_lumen_dry = install_archmatrix.install_autonomy(
            root=repo,
            home=home,
            ides=["antigravity"],
            install_lumen_monitor=True,
            install_lumen_deps=False,
            dry_run=True,
        )
        assert rep_lumen_dry["extra_artifacts"] == ["lumen-monitor"]
        assert any("lumen-monitor" in str(a) for a in rep_lumen_dry["artifacts"])
        assert list(home.rglob("*")) == [], "Dry-run with lumen-monitor must write zero files"

        rep_lumen = install_archmatrix.install_autonomy(
            root=repo,
            home=home,
            ides=["antigravity"],
            install_lumen_monitor=True,
            install_lumen_deps=False,
            verify=True,
            dry_run=False,
        )
        assert rep_lumen["extra_artifacts"] == ["lumen-monitor"]
        assert rep_lumen["lumen_monitor"] and rep_lumen["lumen_monitor"]["deps_status"] == "skipped"

        lumen_dir = home / ".gemini" / "config" / "plugins" / "lumen-monitor"
        for rel in (
            "plugin.json",
            "mcp_config.json",
            "hooks.json",
            "dist/app.html",
            "dist/server.mjs",
            "dist/telemetry.mjs",
            "rules/AGENTS.md",
            "skills/lumen-monitor/SKILL.md",
        ):
            assert (lumen_dir / rel).is_file(), f"Missing lumen-monitor artifact file: {lumen_dir / rel}"

        dist_telemetry = (lumen_dir / "dist" / "telemetry.mjs").read_text(encoding="utf-8")
        assert "archmatrix-governance" in dist_telemetry, "Expected archmatrix-governance support in telemetry.mjs"

        cfg = json.loads((home / ".archmatrix" / "config.json").read_text(encoding="utf-8"))
        assert "lumen-monitor" in cfg["autonomy"].get("extra_artifacts", [])

        mcp_scan = neo_mcp_scanner.scan_mcp_config(lumen_dir / "mcp_config.json", root=repo)
        assert mcp_scan["findings"] == [], f"Unexpected MCP scan findings in lumen-monitor: {mcp_scan}"

        # 10. Re-sync preserves existing node_modules/ and uninstall removes lumen-monitor
        nm_marker = lumen_dir / "node_modules" / "keep.txt"
        nm_marker.parent.mkdir(parents=True, exist_ok=True)
        nm_marker.write_text("installed-deps-marker", encoding="utf-8")

        install_archmatrix.install_autonomy(
            root=repo,
            home=home,
            ides=["antigravity"],
            install_lumen_monitor=True,
            install_lumen_deps=False,
            verify=False,
        )
        assert nm_marker.is_file() and nm_marker.read_text(encoding="utf-8") == "installed-deps-marker", (
            "Re-syncing lumen-monitor must preserve existing node_modules/"
        )

        uninst_lumen = install_archmatrix.uninstall_autonomy(root=repo, home=home)
        assert not lumen_dir.exists(), f"uninstall_autonomy should remove lumen-monitor when recorded in extra_artifacts: {uninst_lumen}"

    # 11. pre-commit blocks core/ commits without explicit opt-in & Claude settings include native core/ permissions.ask
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        home = tmp_path / "home"
        setup_temp_repo(repo)
        install_archmatrix.install_autonomy(root=repo, home=home, ides=["claude"], verify=False)
        pre_commit_txt = (repo / ".git" / "hooks" / "pre-commit").read_text(encoding="utf-8")
        assert "KEYMASTER PRE-COMMIT BLOCK" in pre_commit_txt and "ARCHMATRIX_ALLOW_CORE_COMMIT" in pre_commit_txt, (
            f"Expected core/ pre-commit guard, got: {pre_commit_txt}"
        )
        claude_settings = json.loads((home / ".claude" / "settings.json").read_text(encoding="utf-8"))
        ask_rules = claude_settings.get("permissions", {}).get("ask", [])
        assert "Edit(core/**)" in ask_rules and "Write(core/**)" in ask_rules, (
            f"Expected native Claude Code permissions.ask for core/**, got: {claude_settings}"
        )

    print("[INSTALLER TEST SUITE] All 11 autonomous Level 0-3 installer tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
