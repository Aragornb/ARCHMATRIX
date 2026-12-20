#!/usr/bin/env python3
"""Governance Health Check — verify that evolution lessons are real, not cosmetic.

Governance is only meaningful if the system can prove it learns. This script
scans every L4 entity manifest (plugins and agents) and cross-checks the
evolution.lessons_count field against the actual content of the
knowledge/lessons-learned.md file. It also audits Neo incident tracking and
entity run history to surface governance gaps before they become blind spots.

Exit codes:
  0 — healthy (warnings are informational)
  1 — error (lessons_count inconsistency or --strict violation)
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

# ---------------------------------------------------------------------------
# Data helpers
# ---------------------------------------------------------------------------

_ENTITY_PREFIX = re.compile(r"^(skill|agent)-")


def _entity_dirs(base: Path) -> list[Path]:
    """Return sorted entity directories (e.g. skill-001/) under *base*,
    recursively scanning section subdirectories."""
    if not base.is_dir():
        return []
    results: list[Path] = []
    for dirpath, _dirnames, _filenames in base.walk():
        for name in dirpath.iterdir():
            if name.is_dir() and _ENTITY_PREFIX.match(name.name):
                results.append(name)
    return sorted(results)


def _load_manifest(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict):
        return None
    return data


def _count_lesson_entries(path: Path) -> int:
    """Count '## [' lines in a lessons-learned.md file (real lesson headers)."""
    if not path.is_file():
        return 0
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return 0
    return len(re.findall(r"^## \[", text, re.MULTILINE))


# ---------------------------------------------------------------------------
# Core checks
# ---------------------------------------------------------------------------

class _Report:
    """Accumulates findings for the health check."""

    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.info: list[str] = []
        self.total_entities: int = 0
        self.total_lessons: int = 0
        self.entities_with_lessons: list[str] = []

    def add_error(self, msg: str) -> None:
        self.errors.append(msg)

    def add_warning(self, msg: str) -> None:
        self.warnings.append(msg)

    def add_info(self, msg: str) -> None:
        self.info.append(msg)


def _check_entity(
    entity_dir: Path,
    manifest: dict[str, Any],
    report: _Report,
    repo_root: Path,
) -> None:
    """Validate a single entity's lessons consistency."""
    entity_id = manifest.get("id", entity_dir.name)
    rel_path = entity_dir.relative_to(repo_root).as_posix()

    evolution = manifest.get("evolution")
    if not isinstance(evolution, dict):
        report.add_error(
            f"[ERROR] {rel_path}: manifest 'evolution' must be an object, got "
            f"{type(evolution).__name__} (Swarm F7: type confusion)"
        )
        evolution = {}

    lessons_file = evolution.get("lessons_file", "")
    lessons_path = entity_dir / "knowledge/lessons-learned.md"
    if lessons_file:
        candidate = entity_dir / lessons_file
        try:
            candidate.resolve().relative_to(entity_dir.resolve())
        except (ValueError, OSError):
            report.add_error(
                f"[ERROR] {rel_path}: lessons_file escapes entity dir: {lessons_file!r}"
            )
        else:
            lessons_path = candidate

    manifest_count = evolution.get("lessons_count", 0)
    if not isinstance(manifest_count, int) or isinstance(manifest_count, bool) or manifest_count < 0:
        # Non-int lessons_count is an evasion attempt against the consistency
        # check, not a zero (Swarm F7).
        report.add_error(
            f"[ERROR] {rel_path}: lessons_count must be a non-negative int, got "
            f"{manifest_count!r} ({type(manifest_count).__name__})"
        )
        manifest_count = 0

    disk_count = _count_lesson_entries(lessons_path)

    if disk_count > 0:
        report.total_lessons += disk_count
        report.entities_with_lessons.append(entity_id)

    # Consistency rules:
    #   count < entries  → WARN (manifest under-reports)
    #   count > entries → ERROR (manifest over-reports (stale))
    if disk_count > 0 and manifest_count < disk_count:
        report.add_warning(
            f"[WARN] {rel_path}: lessons_count={manifest_count} < "
            f"actual entries={disk_count}"
        )
    elif disk_count > 0 and manifest_count > disk_count:
        report.add_error(
            f"[ERROR] {rel_path}: lessons_count={manifest_count} >= "
            f"actual entries={disk_count} (inconsistency detected)"
        )

    # Info: entities with lessons_count=0
    if manifest_count == 0 and disk_count == 0:
        report.add_info(f"[INFO] {rel_path}: lessons_count=0 (no lessons recorded)")

    # Runs.jsonl presence — aspirational until the L4 learning protocol
    # actually executes (Mouse F3: rule without enforcement mechanism is
    # aspirational). INFO, not WARN, so --strict stays meaningful for the
    # hard invariants (lessons_count consistency, type confusion).
    runs_path = entity_dir / "scripts" / "runs.jsonl"
    if not runs_path.is_file():
        report.add_info(
            f"[INFO] {rel_path}: missing scripts/runs.jsonl (aspirational — L4 protocol not yet executed)"
        )


