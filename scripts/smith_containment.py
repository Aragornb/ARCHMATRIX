#!/usr/bin/env python3
"""
Smith (Level 2) Containment, Git Rollback & Quarantine Engine for ARCHMATRIX.

Triggered when Bugs (QA/validation failure), Neo (security/secret/Unicode),
Keymaster (privilege/tool/core violation), Trinity (scope drift), or Swarm
(adversarial red-team finding) detects an offending Skill or Agent:
  - Resets the entity to its last verified stable Git commit (`git checkout` + `git clean`)
    and re-scans it to prove clean state; OR
  - Places uncommitted/unrecoverable entities into `"quarantine"` in both
    `manifest.json` and `_registry.json` so Oracle stops dispatching them.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from validate_matrix import SECRET_PATTERN  # noqa: E402

HOOKS_DIR = DEFAULT_ROOT / "integrations" / "antigravity-plugin" / "archmatrix-governance" / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import matrix_hook_engine as engine  # noqa: E402

VALID_TRIGGERS = frozenset({"bugs", "neo", "keymaster", "trinity", "swarm"})


class SmithContainmentError(Exception):
    """Raised when Smith containment cannot safely resolve or reset a target."""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _default_log_path() -> Path:
    env_dir = os.environ.get("PLUGIN_DATA")
    base = Path(env_dir) if env_dir else (Path.home() / ".gemini" / "antigravity" / "plugin_data" / "archmatrix-governance")
    base.mkdir(parents=True, exist_ok=True)
    return base / "smith_containment.jsonl"


def _run_git(root: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", *args],
        cwd=str(root),
        text=True,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
    )


def resolve_entity_dir(root: Path, target: str) -> tuple[Path, str]:
    """Resolve an entity directory by ID (skill-###/agent-###) or path under plugins/ or agents/."""
    root = root.resolve()
    raw = target.strip()
    if not raw:
        raise SmithContainmentError("Target entity ID or path cannot be empty.")

    if raw.startswith("skill-") or raw.startswith("agent-"):
        reg_file = root / ("plugins" if raw.startswith("skill-") else "agents") / "_registry.json"
        list_key = "plugins" if raw.startswith("skill-") else "agents"
        if reg_file.is_file():
            reg = json.loads(reg_file.read_text(encoding="utf-8"))
            for item in reg.get(list_key, []):
                if item.get("id") == raw or item.get("alias") == raw:
                    cand = (root / item["path"]).resolve(strict=False)
                    return _validate_entity_path(root, cand)

    cand = Path(raw)
    if not cand.is_absolute():
        cand = root / cand
    cand = cand.resolve(strict=False)
    return _validate_entity_path(root, cand)


def _validate_entity_path(root: Path, cand: Path) -> tuple[Path, str]:
    if cand.is_symlink():
        raise SmithContainmentError(f"Refusing symlink entity path: {cand}")
    for folder, prefix in (("plugins", "skill-"), ("agents", "agent-")):
        base = (root / folder).resolve(strict=False)
        if cand.is_relative_to(base) and cand != base:
            rel_parts = cand.relative_to(base).parts
            if len(rel_parts) >= 2 and rel_parts[1].startswith(prefix):
                entity_dir = base / rel_parts[0] / rel_parts[1]
                return entity_dir, entity_dir.relative_to(root).as_posix()
    raise SmithContainmentError(
        f"Target must be a sectioned entity (plugins/<section>/skill-### or agents/<section>/agent-###): {cand}"
    )


def scan_entity_clean(entity_dir: Path) -> list[str]:
    """Verify no secrets, Unicode poisoning, or invalid JSON remain in entity_dir."""
    issues: list[str] = []
    if not entity_dir.is_dir():
        return [f"missing_entity_dir:{entity_dir}"]
    for fp in sorted(entity_dir.rglob("*")):
        if not fp.is_file() or fp.is_symlink():
            continue
        try:
            text = fp.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        if SECRET_PATTERN.search(text):
            issues.append(f"secret:{fp.relative_to(entity_dir).as_posix()}")
        uni = engine.detect_unicode_obfuscation(text)
        if uni:
            issues.append(f"unicode:{uni[0]}:{fp.relative_to(entity_dir).as_posix()}")
        if fp.suffix.lower() == ".json":
            try:
                json.loads(text)
            except Exception as exc:
                issues.append(f"invalid_json:{fp.relative_to(entity_dir).as_posix()}:{exc}")
    return issues


def _commit_entity_is_clean(root: Path, commit: str, rel_posix: str) -> bool:
    ls = _run_git(root, ["ls-tree", "-r", "--name-only", commit, "--", rel_posix])
    if ls.returncode != 0 or not ls.stdout.strip():
        return False
    for path_str in ls.stdout.splitlines():
        show = _run_git(root, ["show", f"{commit}:{path_str}"])
        if show.returncode != 0:
            return False
        content = show.stdout
        if SECRET_PATTERN.search(content) or engine.detect_unicode_obfuscation(content):
            return False
        if path_str.endswith("manifest.json"):
            try:
                m = json.loads(content)
                if m.get("status") == "quarantine":
                    return False
            except Exception:
                return False
    return True


def find_last_safe_commit(root: Path, rel_posix: str, manifest: dict[str, Any] | None = None) -> str | None:
    """Locate the most recent clean Git commit for an entity."""
    if not (root / ".git").exists():
        return None
    candidates: list[str] = []
    if manifest:
        pinned = str(manifest.get("last_validated_commit") or "").strip()
        if pinned and pinned.upper() != "HEAD":
            ver = _run_git(root, ["rev-parse", "--verify", f"{pinned}^{{commit}}"])
            if ver.returncode == 0:
                candidates.append(ver.stdout.strip())
    log = _run_git(root, ["log", "-n", "10", "--format=%H", "--", rel_posix])
    if log.returncode == 0:
        for sha in log.stdout.splitlines():
            sha = sha.strip()
            if sha and sha not in candidates:
                candidates.append(sha)
    for sha in candidates:
        if _commit_entity_is_clean(root, sha, rel_posix):
            return sha
    return None


def _update_entity_status(root: Path, entity_dir: Path, new_status: str) -> None:
    mpath = entity_dir / "manifest.json"
    if not mpath.is_file():
        return
    manifest = json.loads(mpath.read_text(encoding="utf-8"))
    ent_id = manifest.get("id")
    ent_type = manifest.get("type")
    manifest["status"] = new_status
    mpath.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    folder = "plugins" if ent_type == "plugin" or entity_dir.parts[-3] == "plugins" else "agents"
    list_key = "plugins" if folder == "plugins" else "agents"
    reg_path = root / folder / "_registry.json"
    if reg_path.is_file():
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
        changed = False
        for item in reg.get(list_key, []):
            if item.get("id") == ent_id:
                item["status"] = new_status
                changed = True
        if changed:
            reg_path.write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _record_containment(log_path: Path, entry: dict[str, Any]) -> None:
    try:
        log_path.parent.mkdir(parents=True, exist_ok=True)
        with log_path.open("a", encoding="utf-8") as fp:
            fp.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass


def reset_entity(
    root: Path,
    target: str,
    triggers: list[str] | tuple[str, ...] = ("bugs", "neo", "keymaster"),
    reason: str = "",
    dry_run: bool = False,
    log_path: Path | None = None,
) -> dict[str, Any]:
    """Reset an offending skill/agent to its last safe Git commit, or quarantine if uncommitted."""
    norm_triggers = [t.strip().lower() for t in triggers if t.strip().lower() in VALID_TRIGGERS]
    if not norm_triggers:
        raise SmithContainmentError(f"At least one valid trigger required: {sorted(VALID_TRIGGERS)}")

    root = root.resolve()
    entity_dir, rel_posix = resolve_entity_dir(root, target)
    mpath = entity_dir / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.is_file() else {}
    safe_commit = find_last_safe_commit(root, rel_posix, manifest)

    action = "reset_to_safe_commit" if safe_commit else "quarantine_uncommitted"
    post_issues: list[str] = []

    if not dry_run:
        if safe_commit:
            co = _run_git(root, ["checkout", safe_commit, "--", rel_posix])
            if co.returncode != 0:
                raise SmithContainmentError(f"git checkout failed: {co.stderr.strip()}")
            _run_git(root, ["clean", "-fd", "--", rel_posix])
            post_issues = scan_entity_clean(entity_dir)
            if post_issues:
                _update_entity_status(root, entity_dir, "quarantine")
                action = "quarantine_after_failed_rescan"
        else:
            _update_entity_status(root, entity_dir, "quarantine")

    result = {
        "ts": utc_now(),
        "agent": "smith",
        "action": action,
        "target": rel_posix,
        "entity_id": manifest.get("id", entity_dir.name),
        "triggers": sorted(set(norm_triggers)),
        "reason": reason[:300],
        "safe_commit": safe_commit,
        "post_scan_issues": post_issues,
        "dry_run": dry_run,
        "verdict": "BLOCK" if post_issues else "PASS",
    }
    if not dry_run:
        _record_containment(log_path or _default_log_path(), result)
    return result


def quarantine_entity(
    root: Path,
    target: str,
    triggers: list[str] | tuple[str, ...] = ("neo",),
    reason: str = "",
    dry_run: bool = False,
    log_path: Path | None = None,
) -> dict[str, Any]:
    root = root.resolve()
    entity_dir, rel_posix = resolve_entity_dir(root, target)
    if not dry_run:
        _update_entity_status(root, entity_dir, "quarantine")
    res = {
        "ts": utc_now(),
        "agent": "smith",
        "action": "quarantine",
        "target": rel_posix,
        "triggers": sorted({t.lower() for t in triggers if t.lower() in VALID_TRIGGERS}) or ["neo"],
        "reason": reason[:300],
        "dry_run": dry_run,
        "verdict": "PASS",
    }
    if not dry_run:
        _record_containment(log_path or _default_log_path(), res)
    return res


def restore_entity(
    root: Path,
    target: str,
    dry_run: bool = False,
    log_path: Path | None = None,
) -> dict[str, Any]:
    root = root.resolve()
    entity_dir, rel_posix = resolve_entity_dir(root, target)
    issues = scan_entity_clean(entity_dir)
    if issues:
        return {
            "ts": utc_now(),
            "agent": "smith",
            "action": "restore_blocked",
            "target": rel_posix,
            "issues": issues,
            "verdict": "BLOCK",
        }
    if not dry_run:
        _update_entity_status(root, entity_dir, "active")
    res = {
        "ts": utc_now(),
        "agent": "smith",
        "action": "restore_active",
        "target": rel_posix,
        "dry_run": dry_run,
        "verdict": "PASS",
    }
    if not dry_run:
        _record_containment(log_path or _default_log_path(), res)
    return res


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Smith (Level 2) containment, Git rollback, and quarantine CLI.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_reset = sub.add_parser("reset", help="Reset offending entity to last safe Git commit (or quarantine).")
    p_reset.add_argument("--target", required=True, help="Entity ID (skill-###/agent-###) or relative path.")
    p_reset.add_argument("--trigger", action="append", default=[], choices=sorted(VALID_TRIGGERS))
    p_reset.add_argument("--reason", default="", help="Verified failure/violation reason.")
    p_reset.add_argument("--dry-run", action="store_true")

    p_quar = sub.add_parser("quarantine", help="Set entity status to quarantine in manifest & registry.")
    p_quar.add_argument("--target", required=True)
    p_quar.add_argument("--trigger", action="append", default=[], choices=sorted(VALID_TRIGGERS))
    p_quar.add_argument("--reason", default="")
    p_quar.add_argument("--dry-run", action="store_true")

    p_rest = sub.add_parser("restore", help="Restore quarantined entity to active after clean re-scan.")
    p_rest.add_argument("--target", required=True)
    p_rest.add_argument("--dry-run", action="store_true")

    args = parser.parse_args(argv)
    try:
        if args.cmd == "reset":
            res = reset_entity(
                args.root,
                args.target,
                triggers=args.trigger or ["bugs", "neo", "keymaster"],
                reason=args.reason,
                dry_run=args.dry_run,
            )
        elif args.cmd == "quarantine":
            res = quarantine_entity(
                args.root,
                args.target,
                triggers=args.trigger or ["neo"],
                reason=args.reason,
                dry_run=args.dry_run,
            )
        else:
            res = restore_entity(args.root, args.target, dry_run=args.dry_run)
    except SmithContainmentError as exc:
        print(f"[SMITH ERROR] {exc}")
        print("[ARCHMATRIX VERDICT] BLOCK")
        return 1

    print(json.dumps(res, indent=2, ensure_ascii=False))
    print(f"[ARCHMATRIX VERDICT] {res['verdict']}")
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
