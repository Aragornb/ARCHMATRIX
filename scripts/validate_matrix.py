#!/usr/bin/env python3
"""Local ARCHMATRIX repository validator (Architect, Bugs, Trinity, Morpheus, and Neo checks)."""

from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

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
VALID_CONTROLLERS = (
    "niobe",
    "cypher",
    "merovingian",
    "brown",
    "jones",
    "jackson",
    "johnson",
    "thompson",
)
VALID_SYNC_MODES = ("overlay", "direct-and-overlay")
SECRET_PATTERN = re.compile(
    r"(?:"
    r"(?<![A-Za-z0-9_-])sk-(?:ant-[A-Za-z0-9_-]{20,}|proj-[A-Za-z0-9_-]{20,}|[A-Za-z0-9]{20,})"
    r"|(?<![A-Za-z0-9_])(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{20,}"
    r"|(?<![A-Za-z0-9_])gh[pousr]_[A-Za-z0-9]{30,}"
    r"|(?<![A-Za-z0-9_])github_pat_[A-Za-z0-9_]{30,}"
    r"|(?<![A-Za-z0-9_])AKIA[0-9A-Z]{16}"
    r"|(?<![A-Za-z0-9_])AIza[0-9A-Za-z_-]{35}"
    r"|(?<![A-Za-z0-9_])xox[baprs]-[0-9A-Za-z-]{10,}"
    r"|-----BEGIN\s+(?:[A-Z0-9]+\s+){0,3}PRIVATE KEY-----"
    r"|(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
    r"|(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqps?)://[^\s:@/]+:[^\s@/]+@[^\s/]+"
    r")"
)
FORBIDDEN_FILENAMES = {".env", "credentials.json"}
FORBIDDEN_SUFFIXES = {".pem", ".key", ".p12", ".pfx", ".kdbx"}


