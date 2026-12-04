#!/usr/bin/env python3
"""Local ARCHMATRIX repository validator (Architect, Bugs, Trinity, Morpheus, and Neo checks)."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

REQUIRED_MANIFEST_KEYS = (
    "id",
    "alias",
    "type",
    "section",
    "domain_controller",
    "status",
    "version",
    "last_validated_commit",
    "security_clearance",
    "token_profile",
    "triggers",
    "allowed_tools",
    "evolution",
)
REQUIRED_EVOLUTION_KEYS = (
    "learning_enabled",
    "enforced_by",
    "feedback_controller",
    "protocol_version",
    "lessons_file",
    "upstream_sync_mode",
    "last_evolved_at",
    "lessons_count",
)
REQUIRED_SECTION_KEYS = (
    "section_id",
    "title",
    "entity_type",
    "domain_controller",
    "process_family",
    "thematic_scope",
    "correlated_knowledge_topics",
    "correlated_sections",
    "entity_count",
    "entity_ids",
)
VALID_CONTROLLERS = ("niobe", "cypher", "merovingian")
VALID_SYNC_MODES = ("overlay", "direct-and-overlay")
SECRET_PATTERN = re.compile(
    r"(?:"
    r"sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{20,}"
    r"|gh[pousr]_[A-Za-z0-9]{30,}"
    r"|github_pat_[A-Za-z0-9_]{30,}"
    r"|AKIA[0-9A-Z]{16}"
    r"|AIza[0-9A-Za-z_-]{35}"
    r"|xox[baprs]-[0-9A-Za-z-]{10,}"
    r"|-----BEGIN\s+(?:[A-Z0-9]+\s+){0,3}PRIVATE KEY-----"
    r"|eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
    r"|(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqps?)://[^\s:@/]+:[^\s@/]+@[^\s/]+"
    r")"
)
FORBIDDEN_FILENAMES = {".env", "credentials.json"}
FORBIDDEN_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".kdbx"}


def validate_group(
    base_dir: Path,
    entity_type: str,
    registry_filename: str,
    registry_list_key: str,
    registry_count_key: str,
) -> tuple[int, int]:
    prefix = "skill-" if entity_type == "plugin" else "agent-"
    doc_file = "SKILL.md" if entity_type == "plugin" else "AGENT.md"

    orphans = [
        d for d in base_dir.iterdir()
        if d.is_dir() and d.name.startswith(prefix)
    ]
    assert not orphans, f"Orphan {entity_type} dirs outside sections: {[d.name for d in orphans]}"

    section_dirs = sorted(d for d in base_dir.iterdir() if d.is_dir())
    assert section_dirs, f"No section directories found in {base_dir}"

    seen_ids: set[str] = set()
    seen_aliases: set[str] = set()
    disk_entities: dict[str, dict] = {}
    disk_sections: dict[str, dict] = {}

    for sec_dir in section_dirs:
        sec_json_path = sec_dir / "_section.json"
        sec_ctx_path = sec_dir / "SECTION_CONTEXT.md"
        assert sec_json_path.exists(), f"Missing _section.json in {sec_dir}"
        assert sec_ctx_path.exists(), f"Missing SECTION_CONTEXT.md in {sec_dir}"

        sec_data = json.loads(sec_json_path.read_text(encoding="utf-8"))
        for key in REQUIRED_SECTION_KEYS:
            assert key in sec_data, f"Missing '{key}' in {sec_json_path}"
        assert sec_data["section_id"] == sec_dir.name, (
            f"section_id '{sec_data['section_id']}' != dir '{sec_dir.name}'"
        )
        assert sec_data["entity_type"] == entity_type, (
            f"entity_type '{sec_data['entity_type']}' != '{entity_type}' in {sec_json_path}"
        )
        assert sec_data["domain_controller"] in VALID_CONTROLLERS, (
            f"Invalid domain_controller in {sec_json_path}"
        )

        entity_dirs = sorted(d for d in sec_dir.iterdir() if d.is_dir())
        assert entity_dirs, f"Empty section directory: {sec_dir}"

        found_ids_in_sec: list[str] = []
        for ed in entity_dirs:
            assert ed.name.startswith(prefix), (
                f"Unexpected subdirectory '{ed.name}' inside section {sec_dir}"
            )
            for req in (doc_file, "manifest.json", "knowledge", "scripts"):
                assert (ed / req).exists(), f"Missing '{req}' in {ed}"

            manifest_path = ed / "manifest.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for key in REQUIRED_MANIFEST_KEYS:
                assert key in manifest, f"Missing key '{key}' in {manifest_path}"
            assert manifest["type"] == entity_type, (
                f"Manifest type '{manifest['type']}' != '{entity_type}' in {manifest_path}"
            )
            assert manifest["section"] == sec_dir.name, (
                f"Manifest section '{manifest['section']}' != '{sec_dir.name}' in {manifest_path}"
            )
            assert manifest["domain_controller"] == sec_data["domain_controller"], (
                f"Domain mismatch in {manifest_path}: "
                f"{manifest['domain_controller']} != {sec_data['domain_controller']}"
            )
            tp = manifest["token_profile"]
            assert isinstance(tp, dict) and "base_prompt_tokens" in tp and "avg_execution_cost" in tp, (
                f"Invalid token_profile in {manifest_path}"
            )

            ev = manifest["evolution"]
            assert isinstance(ev, dict), f"Invalid evolution block in {manifest_path}"
            for ekey in REQUIRED_EVOLUTION_KEYS:
                assert ekey in ev, f"Missing evolution.{ekey} in {manifest_path}"
            assert isinstance(ev["learning_enabled"], bool), f"Invalid learning_enabled in {manifest_path}"
            assert ev["enforced_by"] == "morpheus", f"Invalid enforced_by in {manifest_path}"
            assert ev["feedback_controller"] == "bugs", f"Invalid feedback_controller in {manifest_path}"
            assert ev["upstream_sync_mode"] in VALID_SYNC_MODES, (
                f"Invalid upstream_sync_mode in {manifest_path}"
            )
            assert isinstance(ev["lessons_count"], int) and ev["lessons_count"] >= 0, (
                f"Invalid lessons_count in {manifest_path}"
            )

            eid = manifest["id"]
            alias = manifest["alias"]
            assert eid == ed.name, f"Manifest id '{eid}' != folder '{ed.name}'"
            assert eid not in seen_ids, f"Duplicate {entity_type} id: {eid}"
            assert alias not in seen_aliases, f"Duplicate {entity_type} alias: {alias}"
            seen_ids.add(eid)
            seen_aliases.add(alias)
            found_ids_in_sec.append(eid)
            disk_entities[eid] = manifest

        assert sec_data["entity_count"] == len(found_ids_in_sec), (
            f"entity_count mismatch in {sec_json_path}: "
            f"{sec_data['entity_count']} != {len(found_ids_in_sec)}"
        )
        assert sorted(sec_data["entity_ids"]) == sorted(found_ids_in_sec), (
            f"entity_ids mismatch in {sec_json_path}"
        )
        disk_sections[sec_dir.name] = sec_data

    reg_path = base_dir / registry_filename
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    assert reg.get("total_sections") == len(reg.get("sections", [])) == len(disk_sections), (
        f"Section count mismatch in {reg_path}"
    )
    assert reg.get(registry_count_key) == len(reg.get(registry_list_key, [])) == len(disk_entities), (
        f"Entity count mismatch in {reg_path}"
    )

    for sec_entry in reg["sections"]:
        sid = sec_entry["section_id"]
        assert sid in disk_sections, f"Unknown section '{sid}' in {reg_path}"
        assert sec_entry["entity_count"] == disk_sections[sid]["entity_count"], (
            f"Registry section count mismatch for '{sid}' in {reg_path}"
        )
        assert (ROOT / sec_entry["path"]).exists(), f"Missing section path '{sec_entry['path']}'"

    for ent_entry in reg[registry_list_key]:
        eid = ent_entry["id"]
        assert eid in disk_entities, f"Unknown entity '{eid}' in {reg_path}"
        assert ent_entry["section"] == disk_entities[eid]["section"], (
            f"Registry section mismatch for '{eid}' in {reg_path}"
        )
        assert (ROOT / ent_entry["path"]).exists(), f"Missing entity path '{ent_entry['path']}'"

    return len(disk_sections), len(disk_entities)


def validate_all_json_files() -> int:
    json_files = list(ROOT.glob("plugins/**/*.json")) + list(ROOT.glob("agents/**/*.json"))
    assert json_files, "No JSON files found under plugins/ or agents/."
    for path in json_files:
        json.loads(path.read_text(encoding="utf-8"))
    return len(json_files)


def scan_secrets() -> list[tuple[Path, str]]:
    hits: list[tuple[Path, str]] = []
    for file_path in ROOT.rglob("*"):
        if ".git" in file_path.parts or file_path.is_symlink() or not file_path.is_file():
            continue
        name = file_path.name
        if (
            name in FORBIDDEN_FILENAMES
            or (name.startswith(".env.") and name != ".env.example")
            or file_path.suffix.lower() in FORBIDDEN_SUFFIXES
        ):
            hits.append((file_path, f"forbidden_file:{name}"))
            continue
        try:
            content = file_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for match in SECRET_PATTERN.finditer(content):
            hits.append((file_path, match.group(0)))
    return hits


def main() -> int:
    try:
        json_count = validate_all_json_files()
        p_sec, p_cnt = validate_group(
            ROOT / "plugins", "plugin", "_registry.json", "plugins", "total_plugins"
        )
        a_sec, a_cnt = validate_group(
            ROOT / "agents", "agent", "_registry.json", "agents", "total_agents"
        )
        print(
            f"[ARCHITECT & BUGS] Validated {json_count} JSON files | "
            f"{p_cnt} plugins in {p_sec} sections | {a_cnt} agents in {a_sec} sections (evolution enabled)."
        )
        secret_hits = scan_secrets()
        if secret_hits:
            for path, token in secret_hits:
                print(f"[NEO CRITICAL] Potential secret in {path}: {token[:8]}...")
            return 1
        print("[NEO] Secret scan passed (0 matches).")
        return 0
    except Exception as exc:
        print(f"[BUGS ERROR] Validation failed: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