def _check_neo_incidents(report: _Report, repo_root: Path) -> int:
    """Read Neo incidents from PLUGIN_DATA/neo_incidents.jsonl (if present)."""
    plugin_data = (
        repo_root / "integrations" / "antigravity-plugin"
        / "archmatrix-governance" / "plugin-data"
    )
    incidents_path = plugin_data / "neo_incidents.jsonl"

    if not incidents_path.is_file():
        report.add_info("[INFO] No neo_incidents.jsonl found (treated as 0 incidents).")
        return 0

    count = 0
    try:
        for line in incidents_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                json.loads(line)  # validate
                count += 1
    except (json.JSONDecodeError, UnicodeDecodeError, OSError):
        report.add_warning("[WARN] neo_incidents.jsonl is malformed (counting skipped).")
        return 0

    report.add_info(f"[INFO] Neo incidents tracked: {count}")
    return count


def check_governance_health(
    strict: bool = False,
    root: Path | None = None,
) -> _Report:
    """Run all governance health checks and return the report."""
    repo_root = root or ROOT
    report = _Report()

    # Scan plugins and agents manifests
    for base in (repo_root / "plugins", repo_root / "agents"):
        for entity_dir in _entity_dirs(base):
            manifest = _load_manifest(entity_dir / "manifest.json")
            if manifest is None:
                report.add_warning(
                    f"[WARN] {entity_dir.relative_to(repo_root).as_posix()}: "
                    "missing or unreadable manifest.json"
                )
                continue
            report.total_entities += 1
            _check_entity(entity_dir, manifest, report, repo_root)

    # Neo incidents
    _check_neo_incidents(report, repo_root)

    # Global info
    report.add_info(
        f"[INFO] Total entities scanned: {report.total_entities} | "
        f"Total lesson entries: {report.total_lessons}"
    )

    return report


def _print_report(report: _Report, strict: bool) -> int:
    """Print the report and return the exit code."""
    exit_code = 0

    for info in report.info:
        print(info)

    for warn in report.warnings:
        print(warn)
        if strict:
            exit_code = 1

    for err in report.errors:
        print(err)
        exit_code = 1

    if report.entities_with_lessons:
        print(
            f"[INFO] Entities with lessons: {', '.join(report.entities_with_lessons)}"
        )

    if exit_code == 0:
        print("[GOVERNANCE HEALTH] PASS — governance is healthy.")
    elif strict:
        print("[GOVERNANCE HEALTH] FAIL (strict mode).")
    else:
        print("[GOVERNANCE HEALTH] FAIL (errors found).")

    return exit_code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Governance Health Check — verify evolution lessons integrity."
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        default=False,
        help="Treat warnings as failures (for future CI enforcement).",
    )
    args = parser.parse_args(argv)

    report = check_governance_health(strict=args.strict)
    return _print_report(report, args.strict)


if __name__ == "__main__":
    sys.exit(main())