def collect_group_findings(
    base_dir: Path,
    entity_type: str,
    registry_filename: str,
    registry_list_key: str,
    registry_count_key: str,
    root: Path | None = None,
) -> tuple[int, int, list[str]]:
    repo_root = root or ROOT
    prefix = "skill-" if entity_type == "plugin" else "agent-"
    doc_file = "SKILL.md" if entity_type == "plugin" else "AGENT.md"
    findings: list[str] = []

    if not base_dir.is_dir():
        return 0, 0, [f"Missing base directory: {base_dir}"]

    orphans = [
        d for d in sorted(base_dir.iterdir())
        if d.is_dir() and d.name.startswith(prefix)
    ]
    if orphans:
        findings.append(f"Orphan {entity_type} dirs outside sections: {[d.name for d in orphans]}")

    section_dirs = sorted(d for d in base_dir.iterdir() if d.is_dir() and not d.name.startswith(prefix))
    if not section_dirs:
        findings.append(f"No section directories found in {base_dir}")

    seen_ids: set[str] = set()
    seen_aliases: set[str] = set()
    disk_entities: dict[str, dict] = {}
    disk_sections: dict[str, dict] = {}

    for sec_dir in section_dirs:
        sec_json_path = sec_dir / "_section.json"
        sec_ctx_path = sec_dir / "SECTION_CONTEXT.md"
        if not sec_json_path.exists():
            findings.append(f"Missing _section.json in {sec_dir.relative_to(repo_root).as_posix()}")
            continue
        if not sec_ctx_path.exists():
            findings.append(f"Missing SECTION_CONTEXT.md in {sec_dir.relative_to(repo_root).as_posix()}")

        try:
            sec_data = json.loads(sec_json_path.read_text(encoding="utf-8"))
        except Exception as exc:
            findings.append(f"Invalid JSON in {sec_json_path.relative_to(repo_root).as_posix()}: {exc}")
            continue

        for key in REQUIRED_SECTION_KEYS:
            if key not in sec_data:
                findings.append(f"Missing '{key}' in {sec_json_path.relative_to(repo_root).as_posix()}")
        if sec_data.get("section_id") != sec_dir.name:
            findings.append(
                f"section_id '{sec_data.get('section_id')}' != dir '{sec_dir.name}'"
            )
        if sec_data.get("entity_type") != entity_type:
            findings.append(
                f"entity_type '{sec_data.get('entity_type')}' != '{entity_type}' in {sec_dir.name}"
            )
        if sec_data.get("domain_controller") not in VALID_CONTROLLERS:
            findings.append(f"Invalid domain_controller in {sec_dir.name}")

        entity_dirs = sorted(d for d in sec_dir.iterdir() if d.is_dir())
        if not entity_dirs:
            findings.append(f"Empty section directory: {sec_dir.relative_to(repo_root).as_posix()}")

        found_ids_in_sec: list[str] = []
        for ed in entity_dirs:
            if not ed.name.startswith(prefix):
                findings.append(f"Unexpected subdirectory '{ed.name}' inside section {sec_dir.name}")
                continue
            for req in (doc_file, "manifest.json", "knowledge", "scripts"):
                if not (ed / req).exists():
                    findings.append(f"Missing '{req}' in {ed.relative_to(repo_root).as_posix()}")

            manifest_path = ed / "manifest.json"
            if not manifest_path.is_file():
                continue
            try:
                manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            except Exception as exc:
                findings.append(f"Invalid JSON in {manifest_path.relative_to(repo_root).as_posix()}: {exc}")
                continue

            for key in REQUIRED_MANIFEST_KEYS:
                if key not in manifest:
                    findings.append(f"Missing key '{key}' in {ed.name}/manifest.json")
            if manifest.get("type") != entity_type:
                findings.append(f"Manifest type '{manifest.get('type')}' != '{entity_type}' in {ed.name}")
            if manifest.get("section") != sec_dir.name:
                findings.append(f"Manifest section '{manifest.get('section')}' != '{sec_dir.name}' in {ed.name}")
            if manifest.get("domain_controller") != sec_data.get("domain_controller"):
                findings.append(f"Domain mismatch in {ed.name}/manifest.json")

            tp = manifest.get("token_profile")
            if not (isinstance(tp, dict) and "base_prompt_tokens" in tp and "avg_execution_cost" in tp):
                findings.append(f"Invalid token_profile in {ed.name}/manifest.json")

            ev = manifest.get("evolution")
            if not isinstance(ev, dict):
                findings.append(f"Invalid evolution block in {ed.name}/manifest.json")
            else:
                for ekey in REQUIRED_EVOLUTION_KEYS:
                    if ekey not in ev:
                        findings.append(f"Missing evolution.{ekey} in {ed.name}/manifest.json")
                if not isinstance(ev.get("learning_enabled"), bool):
                    findings.append(f"Invalid learning_enabled in {ed.name}/manifest.json")
                if ev.get("enforced_by") != "morpheus":
                    findings.append(f"Invalid enforced_by in {ed.name}/manifest.json")
                if ev.get("feedback_controller") != "bugs":
                    findings.append(f"Invalid feedback_controller in {ed.name}/manifest.json")
                if ev.get("upstream_sync_mode") not in VALID_SYNC_MODES:
                    findings.append(f"Invalid upstream_sync_mode in {ed.name}/manifest.json")
                if not (isinstance(ev.get("lessons_count"), int) and ev["lessons_count"] >= 0):
                    findings.append(f"Invalid lessons_count in {ed.name}/manifest.json")

            eid = manifest.get("id")
            alias = manifest.get("alias")
            if eid != ed.name:
                findings.append(f"Manifest id '{eid}' != folder '{ed.name}'")
            if eid in seen_ids:
                findings.append(f"Duplicate {entity_type} id: {eid}")
            if alias in seen_aliases:
                findings.append(f"Duplicate {entity_type} alias: {alias}")
            if isinstance(eid, str):
                seen_ids.add(eid)
                found_ids_in_sec.append(eid)
                disk_entities[eid] = manifest
            if isinstance(alias, str):
                seen_aliases.add(alias)

        if sec_data.get("entity_count") != len(found_ids_in_sec):
            findings.append(
                f"entity_count mismatch in {sec_dir.name}/_section.json: "
                f"{sec_data.get('entity_count')} != {len(found_ids_in_sec)}"
            )
        if sorted(sec_data.get("entity_ids", [])) != sorted(found_ids_in_sec):
            findings.append(f"entity_ids mismatch in {sec_dir.name}/_section.json")
        disk_sections[sec_dir.name] = sec_data

    reg_path = base_dir / registry_filename
    if not reg_path.is_file():
        findings.append(f"Missing registry file: {reg_path.relative_to(repo_root).as_posix()}")
        return len(disk_sections), len(disk_entities), findings

    try:
        reg = json.loads(reg_path.read_text(encoding="utf-8"))
    except Exception as exc:
        findings.append(f"Invalid JSON in {registry_filename}: {exc}")
        return len(disk_sections), len(disk_entities), findings

    if not (reg.get("total_sections") == len(reg.get("sections", [])) == len(disk_sections)):
        findings.append(f"Section count mismatch in {entity_type}/{registry_filename}")
    if not (reg.get(registry_count_key) == len(reg.get(registry_list_key, [])) == len(disk_entities)):
        findings.append(f"Entity count mismatch in {entity_type}/{registry_filename}")

    for sec_entry in reg.get("sections", []):
        sid = sec_entry.get("section_id")
        if sid not in disk_sections:
            findings.append(f"Unknown section '{sid}' in {entity_type}/{registry_filename}")
        elif sec_entry.get("entity_count") != disk_sections[sid].get("entity_count"):
            findings.append(f"Registry section count mismatch for '{sid}' in {entity_type}/{registry_filename}")
        if not (repo_root / str(sec_entry.get("path", ""))).exists():
            findings.append(f"Missing section path '{sec_entry.get('path')}'")

    for ent_entry in reg.get(registry_list_key, []):
        eid = ent_entry.get("id")
        if eid not in disk_entities:
            findings.append(f"Unknown entity '{eid}' in {entity_type}/{registry_filename}")
        elif ent_entry.get("section") != disk_entities[eid].get("section"):
            findings.append(f"Registry section mismatch for '{eid}' in {entity_type}/{registry_filename}")
        if not (repo_root / str(ent_entry.get("path", ""))).exists():
            findings.append(f"Missing entity path '{ent_entry.get('path')}'")

    return len(disk_sections), len(disk_entities), findings


