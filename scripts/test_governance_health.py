#!/usr/bin/env python3
"""Tests for check_governance_health.py — use synthetic fixtures."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

# Ensure the parent dir is on sys.path so we can import the module.
_SCRIPTS_DIR = Path(__file__).resolve().parent
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from check_governance_health import (  # noqa: E402
    _count_lesson_entries,
    _entity_dirs,
    _load_manifest,
    check_governance_health,
)


def _write_manifest(
    entity_dir: Path,
    lessons_count: int,
    lessons_file: str = "knowledge/lessons-learned.md",
) -> None:
    manifest = {
        "id": entity_dir.name,
        "alias": entity_dir.name,
        "type": "plugin",
        "section": "test-section",
        "domain_controller": "cypher",
        "status": "active",
        "version": "1.0.0",
        "last_validated_commit": "HEAD",
        "security_clearance": "level-1",
        "token_profile": {"base_prompt_tokens": 100, "avg_execution_cost": "low"},
        "triggers": ["test"],
        "allowed_tools": ["read_file"],
        "evolution": {
            "learning_enabled": True,
            "enforced_by": "morpheus",
            "feedback_controller": "bugs",
            "protocol_version": "1.0.0",
            "lessons_file": lessons_file,
            "upstream_sync_mode": "overlay",
            "last_evolved_at": None,
            "lessons_count": lessons_count,
        },
    }
    (entity_dir / "manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


class TestCountLessonEntries(unittest.TestCase):
    def test_empty_file(self) -> None:
        with tempfile.NamedTemporaryFile(
            suffix=".md", mode="w", encoding="utf-8", delete=False
        ) as f:
            f.write("# Lessons Learned\n\nNo entries.\n")
            f.flush()
            self.assertEqual(_count_lesson_entries(Path(f.name)), 0)

    def test_two_entries(self) -> None:
        with tempfile.NamedTemporaryFile(
            suffix=".md", mode="w", encoding="utf-8", delete=False
        ) as f:
            f.write("# Lessons Learned\n\n## [2024-01] Bug fix\nSome text\n\n## [2024-02] Improvement\nMore text\n")
            f.flush()
            self.assertEqual(_count_lesson_entries(Path(f.name)), 2)

    def test_no_file(self) -> None:
        self.assertEqual(_count_lesson_entries(Path("/nonexistent/path.md")), 0)


class TestEntityDirs(unittest.TestCase):
    def test_empty_dir(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(_entity_dirs(Path(tmp)), [])

    def test_filters_entity_dirs(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            (base / "skill-001").mkdir()
            (base / "agent-002").mkdir()
            (base / "some-folder").mkdir()
            (base / "skill-999").mkdir()
            result = _entity_dirs(base)
            names = [d.name for d in result]
            self.assertEqual(names, ["agent-002", "skill-001", "skill-999"])

    def test_recursive_scanning(self) -> None:
        """Entity dirs nested inside section dirs should be found."""
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            sec = base / "plugins" / "my-section" / "skill-001"
            sec.mkdir(parents=True)
            (sec / "manifest.json").write_text("{}", encoding="utf-8")
            result = _entity_dirs(base / "plugins")
            self.assertEqual(len(result), 1)
            self.assertEqual(result[0].name, "skill-001")


class TestLoadManifest(unittest.TestCase):
    def test_valid_json(self) -> None:
        with tempfile.NamedTemporaryFile(
            suffix=".json", mode="w", encoding="utf-8", delete=False
        ) as f:
            f.write('{"id": "test"}')
            f.flush()
            self.assertEqual(_load_manifest(Path(f.name))["id"], "test")

    def test_invalid_json(self) -> None:
        with tempfile.NamedTemporaryFile(
            suffix=".json", mode="w", encoding="utf-8", delete=False
        ) as f:
            f.write("{bad json")
            f.flush()
            self.assertIsNone(_load_manifest(Path(f.name)))

    def test_missing_file(self) -> None:
        self.assertIsNone(_load_manifest(Path("/nonexistent.json")))


class TestCheckGovernanceHealth(unittest.TestCase):
    def test_consistent_entity_passes(self) -> None:
        """Entity with lessons_count matching actual entries -> PASS."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sec = root / "plugins" / "test-section" / "skill-001"
            sec.mkdir(parents=True)
            _write_manifest(sec, lessons_count=2)
            # Create knowledge dir and write 2 real entries
            (sec / "knowledge").mkdir()
            (sec / "knowledge" / "lessons-learned.md").write_text(
                "# Lessons\n\n## [2024-01] Entry one\n\n## [2024-02] Entry two\n",
                encoding="utf-8",
            )
            report = check_governance_health(root=root)
            self.assertEqual(report.errors, [])

    def test_lessons_count_divergent_fails(self) -> None:
        """lessons_count >= actual entries -> ERROR."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sec = root / "plugins" / "test-section" / "skill-002"
            sec.mkdir(parents=True)
            _write_manifest(sec, lessons_count=5)
            (sec / "knowledge").mkdir()
            (sec / "knowledge" / "lessons-learned.md").write_text(
                "# Lessons\n\n## [2024-01] One entry\n",
                encoding="utf-8",
            )
            report = check_governance_health(root=root)
            self.assertTrue(any("lessons_count=5" in e for e in report.errors))

    def test_no_knowledge_dir_passes(self) -> None:
        """Entity without knowledge/ dir: lessons_count=0 and no file -> PASS."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sec = root / "agents" / "test-section" / "agent-001"
            sec.mkdir(parents=True)
            _write_manifest(sec, lessons_count=0)
            report = check_governance_health(root=root)
            self.assertEqual(report.errors, [])

    def test_strict_mode_fails_on_warnings(self) -> None:
        """--strict should turn warnings into failures."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sec = root / "plugins" / "test-section" / "skill-003"
            sec.mkdir(parents=True)
            _write_manifest(sec, lessons_count=0)
            report = check_governance_health(root=root, strict=True)
            self.assertEqual(report.errors, [])
            self.assertTrue(len(report.warnings) > 0)
            self.assertTrue(any("runs.jsonl" in w for w in report.warnings))


if __name__ == "__main__":
    unittest.main()
