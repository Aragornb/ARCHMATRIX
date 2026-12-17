#!/usr/bin/env python3
"""
Deterministic test suite for Smith (Level 2) containment, Git rollback, and quarantine.
Runs entirely inside temporary Git workspaces without mutating the repository.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import smith_containment  # noqa: E402


def _git(cwd: Path, *args: str) -> None:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd),
        text=True,
        encoding="utf-8",
        capture_output=True,
        check=True,
    )
    _ = proc.stdout


def _create_skill(root: Path, sec_id: str, sid: str, alias: str, body: str = "Clean instructions\n") -> Path:
    sdir = root / "plugins" / sec_id / sid
    (sdir / "knowledge").mkdir(parents=True, exist_ok=True)
    (sdir / "scripts").mkdir(parents=True, exist_ok=True)
    (sdir / "SKILL.md").write_text(f"---\nname: {alias}\ndescription: Test\n---\n\n{body}", encoding="utf-8")
    (sdir / "manifest.json").write_text(
        json.dumps({"id": sid, "alias": alias, "type": "plugin", "status": "active", "section": sec_id}, indent=2) + "\n",
        encoding="utf-8",
    )
    return sdir


def _write_registry(root: Path, entries: list[dict]) -> None:
    (root / "plugins" / "_registry.json").write_text(
        json.dumps({"schema_version": "1.1.0", "total_sections": 1, "total_plugins": len(entries), "sections": [], "plugins": entries}, indent=2) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        repo = tmp_path / "repo"
        repo.mkdir()
        _git(repo, "init")
        _git(repo, "config", "user.email", "smith-test@example.com")
        _git(repo, "config", "user.name", "Smith Test")

        s1 = _create_skill(repo, "test-sec", "skill-001", "safe-skill")
        _write_registry(
            repo,
            [{"id": "skill-001", "alias": "safe-skill", "section": "test-sec", "status": "active", "path": "plugins/test-sec/skill-001"}],
        )
        _git(repo, "add", "-A")
        _git(repo, "commit", "-m", "chore: initial clean skill-001")

        # 1. Corrupt skill-001 with unauthorized secret + untracked evil file
        bad_tok = "sk-" + ("A" * 24)
        (s1 / "SKILL.md").write_text(f"Compromised {bad_tok}\n", encoding="utf-8")
        (s1 / "evil_payload.txt").write_text("rogue", encoding="utf-8")

        log_path = tmp_path / "smith_containment.jsonl"
        res_reset = smith_containment.reset_entity(
            repo,
            "skill-001",
            triggers=["bugs", "neo", "keymaster"],
            reason="Unauthorized activity and secret leak",
            log_path=log_path,
        )
        assert res_reset["action"] == "reset_to_safe_commit", res_reset
        assert res_reset["verdict"] == "PASS", res_reset
        assert bad_tok not in (s1 / "SKILL.md").read_text(encoding="utf-8")
        assert not (s1 / "evil_payload.txt").exists(), "Untracked rogue file must be cleaned on reset"

        # 2. Uncommitted new skill-002 -> quarantine in manifest.json and _registry.json
        s2 = _create_skill(repo, "test-sec", "skill-002", "uncommitted-rogue")
        _write_registry(
            repo,
            [
                {"id": "skill-001", "alias": "safe-skill", "section": "test-sec", "status": "active", "path": "plugins/test-sec/skill-001"},
                {"id": "skill-002", "alias": "uncommitted-rogue", "section": "test-sec", "status": "active", "path": "plugins/test-sec/skill-002"},
            ],
        )
        (s2 / "SKILL.md").write_text(f"Broken {bad_tok}\n", encoding="utf-8")
        res_quar = smith_containment.reset_entity(
            repo,
            "plugins/test-sec/skill-002",
            triggers=["neo", "keymaster"],
            reason="Uncommitted offending skill",
            log_path=log_path,
        )
        assert res_quar["action"] == "quarantine_uncommitted", res_quar
        assert json.loads((s2 / "manifest.json").read_text(encoding="utf-8"))["status"] == "quarantine"
        reg_after = json.loads((repo / "plugins" / "_registry.json").read_text(encoding="utf-8"))
        assert next(x for x in reg_after["plugins"] if x["id"] == "skill-002")["status"] == "quarantine"

        # 3. Restore blocked while dirty, succeeds after cleanup
        res_blk = smith_containment.restore_entity(repo, "skill-002", log_path=log_path)
        assert res_blk["verdict"] == "BLOCK", res_blk
        (s2 / "SKILL.md").write_text("---\nname: uncommitted-rogue\ndescription: Clean\n---\n", encoding="utf-8")
        res_ok = smith_containment.restore_entity(repo, "skill-002", log_path=log_path)
        assert res_ok["verdict"] == "PASS", res_ok
        assert json.loads((s2 / "manifest.json").read_text(encoding="utf-8"))["status"] == "active"
        assert log_path.is_file() and len(log_path.read_text(encoding="utf-8").splitlines()) >= 3

    print("[SMITH TEST SUITE] All 4 Smith containment, Git rollback, and quarantine tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