def validate_group(
    base_dir: Path,
    entity_type: str,
    registry_filename: str,
    registry_list_key: str,
    registry_count_key: str,
) -> tuple[int, int]:
    sec_count, ent_count, findings = collect_group_findings(
        base_dir, entity_type, registry_filename, registry_list_key, registry_count_key, ROOT
    )
    assert not findings, findings[0]
    return sec_count, ent_count


def validate_all_json_files(root: Path | None = None) -> int:
    repo_root = root or ROOT
    json_files = list(repo_root.glob("plugins/**/*.json")) + list(repo_root.glob("agents/**/*.json"))
    assert json_files, "No JSON files found under plugins/ or agents/."
    for path in json_files:
        json.loads(path.read_text(encoding="utf-8"))
    return len(json_files)


def _python_symbols(py_path: Path) -> set[str]:
    tree = ast.parse(py_path.read_text(encoding="utf-8"), filename=str(py_path))
    symbols: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            symbols.add(node.name)
        elif isinstance(node, ast.Assign):
            for tgt in node.targets:
                if isinstance(tgt, ast.Name):
                    symbols.add(tgt.id)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            symbols.add(node.target.id)
    return symbols


def validate_enforcement_inventory(root: Path | None = None) -> list[str]:
    repo_root = root or ROOT
    inv_path = repo_root / "core" / "enforcement_inventory.json"
    if not inv_path.is_file():
        return ["Missing core/enforcement_inventory.json"]
    try:
        inv = json.loads(inv_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return [f"Invalid JSON in core/enforcement_inventory.json: {exc}"]

    findings: list[str] = []
    chars = inv.get("characters")
    rules = inv.get("rules")
    if not isinstance(chars, list) or not isinstance(rules, list):
        return ["core/enforcement_inventory.json must define 'characters' and 'rules' arrays."]

    disk_specs = {
        p.relative_to(repo_root).as_posix()
        for p in repo_root.glob("core/level-*/*.md")
        if p.is_file()
    }
    declared_specs: set[str] = set()
    symbol_cache: dict[Path, set[str]] = {}

    def verify_mechanism(owner_label: str, mech: dict) -> bool:
        rel = str(mech.get("file") or "")
        if not rel:
            findings.append(f"Inventory {owner_label}: mechanism missing 'file'.")
            return False
        target = repo_root / rel
        if not target.is_file():
            findings.append(f"Inventory {owner_label}: missing mechanism file '{rel}'.")
            return False
        sym = mech.get("symbol")
        if sym and target.suffix == ".py":
            if target not in symbol_cache:
                symbol_cache[target] = _python_symbols(target)
            if sym not in symbol_cache[target]:
                findings.append(f"Inventory {owner_label}: missing symbol '{sym}' in '{rel}'.")
                return False
        return True

    for char in chars:
        cid = str(char.get("id") or "unknown")
        spec_path = str(char.get("spec_path") or "")
        if spec_path:
            declared_specs.add(spec_path)
            if not (repo_root / spec_path).is_file():
                findings.append(f"Inventory character '{cid}': missing spec_path '{spec_path}'.")
        else:
            findings.append(f"Inventory character '{cid}': missing spec_path.")
        mechs = char.get("mechanisms") or []
        if not mechs:
            findings.append(f"Inventory character '{cid}': must declare at least one mechanism.")
        for m in mechs:
            verify_mechanism(f"character:{cid}", m)

    missing_from_inv = sorted(disk_specs - declared_specs)
    if missing_from_inv:
        findings.append(f"Core specs missing from enforcement_inventory.json: {missing_from_inv}")

    for rule in rules:
        rid = str(rule.get("id") or "unknown")
        level = str(rule.get("enforcement_level") or "")
        mechs = rule.get("mechanisms") or []
        verified = 0
        for m in mechs:
            if verify_mechanism(f"rule:{rid}", m):
                verified += 1
        if level in ("hard_block", "ask_gate", "ci_check") and verified == 0:
            findings.append(f"Inventory rule '{rid}' ({level}) has no verified mechanism.")

    return findings


def scan_secrets(root: Path | None = None) -> list[tuple[Path, str]]:
    repo_root = root or ROOT
    learned_secret_patterns: list[tuple[str, re.Pattern[str]]] = []
    try:
        import neo_learning  # noqa: E402

        learned_secret_patterns = neo_learning.load_active_patterns(repo_root, "secret")
    except Exception:
        learned_secret_patterns = []

    hits: list[tuple[Path, str]] = []
    for file_path in repo_root.rglob("*"):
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
        for sig_id, pat in learned_secret_patterns:
            for match in pat.finditer(content):
                hits.append((file_path, f"{sig_id}:{match.group(0)}"))
    return hits


MOUSE_REQUIRED_SECTIONS = ("OVERALL_IMPRESSION", "FINDINGS_TABLE", "WHAT_WORKS_WELL", "TOP_RECOMMENDATIONS")


def validate_mouse_spec(root: Path | None = None) -> list[str]:
    """Validate that the Mouse L3 agent spec defines required output sections."""
    repo_root = root or ROOT
    mouse_spec = repo_root / "core" / "level-3-domain-controllers" / "mouse.md"
    findings: list[str] = []
    if not mouse_spec.is_file():
        findings.append("Mouse L3 spec missing: core/level-3-domain-controllers/mouse.md")
        return findings
    content = mouse_spec.read_text(encoding="utf-8")
    for section in MOUSE_REQUIRED_SECTIONS:
        if section not in content:
            findings.append(f"Mouse L3 spec missing required output section: {section}")
    return findings


def validate_governance_manifest(root: Path | None = None) -> list[str]:
    """Validate governance_manifest.json references existing files and covers all agents."""
    repo_root = root or ROOT
    gm_path = repo_root / "core" / "governance-knowledge" / "governance_manifest.json"
    findings: list[str] = []
    if not gm_path.is_file():
        findings.append("Missing core/governance-knowledge/governance_manifest.json")
        return findings
    try:
        gm = json.loads(gm_path.read_text(encoding="utf-8"))
    except Exception as exc:
        findings.append(f"Invalid JSON in governance_manifest.json: {exc}")
        return findings
    # Check manuals array has no duplicates
    manuals = gm.get("manuals", [])
    if len(manuals) != len(set(manuals)):
        findings.append(f"governance_manifest.json: duplicate entries in manuals: {[m for m in manuals if manuals.count(m) > 1]}")
    # Check all referenced manual files exist
    kg_dir = repo_root / "core" / "governance-knowledge"
    for manual in manuals:
        if not (kg_dir / manual).is_file():
            findings.append(f"governance_manifest.json: missing manual file: {manual}")
    for agent_bindings in gm.get("agent_bindings", {}).values():
        for manual in agent_bindings.get("manuals", []):
            if not (kg_dir / manual).is_file():
                findings.append(f"governance_manifest.json: agent_binding references missing manual: {manual}")
    return findings


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ARCHMATRIX structural, inventory, and security validator.")
    parser.add_argument("--root", type=Path, default=None, help="Override ARCHMATRIX repository root.")
    parser.add_argument("--baseline", type=Path, default=None, help="Optional JSON file with baselined structural findings.")
    parser.add_argument("--write-baseline", type=Path, default=None, help="Write current non-security structural findings to JSON.")
    args = parser.parse_args(argv)

    repo_root = args.root.resolve() if args.root else ROOT
    structural_findings: list[str] = []
    security_errors: list[str] = []

    try:
        json_count = validate_all_json_files(repo_root)
    except Exception as exc:
        json_count = 0
        structural_findings.append(f"JSON validation error: {exc}")

    p_sec, p_cnt, p_findings = collect_group_findings(
        repo_root / "plugins", "plugin", "_registry.json", "plugins", "total_plugins", repo_root
    )
    a_sec, a_cnt, a_findings = collect_group_findings(
        repo_root / "agents", "agent", "_registry.json", "agents", "total_agents", repo_root
    )
    structural_findings.extend(p_findings)
    structural_findings.extend(a_findings)

    inv_ok = True
    if (repo_root / "core").is_dir():
        inv_findings = validate_enforcement_inventory(repo_root)
        if inv_findings:
            inv_ok = False
            structural_findings.extend(inv_findings)

    gm_ok = True
    gm_findings = validate_governance_manifest(repo_root)
    if gm_findings:
        gm_ok = False
        structural_findings.extend(gm_findings)

    mouse_ok = True
    mouse_findings = validate_mouse_spec(repo_root)
    if mouse_findings:
        mouse_ok = False
        structural_findings.extend(mouse_findings)

    adapters_ok = True
    if (repo_root / "integrations" / "universal-adapters" / "SOURCE.md").is_file():
        import sync_adapters  # noqa: E402

        drifted = sync_adapters.check_adapters(repo_root)
        if drifted:
            adapters_ok = False
            structural_findings.append(
                f"Universal adapters out of sync with SOURCE.md: {', '.join(drifted)}"
            )

    neo_msg = ""
    if (repo_root / "core" / "level-0-security").is_dir():
        import neo_learning  # noqa: E402

        neo_ok, neo_errs = neo_learning.verify_knowledge(repo_root)
        if not neo_ok:
            security_errors.extend(f"[NEO KNOWLEDGE ERROR] {err}" for err in neo_errs)
        else:
            learned_count = sum(
                1 for s in neo_learning.load_knowledge(repo_root)["signatures"] if s.get("status") == "active"
            )
            neo_msg = f"[NEO + MORPHEUS] Neo knowledge verified ({learned_count} learned signatures, integrity OK)."

    secret_hits = scan_secrets(repo_root)
    for path, token in secret_hits:
        security_errors.append(f"[NEO CRITICAL] Potential secret in {path}: {token[:12]}...")

    if (repo_root / "integrations").is_dir():
        try:
            import neo_mcp_scanner  # noqa: E402

            for p_hit in neo_mcp_scanner.scan_catalog_poisoning(repo_root):
                security_errors.append(
                    f"[NEO CRITICAL] Catalog Unicode poisoning in {p_hit['file']}: {p_hit['signatureId']}"
                )
        except ImportError:
            pass

    if args.write_baseline:
        baseline_payload = {
            "schema_version": "1.0.0",
            "findings": sorted(set(structural_findings)),
        }
        args.write_baseline.write_text(
            json.dumps(baseline_payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        print(f"[BUGS] Baseline written ({len(baseline_payload['findings'])} structural findings).")

    baselined_set: set[str] = set()
    if args.baseline and args.baseline.is_file():
        bdata = json.loads(args.baseline.read_text(encoding="utf-8"))
        baselined_set = {str(x) for x in bdata.get("findings", [])}

    baselined_hits = [f for f in structural_findings if f in baselined_set]
    new_structural = [f for f in structural_findings if f not in baselined_set]

    print(
        f"[ARCHITECT & BUGS] Validated {json_count} JSON files | "
        f"{p_cnt} plugins in {p_sec} sections | {a_cnt} agents in {a_sec} sections (evolution enabled)."
    )
    if inv_ok and adapters_ok and gm_ok and mouse_ok:
        print("[ARCHITECT & BUGS] Enforcement inventory, adapter sync, governance_manifest, and Mouse spec verified.")
    if neo_msg:
        print(neo_msg)
    if not secret_hits:
        print("[NEO] Secret scan passed (0 matches).")

    for bf in baselined_hits:
        print(f"[BUGS WARN (baselined)] {bf}")
    for nf in new_structural:
        print(f"[BUGS ERROR] {nf}")
    for se in security_errors:
        print(se)

    if security_errors or new_structural:
        print("[ARCHMATRIX VERDICT] BLOCK")
        return 1
    if baselined_hits:
        print("[ARCHMATRIX VERDICT] WARN")
        return 0
    print("[ARCHMATRIX VERDICT] PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
