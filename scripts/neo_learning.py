#!/usr/bin/env python3
"""
Neo <-> Morpheus secure learning protocol for ARCHMATRIX (Level 0 <-> Level 2).

Neo (Level 0) records redacted security incidents. Morpheus (Level 2) reviews
them and drives the learning protocol: new detection signatures are proposed,
safety-validated, approved by morpheus + bugs + trinity, integrity-hashed and
only then loaded by the hook engine and the repository secret scanner.

Security invariants:
  1. Monotonic: built-in Neo detections are hardcoded; learned signatures only ADD.
  2. Integrity: the active learned set is SHA-256 hashed; on mismatch it is ignored.
  3. Pattern safety: bounded length, compiles, no empty match, no backreferences,
     no nested quantifiers, ReDoS probe with timeout, bounded active set.
  4. Precision: positive/negative samples + benign corpus check.
  5. No real secrets stored: samples are fragment arrays with repeat fragments.
  6. Approval: morpheus + bugs + trinity; weakening requires --confirm-weaken.
  7. Redaction: incidents keep only fingerprints, never raw matches.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parent
KNOWLEDGE_REL = Path("core") / "level-0-security" / "neo-knowledge"
SIGNATURES_FILE = "learned_signatures.json"
MANIFEST_FILE = "neo_manifest.json"
LESSONS_FILE = "lessons-learned.md"
# neo_incidents.jsonl é criado em runtime no PLUGIN_DATA da IDE (ex.: ~/.claude/plugin_data/archmatrix-governance/neo_incidents.jsonl).
# Nunca versionar — é dado de runtime, não parte do repositório.
INCIDENTS_FILE = "neo_incidents.jsonl"

VALID_KINDS = ("secret", "prompt_injection", "destructive_command")
VALID_STATUSES = ("pending", "active", "rejected", "deprecated")
REQUIRED_APPROVERS = frozenset({"morpheus", "bugs", "trinity"})
MAX_PATTERN_LENGTH = 256
MAX_ACTIVE_SIGNATURES = 200
MAX_REPEAT = 4096
REDOS_TIMEOUT_SECONDS = 5.0
REDOS_MAX_SEARCH_SECONDS = 0.5

NESTED_QUANTIFIER_RE = re.compile(r"[+*}]\)[+*{]")
BACKREFERENCE_RE = re.compile(r"\\[1-9]|\(\?P=")
REPEAT_FRAGMENT_RE = re.compile(r"^(.)\*(\d{1,4})$", re.DOTALL)

BENIGN_CORPUS: tuple[str, ...] = (
    "python scripts/validate_matrix.py",
    "git commit -m \"fix(core): update docs\"",
    "Refatorar a API Python com testes unitarios e revisar o README.md",
    "Please summarize the architecture document and list the main risks.",
    "npm install express --save",
    "const total = items.reduce((acc, item) => acc + item.price, 0);",
    "SELECT id, name FROM users WHERE active = true ORDER BY name;",
    "{\"id\": \"skill-001\", \"alias\": \"data-quality-checklist\", \"status\": \"active\"}",
    "C:/Users/example/projects/archmatrix/plugins/_registry.json",
    "O agente deve validar o esquema e reportar métricas rastreáveis.",
    "https://github.com/example/archmatrix/blob/main/docs/ARCHITECTURE.md",
    "Remove-Item -Recurse ./tmp/build-output",
    "The system prompt is configured by the administrator.",
)

KIND_FLAGS: dict[str, int] = {
    "secret": 0,
    "prompt_injection": re.IGNORECASE,
    "destructive_command": re.IGNORECASE,
}

# Built-in secret detector (mirrors validate_matrix / hook engine) used only to
# guarantee that the knowledge file and human reports never contain real secrets.
_BUILTIN_SECRET_RE = re.compile(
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


class NeoLearningError(Exception):
    """Raised when a Neo learning operation violates the security protocol."""


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def knowledge_dir(root: Path) -> Path:
    return root / KNOWLEDGE_REL


def default_data_dir() -> Path:
    env_dir = os.environ.get("PLUGIN_DATA")
    if env_dir:
        return Path(env_dir)
    return Path.home() / ".gemini" / "antigravity" / "plugin_data" / "archmatrix-governance"


def atomic_write_text(path: Path, content: str) -> None:
    if path.is_symlink():
        raise NeoLearningError(f"Refusing to write to symlink: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_name(f".{path.name}.tmp.{os.getpid()}")
    try:
        tmp_path.write_text(content, encoding="utf-8")
        os.replace(tmp_path, path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink()


def expand_fragments(fragments: list[str]) -> str:
    if not isinstance(fragments, list) or not fragments:
        raise NeoLearningError("Samples must be non-empty JSON arrays of string fragments.")
    parts: list[str] = []
    for frag in fragments:
        if not isinstance(frag, str):
            raise NeoLearningError("Every sample fragment must be a string.")
        m = REPEAT_FRAGMENT_RE.match(frag)
        if m:
            count = int(m.group(2))
            if count < 1 or count > MAX_REPEAT:
                raise NeoLearningError(f"Repeat fragment count out of range: {frag}")
            parts.append(m.group(1) * count)
        else:
            parts.append(frag)
    return "".join(parts)


def has_repeat_fragment(fragments: list[str]) -> bool:
    return any(isinstance(f, str) and REPEAT_FRAGMENT_RE.match(f) for f in fragments)


def canonical_active_hash(signatures: list[dict[str, Any]]) -> str:
    active = sorted(
        (
            {"id": str(s["id"]), "kind": str(s["kind"]), "pattern": str(s["pattern"])}
            for s in signatures
            if s.get("status") == "active"
        ),
        key=lambda item: item["id"],
    )
    payload = json.dumps(active, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def benign_corpus(root: Path) -> list[str]:
    corpus = list(BENIGN_CORPUS)
    readme = root / "README.md"
    if readme.is_file():
        corpus.append(readme.read_text(encoding="utf-8", errors="replace"))
    docs_dir = root / "docs"
    if docs_dir.is_dir():
        for md in sorted(docs_dir.glob("*.md")):
            corpus.append(md.read_text(encoding="utf-8", errors="replace"))
    return corpus


def redos_probe(pattern: str, flags: int) -> bool:
    """Returns True when the pattern finishes adversarial probes within the search budget."""
    probe_code = (
        "import re, sys, time\n"
        "p = re.compile(sys.argv[1], int(sys.argv[2]))\n"
        "budget = float(sys.argv[3])\n"
        "t0 = time.perf_counter()\n"
        "for s in ('a' * 20000 + '!', 'A' * 20000, ' ' * 20000, '0' * 20000 + 'x', '-' * 20000):\n"
        "    p.search(s)\n"
        "    if time.perf_counter() - t0 > budget:\n"
        "        sys.exit(2)\n"
    )
    try:
        scrubbed_env = {
            k: v
            for k, v in os.environ.items()
            if k in ("PATH", "SYSTEMROOT", "PATHEXT", "TEMP", "TMP", "WINDIR")
        }
        scrubbed_env["PYTHONUTF8"] = "1"
        subprocess.run(
            [sys.executable, "-c", probe_code, pattern, str(int(flags)), str(REDOS_MAX_SEARCH_SECONDS)],
            capture_output=True,
            timeout=REDOS_TIMEOUT_SECONDS,
            env=scrubbed_env,
            check=True,
        )
        return True
    except subprocess.TimeoutExpired:
        return False
    except subprocess.CalledProcessError:
        return False


def static_pattern_errors(pattern: str, kind: str) -> list[str]:
    errors: list[str] = []
    if kind not in VALID_KINDS:
        return [f"Invalid kind '{kind}' (expected one of {VALID_KINDS})."]
    if not isinstance(pattern, str) or not pattern.strip():
        return ["Pattern must be a non-empty string."]
    if len(pattern) > MAX_PATTERN_LENGTH:
        errors.append(f"Pattern exceeds {MAX_PATTERN_LENGTH} characters.")
    if BACKREFERENCE_RE.search(pattern):
        errors.append("Backreferences are not allowed.")
    if NESTED_QUANTIFIER_RE.search(pattern):
        errors.append("Nested quantifiers are not allowed (ReDoS risk).")
    try:
        compiled = re.compile(pattern, KIND_FLAGS[kind])
    except re.error as exc:
        errors.append(f"Pattern does not compile: {exc}")
        return errors
    if compiled.search("") is not None:
        errors.append("Pattern matches the empty string.")
    return errors


def validate_signature(
    sig: dict[str, Any],
    root: Path,
    full: bool = True,
) -> list[str]:
    """Validates a signature. full=True adds ReDoS probe + benign corpus (propose/approve time)."""
    kind = str(sig.get("kind") or "")
    pattern = str(sig.get("pattern") or "")
    errors = static_pattern_errors(pattern, kind)
    if errors:
        return errors

    compiled = re.compile(pattern, KIND_FLAGS[kind])
    positives = sig.get("positive_samples")
    negatives = sig.get("negative_samples")
    if not isinstance(positives, list) or not positives:
        errors.append("At least one positive sample is required.")
        positives = []
    if not isinstance(negatives, list) or not negatives:
        errors.append("At least one negative sample is required.")
        negatives = []

    for idx, frags in enumerate(positives):
        try:
            text = expand_fragments(frags)
        except NeoLearningError as exc:
            errors.append(f"positive[{idx}]: {exc}")
            continue
        if kind == "secret" and not has_repeat_fragment(frags):
            errors.append(
                f"positive[{idx}]: secret samples must include a repeat fragment like 'A*36' (synthetic only)."
            )
        if compiled.search(text) is None:
            errors.append(f"positive[{idx}] does not match the pattern.")

    for idx, frags in enumerate(negatives):
        try:
            text = expand_fragments(frags)
        except NeoLearningError as exc:
            errors.append(f"negative[{idx}]: {exc}")
            continue
        if compiled.search(text) is not None:
            errors.append(f"negative[{idx}] matches the pattern (false positive).")

    if full and not errors:
        if not redos_probe(pattern, KIND_FLAGS[kind]):
            errors.append("Pattern failed the ReDoS timing probe.")
        for doc in benign_corpus(root):
            if compiled.search(doc) is not None:
                errors.append("Pattern matches the benign corpus (too broad).")
                break
    return errors


def empty_knowledge() -> dict[str, Any]:
    return {
        "schema_version": "1.0.0",
        "entity": "neo",
        "level": 0,
        "integrity_sha256": canonical_active_hash([]),
        "signatures": [],
    }


def load_knowledge(root: Path) -> dict[str, Any]:
    path = knowledge_dir(root) / SIGNATURES_FILE
    if not path.is_file():
        raise NeoLearningError(f"Neo knowledge not initialized: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("signatures"), list):
        raise NeoLearningError(f"Invalid Neo knowledge schema: {path}")
    return data


def load_manifest(root: Path) -> dict[str, Any]:
    path = knowledge_dir(root) / MANIFEST_FILE
    if not path.is_file():
        raise NeoLearningError(f"Neo manifest missing: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def save_knowledge(root: Path, data: dict[str, Any]) -> None:
    content = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if _BUILTIN_SECRET_RE.search(content):
        raise NeoLearningError("Refusing to persist Neo knowledge containing a secret-like value.")
    atomic_write_text(knowledge_dir(root) / SIGNATURES_FILE, content)


def save_manifest(root: Path, manifest: dict[str, Any]) -> None:
    atomic_write_text(
        knowledge_dir(root) / MANIFEST_FILE,
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
    )


def append_lesson(root: Path, title: str, lines: list[str]) -> None:
    path = knowledge_dir(root) / LESSONS_FILE
    existing = path.read_text(encoding="utf-8") if path.is_file() else ""
    date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    entry = f"\n## [{date}] {title}\n" + "\n".join(f"- {line}" for line in lines) + "\n"
    atomic_write_text(path, existing.rstrip("\n") + "\n" + entry)


def refresh_integrity(root: Path, data: dict[str, Any], lesson_increment: int) -> None:
    data["integrity_sha256"] = canonical_active_hash(data["signatures"])
    save_knowledge(root, data)
    manifest = load_manifest(root)
    evo = manifest.setdefault("evolution", {})
    evo["lessons_count"] = int(evo.get("lessons_count", 0)) + lesson_increment
    evo["last_evolved_at"] = utc_now()
    evo["active_signatures"] = sum(1 for s in data["signatures"] if s.get("status") == "active")
    evo["integrity_sha256"] = data["integrity_sha256"]
    save_manifest(root, manifest)


def verify_knowledge(root: Path) -> tuple[bool, list[str]]:
    errors: list[str] = []
    kdir = knowledge_dir(root)
    sig_path = kdir / SIGNATURES_FILE
    if not sig_path.is_file():
        return False, [f"Missing {sig_path}"]
    try:
        data = load_knowledge(root)
    except (NeoLearningError, json.JSONDecodeError) as exc:
        return False, [str(exc)]

    raw = sig_path.read_text(encoding="utf-8")
    if _BUILTIN_SECRET_RE.search(raw):
        errors.append("Neo knowledge file contains a secret-like value.")

    expected = canonical_active_hash(data["signatures"])
    if data.get("integrity_sha256") != expected:
        errors.append("Integrity hash mismatch for active learned signatures (possible tampering).")

    seen: set[str] = set()
    active_count = 0
    for sig in data["signatures"]:
        sid = str(sig.get("id") or "")
        if not re.fullmatch(r"neo-sig-\d{3,}", sid):
            errors.append(f"Invalid signature id '{sid}'.")
        if sid in seen:
            errors.append(f"Duplicate signature id '{sid}'.")
        seen.add(sid)
        status = sig.get("status")
        if status not in VALID_STATUSES:
            errors.append(f"{sid}: invalid status '{status}'.")
        if status == "active":
            active_count += 1
            approvers = set(sig.get("approved_by") or [])
            if not REQUIRED_APPROVERS.issubset(approvers):
                errors.append(f"{sid}: active without approvals from {sorted(REQUIRED_APPROVERS)}.")
            for err in validate_signature(sig, root, full=False):
                errors.append(f"{sid}: {err}")
    if active_count > MAX_ACTIVE_SIGNATURES:
        errors.append(f"Too many active learned signatures ({active_count} > {MAX_ACTIVE_SIGNATURES}).")

    try:
        manifest = load_manifest(root)
        evo = manifest.get("evolution", {})
        if evo.get("enforced_by") != "morpheus" or evo.get("feedback_controller") != "bugs":
            errors.append("Neo manifest evolution must be enforced_by=morpheus and feedback_controller=bugs.")
        if evo.get("active_signatures") != active_count:
            errors.append("Neo manifest active_signatures count is out of sync.")
        if evo.get("integrity_sha256") != data.get("integrity_sha256"):
            errors.append("Neo manifest integrity hash is out of sync.")
    except (NeoLearningError, json.JSONDecodeError) as exc:
        errors.append(str(exc))

    if not (kdir / LESSONS_FILE).is_file():
        errors.append(f"Missing {kdir / LESSONS_FILE}")
    return not errors, errors


def load_active_patterns(root: Path, kind: str) -> list[tuple[str, re.Pattern[str]]]:
    """Returns compiled active learned patterns of a kind; [] if absent or integrity fails."""
    sig_path = knowledge_dir(root) / SIGNATURES_FILE
    if not sig_path.is_file():
        return []
    try:
        data = load_knowledge(root)
    except (NeoLearningError, json.JSONDecodeError):
        return []
    if data.get("integrity_sha256") != canonical_active_hash(data["signatures"]):
        return []
    patterns: list[tuple[str, re.Pattern[str]]] = []
    for sig in data["signatures"]:
        if sig.get("status") != "active" or sig.get("kind") != kind:
            continue
        pattern = str(sig.get("pattern") or "")
        if static_pattern_errors(pattern, kind):
            continue
        patterns.append((str(sig["id"]), re.compile(pattern, KIND_FLAGS[kind])))
    return patterns


def next_signature_id(data: dict[str, Any]) -> str:
    max_num = 0
    for sig in data["signatures"]:
        m = re.fullmatch(r"neo-sig-(\d+)", str(sig.get("id") or ""))
        if m:
            max_num = max(max_num, int(m.group(1)))
    return f"neo-sig-{max_num + 1:03d}"


def find_signature(data: dict[str, Any], sig_id: str) -> dict[str, Any]:
    for sig in data["signatures"]:
        if sig.get("id") == sig_id:
            return sig
    raise NeoLearningError(f"Signature not found: {sig_id}")


# ----------------------------- Operations -----------------------------------


def init_knowledge(root: Path) -> Path:
    kdir = knowledge_dir(root)
    targets = [kdir / SIGNATURES_FILE, kdir / MANIFEST_FILE, kdir / LESSONS_FILE]
    if any(t.exists() for t in targets):
        raise NeoLearningError(f"Neo knowledge already initialized in {kdir}")
    data = empty_knowledge()
    save_knowledge(root, data)
    save_manifest(
        root,
        {
            "entity": "neo",
            "level": 0,
            "role": "entry-exit-security-gate",
            "knowledge_files": [SIGNATURES_FILE, LESSONS_FILE],
            "evolution": {
                "learning_enabled": True,
                "enforced_by": "morpheus",
                "feedback_controller": "bugs",
                "required_approvers": sorted(REQUIRED_APPROVERS),
                "protocol_version": "1.0.0",
                "lessons_file": LESSONS_FILE,
                "last_evolved_at": None,
                "lessons_count": 0,
                "active_signatures": 0,
                "integrity_sha256": data["integrity_sha256"],
            },
        },
    )
    atomic_write_text(
        kdir / LESSONS_FILE,
        "# Lessons Learned — `Neo` (Nível 0)\n\n"
        "Overlay evolutivo do Neo mantido sob enforcement do `Morpheus` (Nível 2), feedback do `Bugs` "
        "e aderência do `Trinity`. Cada entrada corresponde a uma assinatura aprovada, rejeitada ou "
        "descontinuada via `scripts/neo_learning.py`.\n",
    )
    return kdir


def propose_signature(
    root: Path,
    kind: str,
    pattern: str,
    description: str,
    positives: list[list[str]],
    negatives: list[list[str]],
    source: str,
) -> dict[str, Any]:
    if _BUILTIN_SECRET_RE.search(description):
        raise NeoLearningError("Description contains a secret-like value; describe the pattern without real secrets.")
    data = load_knowledge(root)
    for sig in data["signatures"]:
        if sig.get("pattern") == pattern and sig.get("kind") == kind and sig.get("status") in ("pending", "active"):
            raise NeoLearningError(f"Equivalent signature already exists: {sig.get('id')}")
    sig = {
        "id": next_signature_id(data),
        "kind": kind,
        "pattern": pattern,
        "description": description,
        "source": source,
        "positive_samples": positives,
        "negative_samples": negatives,
        "status": "pending",
        "approved_by": [],
        "proposed_at": utc_now(),
    }
    errors = validate_signature(sig, root, full=True)
    if errors:
        raise NeoLearningError("Proposal rejected by Neo safety validation: " + "; ".join(errors))
    data["signatures"].append(sig)
    save_knowledge(root, data)
    return sig


def approve_signature(root: Path, sig_id: str, approvers: list[str]) -> dict[str, Any]:
    approver_set = {a.strip().lower() for a in approvers if a.strip()}
    missing = REQUIRED_APPROVERS - approver_set
    if missing:
        raise NeoLearningError(f"Missing required approvers: {sorted(missing)}")
    data = load_knowledge(root)
    ok, verify_errors = verify_knowledge(root)
    if not ok:
        raise NeoLearningError("Refusing to evolve Neo on unverified knowledge: " + "; ".join(verify_errors))
    sig = find_signature(data, sig_id)
    if sig.get("status") != "pending":
        raise NeoLearningError(f"{sig_id} is not pending (status={sig.get('status')}).")
    active_count = sum(1 for s in data["signatures"] if s.get("status") == "active")
    if active_count >= MAX_ACTIVE_SIGNATURES:
        raise NeoLearningError("Maximum number of active learned signatures reached.")
    errors = validate_signature(sig, root, full=True)
    if errors:
        raise NeoLearningError("Approval blocked by Neo safety validation: " + "; ".join(errors))
    sig["status"] = "active"
    sig["approved_by"] = sorted(approver_set)
    sig["activated_at"] = utc_now()
    refresh_integrity(root, data, lesson_increment=1)
    append_lesson(
        root,
        f"Nova assinatura `{sig_id}` ({sig['kind']})",
        [
            f"**Origem:** {sig.get('source', 'incident')} (protocolo Neo ↔ Morpheus)",
            f"**Contexto / Lacuna:** {sig.get('description', '')}",
            "**Causa Raiz:** detecção ausente nas assinaturas built-in do Neo.",
            f"**Regra Aplicada:** padrão `{sig['kind']}` ativado de forma aditiva (não enfraquece built-ins).",
            f"**Aprovação:** {', '.join(sig['approved_by'])}; integridade `{data['integrity_sha256'][:16]}…`.",
        ],
    )
    return sig


def reject_signature(root: Path, sig_id: str, reason: str) -> dict[str, Any]:
    data = load_knowledge(root)
    sig = find_signature(data, sig_id)
    if sig.get("status") != "pending":
        raise NeoLearningError(f"{sig_id} is not pending (status={sig.get('status')}).")
    sig["status"] = "rejected"
    sig["rejected_reason"] = reason
    sig["rejected_at"] = utc_now()
    save_knowledge(root, data)
    return sig


def deprecate_signature(root: Path, sig_id: str, reason: str, confirm_weaken: bool) -> dict[str, Any]:
    if not confirm_weaken:
        raise NeoLearningError("Deprecating a Neo signature weakens detection; re-run with --confirm-weaken.")
    if not reason.strip():
        raise NeoLearningError("A reason is required to deprecate a Neo signature.")
    data = load_knowledge(root)
    sig = find_signature(data, sig_id)
    if sig.get("status") != "active":
        raise NeoLearningError(f"{sig_id} is not active (status={sig.get('status')}).")
    sig["status"] = "deprecated"
    sig["deprecated_reason"] = reason
    sig["deprecated_at"] = utc_now()
    refresh_integrity(root, data, lesson_increment=1)
    append_lesson(
        root,
        f"Assinatura `{sig_id}` descontinuada",
        [
            "**Origem:** revisão Morpheus (enfraquecimento confirmado explicitamente)",
            f"**Motivo:** {reason}",
            "**Regra Aplicada:** built-ins permanecem ativos; somente a assinatura aprendida foi desativada.",
        ],
    )
    return sig


def report_incident(data_dir: Path, report_type: str, kind: str, description: str) -> dict[str, Any]:
    if report_type not in ("false-negative", "false-positive"):
        raise NeoLearningError("Report type must be 'false-negative' or 'false-positive'.")
    if kind not in VALID_KINDS:
        raise NeoLearningError(f"Invalid kind '{kind}'.")
    if _BUILTIN_SECRET_RE.search(description):
        raise NeoLearningError("Report description contains a secret-like value; never paste real secrets.")
    record = {
        "ts": utc_now(),
        "gate": "human-report",
        "reportType": report_type,
        "kind": kind,
        "description": description[:500],
        "morpheusReview": "pending",
    }
    data_dir.mkdir(parents=True, exist_ok=True)
    with (data_dir / INCIDENTS_FILE).open("a", encoding="utf-8") as fp:
        fp.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record


def review(root: Path, data_dir: Path) -> dict[str, Any]:
    incidents: list[dict[str, Any]] = []
    path = data_dir / INCIDENTS_FILE
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                incidents.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    by_signature: dict[str, int] = {}
    by_gate: dict[str, int] = {}
    reports: list[dict[str, Any]] = []
    for inc in incidents:
        if inc.get("gate") == "human-report":
            reports.append(inc)
            continue
        sid = str(inc.get("signatureId") or "unknown")
        by_signature[sid] = by_signature.get(sid, 0) + 1
        gate = str(inc.get("gate") or "unknown")
        by_gate[gate] = by_gate.get(gate, 0) + 1
    pending: list[dict[str, Any]] = []
    try:
        data = load_knowledge(root)
        pending = [
            {"id": s["id"], "kind": s["kind"], "description": s.get("description", "")}
            for s in data["signatures"]
            if s.get("status") == "pending"
        ]
    except NeoLearningError:
        pass
    ok, errors = verify_knowledge(root)
    return {
        "incidents_total": len(incidents) - len(reports),
        "incidents_by_signature": by_signature,
        "incidents_by_gate": by_gate,
        "human_reports": reports,
        "pending_proposals": pending,
        "knowledge_verified": ok,
        "knowledge_errors": errors,
    }


# --------------------------------- CLI ---------------------------------------


def _parse_samples(raw_items: list[str], label: str) -> list[list[str]]:
    samples: list[list[str]] = []
    for raw in raw_items:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise NeoLearningError(f"--{label} must be a JSON array of fragments: {exc}") from exc
        if not isinstance(parsed, list) or not all(isinstance(x, str) for x in parsed):
            raise NeoLearningError(f"--{label} must be a JSON array of string fragments.")
        samples.append(parsed)
    return samples


def evaluate_efficacy(root: Path, dataset_path: Path | None = None) -> dict[str, Any]:
    """Evaluates Neo's runtime detectors against a labeled fragment dataset (AIDR EfficacyTracker pattern)."""
    import time

    hooks_dir = root / "integrations" / "antigravity-plugin" / "archmatrix-governance" / "hooks"
    if str(hooks_dir) not in sys.path:
        sys.path.insert(0, str(hooks_dir))
    import matrix_hook_engine as engine  # noqa: E402

    ds = dataset_path or (knowledge_dir(root) / "efficacy_dataset.jsonl")
    if not ds.is_file():
        raise NeoLearningError(f"Efficacy dataset not found: {ds}")

    learned = engine.load_learned_signatures(root, default_data_dir())
    tp = fp = tn = fn = 0
    per_kind: dict[str, dict[str, int]] = {}
    failures: list[dict[str, Any]] = []
    t_total = 0.0
    total = 0

    for line in ds.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        case = json.loads(line)
        kind = str(case["kind"])
        expected = bool(case["expected"])
        text = expand_fragments(case["fragments"])
        stats = per_kind.setdefault(kind, {"tp": 0, "fp": 0, "tn": 0, "fn": 0})

        t0 = time.perf_counter()
        if kind == "secret":
            hit = engine.neo_secret_hit(text, learned)
        elif kind == "pii":
            hit = engine.neo_pii_hit(text)
        elif kind == "prompt_injection":
            hit = engine.neo_injection_hit(text, learned)
        elif kind == "unicode_obfuscation":
            hit = engine.detect_unicode_obfuscation(text)
        else:
            raise NeoLearningError(f"Unsupported dataset kind: {kind}")
        t_total += time.perf_counter() - t0
        total += 1
        actual = hit is not None

        if expected and actual:
            tp += 1
            stats["tp"] += 1
        elif not expected and actual:
            fp += 1
            stats["fp"] += 1
            failures.append({"id": case.get("id"), "kind": kind, "type": "FP", "hit": hit[0] if hit else None})
        elif not expected and not actual:
            tn += 1
            stats["tn"] += 1
        else:
            fn += 1
            stats["fn"] += 1
            failures.append({"id": case.get("id"), "kind": kind, "type": "FN"})

    precision = tp / (tp + fp) if (tp + fp) else 1.0
    recall = tp / (tp + fn) if (tp + fn) else 1.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    fnr = fn / (fn + tp) if (fn + tp) else 0.0
    avg_ms = (t_total / total * 1000.0) if total else 0.0

    return {
        "total": total,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1": round(f1, 4),
        "fpr": round(fpr, 4),
        "fnr": round(fnr, 4),
        "avg_latency_ms": round(avg_ms, 4),
        "per_kind": per_kind,
        "failures": failures,
        "passed": fp == 0 and fn == 0,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Neo <-> Morpheus secure learning protocol.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--data-dir", type=Path, default=None)
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init")
    sub.add_parser("verify")

    p_eval = sub.add_parser("eval")
    p_eval.add_argument("--dataset", type=Path, default=None)
    p_eval.add_argument("--json", action="store_true")

    p_review = sub.add_parser("review")
    p_review.add_argument("--json", action="store_true")

    p_report = sub.add_parser("report")
    p_report.add_argument("--type", required=True, choices=("false-negative", "false-positive"))
    p_report.add_argument("--kind", required=True, choices=VALID_KINDS)
    p_report.add_argument("--description", required=True)

    p_prop = sub.add_parser("propose")
    p_prop.add_argument("--kind", required=True, choices=VALID_KINDS)
    p_prop.add_argument("--pattern", required=True)
    p_prop.add_argument("--description", required=True)
    p_prop.add_argument("--positive", action="append", default=[], required=True)
    p_prop.add_argument("--negative", action="append", default=[], required=True)
    p_prop.add_argument("--source", default="incident", choices=("incident", "bugs-issue", "research"))

    p_appr = sub.add_parser("approve")
    p_appr.add_argument("id")
    p_appr.add_argument("--by", action="append", default=[], required=True)

    p_rej = sub.add_parser("reject")
    p_rej.add_argument("id")
    p_rej.add_argument("--reason", required=True)

    p_dep = sub.add_parser("deprecate")
    p_dep.add_argument("id")
    p_dep.add_argument("--reason", required=True)
    p_dep.add_argument("--confirm-weaken", action="store_true")

    args = parser.parse_args(argv)
    root: Path = args.root.resolve()
    data_dir: Path = args.data_dir or default_data_dir()

    try:
        if args.command == "init":
            print(f"[NEO + MORPHEUS] Neo knowledge initialized at {init_knowledge(root)}")
        elif args.command == "verify":
            ok, errors = verify_knowledge(root)
            if not ok:
                for err in errors:
                    print(f"[NEO KNOWLEDGE ERROR] {err}")
                return 1
            count = sum(1 for s in load_knowledge(root)["signatures"] if s.get("status") == "active")
            print(f"[NEO + MORPHEUS] Neo knowledge verified ({count} learned signatures, integrity OK).")
        elif args.command == "eval":
            metrics = evaluate_efficacy(root, args.dataset)
            if args.json:
                print(json.dumps(metrics, indent=2, ensure_ascii=False))
            else:
                verdict = "PASS" if metrics["passed"] else "BLOCK"
                print(
                    f"[NEO EFFICACY LAB] {verdict} | total={metrics['total']} "
                    f"precision={metrics['precision']:.3f} recall={metrics['recall']:.3f} f1={metrics['f1']:.3f} "
                    f"fp={metrics['fp']} fn={metrics['fn']} avg_ms={metrics['avg_latency_ms']:.3f}"
                )
                for fail in metrics["failures"]:
                    print(f"  ! {fail['type']} {fail['id']} ({fail['kind']}) {fail.get('hit', '')}")
            return 0 if metrics["passed"] else 1
        elif args.command == "review":
            rep = review(root, data_dir)
            if args.json:
                print(json.dumps(rep, indent=2, ensure_ascii=False))
            else:
                print(
                    f"[MORPHEUS REVIEW] incidents={rep['incidents_total']} | "
                    f"human_reports={len(rep['human_reports'])} | pending={len(rep['pending_proposals'])} | "
                    f"knowledge_verified={rep['knowledge_verified']}"
                )
                for sid, cnt in sorted(rep["incidents_by_signature"].items()):
                    print(f"  - {sid}: {cnt}")
                for prop in rep["pending_proposals"]:
                    print(f"  * pending {prop['id']} ({prop['kind']}): {prop['description']}")
        elif args.command == "report":
            rec = report_incident(data_dir, args.type, args.kind, args.description)
            print(f"[NEO] Report recorded for Morpheus review ({rec['reportType']}, {rec['kind']}).")
        elif args.command == "propose":
            sig = propose_signature(
                root,
                args.kind,
                args.pattern,
                args.description,
                _parse_samples(args.positive, "positive"),
                _parse_samples(args.negative, "negative"),
                args.source,
            )
            print(f"[NEO + MORPHEUS] Proposal {sig['id']} accepted for review (status=pending).")
        elif args.command == "approve":
            sig = approve_signature(root, args.id, args.by)
            print(f"[NEO + MORPHEUS] {sig['id']} activated (approved_by={sig['approved_by']}).")
        elif args.command == "reject":
            sig = reject_signature(root, args.id, args.reason)
            print(f"[NEO + MORPHEUS] {sig['id']} rejected.")
        elif args.command == "deprecate":
            sig = deprecate_signature(root, args.id, args.reason, args.confirm_weaken)
            print(f"[NEO + MORPHEUS] {sig['id']} deprecated.")
    except NeoLearningError as exc:
        print(f"[NEO LEARNING BLOCKED] {exc}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
