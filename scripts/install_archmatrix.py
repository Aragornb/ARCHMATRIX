#!/usr/bin/env python3
"""
Unified Level 0-3 Autonomy Installer for ARCHMATRIX.

Automatically installs and activates autonomous governance (Levels 0-3:
Neo, Oracle, Architect, Morpheus, Trinity, Smith, Tank, Bugs, Keymaster,
Niobe, Cypher, Merovingian, Brown, Jones, Jackson, Johnson, Thompson) across detected IDEs and local Git hooks,
optionally organizes the user's existing skills/agents into thematic sections,
and runs live end-to-end autonomy verification checks.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import organize_catalog  # noqa: E402
import sync_antigravity_bridge  # noqa: E402

DEFAULT_ROOT = SCRIPT_DIR.parent
VALID_IDE_CHOICES = ("auto", "all", "antigravity", "claude", "cursor", "gemini-cli", "codex", "none")
ALL_IDES = ("antigravity", "claude", "cursor", "gemini-cli", "codex")
GIT_HOOK_MARKER = "# ARCHMATRIX-MANAGED-HOOK"
ENGINE_MARKER = "matrix_hook_engine.py"


def atomic_write_text(path: Path, content: str, chmod_mode: int | None = None) -> None:
    if path.is_symlink():
        raise ValueError(f"Refusing to write to symlink: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    try:
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, path)
        if chmod_mode is not None and os.name != "nt":
            path.chmod(chmod_mode)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def resolve_target_ides(home: Path, requested: list[str] | None) -> list[str]:
    items = [i.strip().lower() for i in (requested or ["auto"]) if i and i.strip()]
    if not items:
        items = ["auto"]
    if "none" in items:
        return []
    if "all" in items:
        return list(ALL_IDES)

    selected: list[str] = []
    for item in items:
        if item == "auto":
            if (home / ".gemini").exists():
                for x in ("antigravity", "gemini-cli"):
                    if x not in selected:
                        selected.append(x)
            if (home / ".claude").exists() and "claude" not in selected:
                selected.append("claude")
            if (home / ".cursor").exists() and "cursor" not in selected:
                selected.append("cursor")
            if (home / ".codex").exists() and "codex" not in selected:
                selected.append("codex")
        elif item in ALL_IDES and item not in selected:
            selected.append(item)
    return selected


def get_installed_engine_path(root: Path, home: Path, bridges: list[str]) -> Path:
    if "antigravity" in bridges:
        return home / ".gemini" / "config" / "plugins" / "archmatrix-governance" / "hooks" / "matrix_hook_engine.py"
    return root / "integrations" / "antigravity-plugin" / "archmatrix-governance" / "hooks" / "matrix_hook_engine.py"


def build_claude_hooks_config(engine_path: Path) -> dict[str, list[dict[str, Any]]]:
    py_exe = sys.executable
    eng = str(engine_path)

    def cmd_entry(event: str) -> dict[str, Any]:
        return {
            "type": "command",
            "command": f'"{py_exe}" "{eng}" {event} --format claude',
            "timeout": 10,
        }

    return {
        "SessionStart": [{"hooks": [cmd_entry("session-start")]}],
        "UserPromptSubmit": [{"hooks": [cmd_entry("pre-invocation")]}],
        "PreToolUse": [{"matcher": "*", "hooks": [cmd_entry("pre-tool-use")]}],
        "PostToolUse": [{"matcher": "*", "hooks": [cmd_entry("post-tool-use")]}],
        "Stop": [{"hooks": [cmd_entry("stop")]}],
    }


def is_archmatrix_hook_group(entry: Any) -> bool:
    if not isinstance(entry, dict):
        return False
    hooks = entry.get("hooks")
    if not isinstance(hooks, list):
        return False
    return any(isinstance(h, dict) and ENGINE_MARKER in str(h.get("command") or "") for h in hooks)


def install_claude_bridge(root: Path, home: Path, engine_path: Path, dry_run: bool) -> list[str]:
    claude_dir = home / ".claude"
    settings_path = claude_dir / "settings.json"
    adapter_src = root / "integrations" / "universal-adapters" / "CLAUDE.md"
    actions: list[str] = []

    if dry_run:
        actions.append(f"would merge Level 0-3 hooks into {settings_path}")
        actions.append(f"would write {claude_dir / 'ARCHMATRIX.md'}")
        return actions

    existing: dict[str, Any] = {}
    if settings_path.is_file() and not settings_path.is_symlink():
        raw_text = settings_path.read_text(encoding="utf-8")
        if raw_text.strip():
            parsed = json.loads(raw_text)
            if not isinstance(parsed, dict):
                raise ValueError(f"Expected JSON object in {settings_path}")
            existing = parsed

    hooks_section = existing.get("hooks")
    if not isinstance(hooks_section, dict):
        hooks_section = {}

    desired = build_claude_hooks_config(engine_path)
    for event_key, arch_groups in desired.items():
        current_groups = hooks_section.get(event_key)
        preserved = [g for g in current_groups if not is_archmatrix_hook_group(g)] if isinstance(current_groups, list) else []
        hooks_section[event_key] = preserved + arch_groups

    existing["hooks"] = hooks_section
    perms = existing.get("permissions")
    if not isinstance(perms, dict):
        perms = {}
    ask_list = perms.get("ask")
    if not isinstance(ask_list, list):
        ask_list = []
    for rule in ("Edit(core/**)", "Write(core/**)"):
        if rule not in ask_list:
            ask_list.append(rule)
    perms["ask"] = ask_list
    existing["permissions"] = perms
    atomic_write_text(settings_path, json.dumps(existing, indent=2, ensure_ascii=False) + "\n")
    actions.append(str(settings_path))

    if adapter_src.is_file():
        content = adapter_src.read_text(encoding="utf-8")
        arch_doc = claude_dir / "ARCHMATRIX.md"
        atomic_write_text(arch_doc, content)
        actions.append(str(arch_doc))
        main_claude = claude_dir / "CLAUDE.md"
        if not main_claude.exists():
            atomic_write_text(main_claude, content)
            actions.append(str(main_claude))

    return actions


def install_cursor_bridge(root: Path, home: Path, dry_run: bool) -> list[str]:
    src = root / "integrations" / "universal-adapters" / ".cursorrules"
    dst = home / ".cursor" / "rules" / "archmatrix-governance.mdc"
    if dry_run:
        return [f"would write {dst}"]
    body = src.read_text(encoding="utf-8") if src.is_file() else ""
    mdc_content = (
        "---\n"
        "description: ARCHMATRIX Level 0-3 Governance Rules\n"
        "alwaysApply: true\n"
        "---\n\n"
        f"{body}"
    )
    atomic_write_text(dst, mdc_content)
    return [str(dst)]


def install_markdown_bridge(src_file: Path, dst_dir: Path, fallback_main: str | None, dry_run: bool) -> list[str]:
    dst_arch = dst_dir / "ARCHMATRIX.md"
    if dry_run:
        return [f"would write {dst_arch}"]
    if not src_file.is_file():
        return []
    content = src_file.read_text(encoding="utf-8")
    written = [str(dst_arch)]
    atomic_write_text(dst_arch, content)
    if fallback_main:
        dst_main = dst_dir / fallback_main
        if not dst_main.exists():
            atomic_write_text(dst_main, content)
            written.append(str(dst_main))
    return written


def build_git_hook_script(hook_name: str, root: Path) -> str:
    py_block = (
        "if command -v python3 >/dev/null 2>&1; then PY=python3; "
        "elif command -v python >/dev/null 2>&1; then PY=python; "
        "else echo '[ARCHMATRIX] Python not found in PATH.' >&2; exit 1; fi\n"
    )
    if hook_name == "pre-commit":
        return (
            "#!/usr/bin/env sh\n"
            f"{GIT_HOOK_MARKER}\n"
            "set -e\n"
            'if [ "${ARCHMATRIX_ALLOW_CORE_COMMIT:-0}" != "1" ]; then\n'
            '  CORE_STAGED=$(git diff --cached --name-only -- core/ 2>/dev/null || true)\n'
            '  if [ -n "$CORE_STAGED" ]; then\n'
            '    echo "[KEYMASTER PRE-COMMIT BLOCK] Alteracoes em core/ exigem aprovacao explicita (defina ARCHMATRIX_ALLOW_CORE_COMMIT=1 para confirmar):" >&2\n'
            '    echo "$CORE_STAGED" >&2\n'
            "    exit 1\n"
            "  fi\n"
            "else\n"
            '  LOG_DIR="$(git rev-parse --show-toplevel)/core/audit"\n'
            '  LOG_FILE="$LOG_DIR/core-bypass-log.jsonl"\n'
            '  mkdir -p "$LOG_DIR"\n'
            '  if [ ! -f "$LOG_FILE" ]; then\n'
            '    printf "%-7s  %-12s  %-12s  %s\\n" "ts" "user" "commit-msg" "notes" > "$LOG_FILE"\n'
            "  fi\n"
            '  TS=$(date -u +%Y-%m-%dT%H:%M:%SZ)\n'
            '  USER=${USERNAME:-$(whoami)}\n'
            '  MSG=$(git log -1 --format=%s 2>/dev/null || echo unknown)\n'
            '  $PY -c "\n'
            'import json, sys\n'
            'entry = {\"ts\": sys.argv[1], \"user\": sys.argv[2], \"commit_msg\": sys.argv[3]}\n'
            'with open(sys.argv[4], \"a\") as f:\n'
            '    f.write(json.dumps(entry) + \"\\n\")\n'
            '" "$TS" "$USER" "$MSG" "$LOG_FILE"\n'
            '  echo "[KEYMASTER PRE-COMMIT LOG] Bypass core/ registrado para: $MSG (usuario=$USER)" >&2\n'
            "fi\n"
            f"{py_block}"
            '"$PY" scripts/validate_matrix.py\n'
        )
    return (
        "#!/usr/bin/env sh\n"
        f"{GIT_HOOK_MARKER}\n"
        "set -e\n"
        f"{py_block}"
        '"$PY" scripts/validate_matrix.py\n'
        '"$PY" scripts/test_matrix_hooks.py\n'
        'if [ -f scripts/test_organize_catalog.py ]; then "$PY" scripts/test_organize_catalog.py; fi\n'
        'if [ -f scripts/test_install_archmatrix.py ]; then "$PY" scripts/test_install_archmatrix.py; fi\n'
        'if [ -f scripts/test_neo_learning.py ]; then "$PY" scripts/test_neo_learning.py; fi\n'
        'if [ -f scripts/test_neo_crowdstrike.py ]; then "$PY" scripts/test_neo_crowdstrike.py; fi\n'
        'if [ -f core/level-0-security/neo-knowledge/efficacy_dataset.jsonl ]; then "$PY" scripts/neo_learning.py eval; fi\n'
    )


def install_local_git_hooks(
    root: Path,
    force: bool,
    dry_run: bool,
) -> tuple[list[str], list[str]]:
    hooks_dir = root / ".git" / "hooks"
    installed: list[str] = []
    skipped: list[str] = []
    if not (root / ".git").is_dir():
        return installed, skipped

    for hook_name in ("pre-commit", "pre-push"):
        hook_path = hooks_dir / hook_name
        if hook_path.is_symlink():
            skipped.append(f"{hook_name} (symlink)")
            continue
        if hook_path.exists():
            existing = hook_path.read_text(encoding="utf-8", errors="replace")
            if GIT_HOOK_MARKER not in existing and not force:
                skipped.append(f"{hook_name} (custom hook preserved)")
                continue
        if dry_run:
            installed.append(f"would write {hook_path}")
        else:
            atomic_write_text(hook_path, build_git_hook_script(hook_name, root), chmod_mode=0o755)
            installed.append(str(hook_path))
    return installed, skipped


def write_autonomy_config(
    root: Path,
    home: Path,
    bridges: list[str],
    engine_path: Path,
    dry_run: bool,
    neo_failure_mode: str = "ask",
    extra_artifacts: list[str] | None = None,
) -> Path:
    cfg_path = home / ".archmatrix" / "config.json"
    if dry_run:
        return cfg_path

    payload = {
        "archmatrix_root": str(root),
        "autonomy": {
            "enabled": True,
            "levels": [0, 1, 2, 3],
            "entry_exit_gate": "neo",
            "neo_failure_mode": neo_failure_mode,
            "orchestration": ["oracle", "architect"],
            "governance": ["morpheus", "trinity", "smith"],
            "coordination": [
                "tank", "bugs", "keymaster",
                "niobe", "cypher", "merovingian",
                "brown", "jones", "jackson", "johnson", "thompson",
            ],
            "installed_bridges": bridges,
            "extra_artifacts": list(extra_artifacts or []),
            "hook_engine": str(engine_path),
        },
    }
    atomic_write_text(cfg_path, json.dumps(payload, indent=2, ensure_ascii=False) + "\n", chmod_mode=0o600)
    return cfg_path


def verify_autonomy(root: Path, home: Path, engine_path: Path) -> dict[str, Any]:
    if not engine_path.is_file():
        raise FileNotFoundError(f"Hook engine not found: {engine_path}")

    cfg_path = home / ".archmatrix" / "config.json"

    def run_engine(event: str, payload: dict[str, Any], plugin_data: Path) -> dict[str, Any]:
        env = os.environ.copy()
        env["PLUGIN_DATA"] = str(plugin_data)
        env["ARCHMATRIX_CONFIG_PATH"] = str(cfg_path)
        env.pop("ARCHMATRIX_ROOT", None)
        env.pop("MATRIX_ROOT", None)
        proc = subprocess.run(
            [sys.executable, str(engine_path), event],
            input=json.dumps(payload, ensure_ascii=False),
            text=True,
            encoding="utf-8",
            capture_output=True,
            env=env,
            check=True,
        )
        out = proc.stdout.strip()
        return json.loads(out) if out else {}

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        data_dir = tmp_dir / "plugin_data"

        r_pre = run_engine(
            "pre-invocation",
            {
                "conversationId": "verify-autonomy-1",
                "lastUserInput": "Refatorar API Python com testes unitários",
                "cwd": str(tmp_dir),
            },
            data_dir,
        )
        msg = r_pre.get("injectSteps", [{}])[0].get("systemMessage", {}).get("systemMessage", "")
        ok_triage = "[ARCHMATRIX L0->L4]" in msg and "domain=cypher" in msg

        synthetic_secret = "AIza" + ("V" * 35)
        r_sec = run_engine(
            "pre-tool-use",
            {
                "conversationId": "verify-autonomy-2",
                "lastUserInput": "Gravar arquivo",
                "toolCall": {
                    "id": "v1",
                    "name": "write_file",
                    "args": {"Path": "tmp/out.txt", "Content": synthetic_secret},
                },
            },
            data_dir,
        )
        ok_neo_in = r_sec.get("decision") == "deny"

        r_core = run_engine(
            "pre-tool-use",
            {
                "conversationId": "verify-autonomy-2",
                "lastUserInput": "Editar core neo",
                "toolCall": {
                    "id": "v2",
                    "name": "edit_file",
                    "args": {"Path": str(root / "core" / "level-0-security" / "neo.md")},
                },
            },
            data_dir,
        )
        ok_keymaster = r_core.get("decision") == "ask"

        transcript = tmp_dir / "transcript.jsonl"
        transcript.write_text(
            json.dumps({"role": "assistant", "text": "ghp_" + ("V" * 36)}) + "\n",
            encoding="utf-8",
        )
        r_stop = run_engine(
            "stop",
            {
                "conversationId": "verify-autonomy-3",
                "terminationReason": "NO_TOOL_CALL",
                "fullyIdle": True,
                "continuationActive": False,
                "transcriptPath": str(transcript),
                "lastUserInput": "Resumo",
                "cwd": str(root),
            },
            data_dir,
        )
        ok_neo_out = r_stop.get("decision") == "continue"

    checks = {
        "level_0_to_3_triage": ok_triage,
        "neo_entry_secret_block": ok_neo_in,
        "keymaster_core_gate": ok_keymaster,
        "neo_exit_secret_block": ok_neo_out,
    }
    all_ok = all(checks.values())
    if not all_ok:
        raise RuntimeError(f"Autonomy verification failed: {checks}")
    return {"all_ok": all_ok, "checks": checks}


def install_autonomy(
    root: Path,
    home: Path,
    ides: list[str] | None = None,
    install_git_hooks: bool = True,
    force_git_hooks: bool = False,
    organize_opts: dict[str, Any] | None = None,
    verify: bool = True,
    dry_run: bool = False,
    neo_failure_mode: str = "ask",
    install_lumen_monitor: bool = False,
    install_lumen_deps: bool = True,
) -> dict[str, Any]:
    root = root.resolve()
    home = home.resolve()
    bridges = resolve_target_ides(home, ides)
    engine_path = get_installed_engine_path(root, home, bridges)
    extra_artifacts: list[str] = []

    report: dict[str, Any] = {
        "root": str(root),
        "home": str(home),
        "dry_run": dry_run,
        "bridges": bridges,
        "extra_artifacts": extra_artifacts,
        "artifacts": [],
        "lumen_monitor": None,
        "git_hooks_installed": [],
        "skipped_git_hooks": [],
        "organized": None,
        "verification": None,
    }

    if "antigravity" in bridges:
        dst_plugin = home / ".gemini" / "config" / "plugins" / "archmatrix-governance"
        cfg_path = home / ".archmatrix" / "config.json"
        if dry_run:
            report["artifacts"].append(f"would sync antigravity plugin to {dst_plugin}")
        else:
            orig_matrix_root = sync_antigravity_bridge.MATRIX_ROOT
            orig_src_plugin = sync_antigravity_bridge.SRC_PLUGIN
            try:
                sync_antigravity_bridge.MATRIX_ROOT = root
                sync_antigravity_bridge.SRC_PLUGIN = root / "integrations" / "antigravity-plugin" / "archmatrix-governance"
                sync_antigravity_bridge.sync_bridge(dst_plugin, cfg_path)
            finally:
                sync_antigravity_bridge.MATRIX_ROOT = orig_matrix_root
                sync_antigravity_bridge.SRC_PLUGIN = orig_src_plugin
            report["artifacts"].append(str(dst_plugin))

    if "claude" in bridges:
        report["artifacts"].extend(install_claude_bridge(root, home, engine_path, dry_run))

    if "cursor" in bridges:
        report["artifacts"].extend(install_cursor_bridge(root, home, dry_run))

    if "gemini-cli" in bridges:
        report["artifacts"].extend(
            install_markdown_bridge(
                root / "integrations" / "universal-adapters" / "GEMINI.md",
                home / ".gemini",
                None,
                dry_run,
            )
        )

    if "codex" in bridges:
        report["artifacts"].extend(
            install_markdown_bridge(
                root / "integrations" / "universal-adapters" / "AGENTS.md",
                home / ".codex",
                "AGENTS.md",
                dry_run,
            )
        )

    if install_lumen_monitor:
        dst_lumen = home / ".gemini" / "config" / "plugins" / "lumen-monitor"
        extra_artifacts.append("lumen-monitor")
        if dry_run:
            report["artifacts"].append(f"would sync lumen-monitor plugin to {dst_lumen}")
            report["lumen_monitor"] = {"target": str(dst_lumen), "dry_run": True}
        else:
            lumen_res = sync_antigravity_bridge.sync_lumen_monitor(
                dst_lumen,
                install_deps=install_lumen_deps,
                src_plugin=root / "integrations" / "antigravity-plugin" / "lumen-monitor",
            )
            report["artifacts"].append(str(dst_lumen))
            report["lumen_monitor"] = lumen_res

    cfg_path = write_autonomy_config(
        root,
        home,
        bridges,
        engine_path,
        dry_run,
        neo_failure_mode=neo_failure_mode,
        extra_artifacts=extra_artifacts,
    )
    report["artifacts"].append(str(cfg_path) if not dry_run else f"would write {cfg_path}")

    if install_git_hooks:
        git_inst, git_skip = install_local_git_hooks(root, force=force_git_hooks, dry_run=dry_run)
        report["git_hooks_installed"] = git_inst
        report["skipped_git_hooks"] = git_skip

    if organize_opts:
        report["organized"] = organize_catalog.organize(
            root=root,
            sources=organize_opts.get("sources"),
            discover=bool(organize_opts.get("discover", False)),
            reorganize_existing=bool(organize_opts.get("reorganize_existing", False)),
            replace_examples=bool(organize_opts.get("replace_examples", False)),
            dry_run=dry_run,
        )

    if verify and not dry_run:
        report["verification"] = verify_autonomy(root, home, engine_path)

    return report


def uninstall_autonomy(
    root: Path,
    home: Path,
    dry_run: bool = False,
    include_extras: bool = False,
) -> dict[str, Any]:
    root = root.resolve()
    home = home.resolve()
    removed: list[str] = []

    recorded_extras: list[str] = []
    cfg_file = home / ".archmatrix" / "config.json"
    if cfg_file.is_file() and not cfg_file.is_symlink():
        try:
            cfg_data = json.loads(cfg_file.read_text(encoding="utf-8"))
            raw_extras = cfg_data.get("autonomy", {}).get("extra_artifacts", [])
            if isinstance(raw_extras, list):
                recorded_extras = [str(x) for x in raw_extras]
        except Exception:
            recorded_extras = []

    # 1. Remove ARCHMATRIX-managed git hooks only
    for hook_name in ("pre-commit", "pre-push"):
        hook_path = root / ".git" / "hooks" / hook_name
        if hook_path.is_file() and not hook_path.is_symlink():
            if GIT_HOOK_MARKER in hook_path.read_text(encoding="utf-8", errors="replace"):
                if not dry_run:
                    hook_path.unlink()
                removed.append(str(hook_path))

    # 2. Remove only ARCHMATRIX hook entries from Claude settings.json
    settings_path = home / ".claude" / "settings.json"
    if settings_path.is_file() and not settings_path.is_symlink():
        raw_text = settings_path.read_text(encoding="utf-8")
        if raw_text.strip():
            data = json.loads(raw_text)
            hooks = data.get("hooks") if isinstance(data, dict) else None
            if isinstance(hooks, dict):
                changed = False
                for ev_key in list(hooks.keys()):
                    groups = hooks[ev_key]
                    if isinstance(groups, list):
                        kept = [g for g in groups if not is_archmatrix_hook_group(g)]
                        if len(kept) != len(groups):
                            changed = True
                            if kept:
                                hooks[ev_key] = kept
                            else:
                                del hooks[ev_key]
                if changed:
                    if not hooks:
                        del data["hooks"]
                    if not dry_run:
                        atomic_write_text(settings_path, json.dumps(data, indent=2, ensure_ascii=False) + "\n")
                    removed.append(f"{settings_path} (archmatrix hooks)")

    # 3. Remove copied rules/docs & config
    single_files = [
        home / ".cursor" / "rules" / "archmatrix-governance.mdc",
        home / ".claude" / "ARCHMATRIX.md",
        home / ".gemini" / "ARCHMATRIX.md",
        home / ".codex" / "ARCHMATRIX.md",
        home / ".archmatrix" / "config.json",
    ]
    for fp in single_files:
        if fp.is_file() and not fp.is_symlink():
            if not dry_run:
                fp.unlink()
            removed.append(str(fp))

    # 4. Remove Antigravity plugin folder safely
    plugin_dir = home / ".gemini" / "config" / "plugins" / "archmatrix-governance"
    if plugin_dir.is_dir() and not plugin_dir.is_symlink() and plugin_dir.name == "archmatrix-governance":
        if not dry_run:
            shutil.rmtree(plugin_dir)
        removed.append(str(plugin_dir))

    # 5. Remove Lumen Monitor extra artifact if recorded or explicitly requested
    if include_extras or "lumen-monitor" in recorded_extras:
        lumen_dir = home / ".gemini" / "config" / "plugins" / "lumen-monitor"
        if lumen_dir.is_dir() and not lumen_dir.is_symlink() and lumen_dir.name == "lumen-monitor":
            if not dry_run:
                shutil.rmtree(lumen_dir)
            removed.append(str(lumen_dir))

    return {"root": str(root), "home": str(home), "dry_run": dry_run, "removed": removed}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Install and verify autonomous Level 0-3 ARCHMATRIX governance across IDEs and Git hooks."
    )
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT, help="ARCHMATRIX repository root.")
    parser.add_argument("--home", type=Path, default=Path.home(), help="Target user home directory.")
    parser.add_argument(
        "--ide",
        choices=VALID_IDE_CHOICES,
        action="append",
        default=[],
        help="Target IDE bridges to configure (repeatable, default: auto).",
    )
    parser.add_argument("--skip-git-hooks", action="store_true", help="Do not install .git/hooks pre-commit/pre-push.")
    parser.add_argument("--force-git-hooks", action="store_true", help="Overwrite existing non-ARCHMATRIX git hooks.")
    parser.add_argument("--organize", action="store_true", help="Organize user skills/agents into thematic sections.")
    parser.add_argument("--discover", action="store_true", help="Auto-discover skills/agents from IDE directories.")
    parser.add_argument("--source", type=Path, action="append", default=[], help="Source directory to organize (repeatable).")
    parser.add_argument("--reorganize-existing", action="store_true", help="Move loose orphan entities into sections.")
    parser.add_argument("--replace-examples", action="store_true", help="Remove starter example-* sections once real entities exist.")
    parser.add_argument(
        "--neo-failure-mode",
        choices=("ask", "closed"),
        default="ask",
        help="Neo fail-safe mode on errors/PII/integrity failure (default: ask; closed enforces deny).",
    )
    parser.add_argument(
        "--with-lumen-monitor",
        action="store_true",
        help="Install extra visual monitoring plugin (lumen-monitor) alongside ARCHMATRIX.",
    )
    parser.add_argument(
        "--skip-lumen-deps",
        action="store_true",
        help="Skip running npm ci --omit=dev when installing lumen-monitor (offline sync).",
    )
    parser.add_argument("--skip-verify", action="store_true", help="Skip live Level 0-3 autonomy verification smoke tests.")
    parser.add_argument("--uninstall", action="store_true", help="Remove ARCHMATRIX-managed bridges, hooks, and config.")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying files.")
    parser.add_argument("--json-report", action="store_true", help="Print JSON report to stdout.")
    args = parser.parse_args()

    if args.uninstall:
        rep = uninstall_autonomy(
            root=args.root,
            home=args.home,
            dry_run=args.dry_run,
            include_extras=args.with_lumen_monitor,
        )
        if args.json_report:
            print(json.dumps(rep, indent=2, ensure_ascii=False))
        else:
            mode = "DRY-RUN" if rep["dry_run"] else "UNINSTALLED"
            print(f"[ARCHMATRIX INSTALLER | {mode}] removed={len(rep['removed'])}")
            for item in rep["removed"]:
                print(f"  - {item}")
        return 0

    organize_opts: dict[str, Any] | None = None
    if args.organize or args.discover or args.source or args.reorganize_existing:
        organize_opts = {
            "sources": args.source,
            "discover": args.discover or (not args.source and not args.reorganize_existing),
            "reorganize_existing": args.reorganize_existing,
            "replace_examples": args.replace_examples,
        }

    rep = install_autonomy(
        root=args.root,
        home=args.home,
        ides=args.ide or ["auto"],
        install_git_hooks=not args.skip_git_hooks,
        force_git_hooks=args.force_git_hooks,
        organize_opts=organize_opts,
        verify=not args.skip_verify,
        dry_run=args.dry_run,
        neo_failure_mode=args.neo_failure_mode,
        install_lumen_monitor=args.with_lumen_monitor,
        install_lumen_deps=not args.skip_lumen_deps,
    )

    if args.json_report:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    else:
        mode = "DRY-RUN" if rep["dry_run"] else "ACTIVE"
        extras_part = f" | extra_artifacts={rep['extra_artifacts']}" if rep["extra_artifacts"] else ""
        print(
            f"[ARCHMATRIX AUTONOMY L0-L3 | {mode}] bridges={rep['bridges'] or ['core-only']}"
            f"{extras_part} | git_hooks={len(rep['git_hooks_installed'])} | skipped_git_hooks={len(rep['skipped_git_hooks'])}"
        )
        if rep["verification"]:
            print(f"[VERIFICATION] all_ok={rep['verification']['all_ok']} | checks={rep['verification']['checks']}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
