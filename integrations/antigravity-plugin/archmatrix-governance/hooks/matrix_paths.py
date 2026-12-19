"""Matrix path resolution and registry layer.

Razao: centralizar a logica de descoberta de raiz do repositorio, validacao git e resolucao de caminhos para evitar duplicacao entre handlers.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import unicodedata
from pathlib import Path
from typing import Any
from urllib.parse import unquote

try:
    from .neo_detectors import read_json_safe
except ImportError:
    from neo_detectors import read_json_safe


WRITE_EDIT_TOOLS = {
    "write_file",
    "edit_file",
    "write_to_file",
    "replace_file_content",
    "multi_replace_file_content",
    "create_file",
    "apply_patch",
    "write",
    "edit",
    "multiedit",
}
WRITE_EDIT_NAME_HINTS = (
    "write",
    "edit",
    "create_file",
    "apply_patch",
    "patch",
    "replace",
    "save",
    "append",
    "update_file",
    "delete_file",
    "remove_file",
    "notebook",
)
SHELL_TOOLS = {
    "run_command",
    "run_shell_command",
    "run_in_terminal",
    "bash",
    "shell",
    "exec",
    "terminal",
    "powershell",
    "cmd",
}

CONTROLLER_GUIDELINES = {
    "niobe": "Exija rigor analítico, captura na fonte, rastreabilidade de dados/SQL, contratos (T&M c/ NTE, PCO->CO) e prevenção de pleitos.",
    "cypher": "Garanta código modular, tipagem estrita, disciplina Ponytail (menor mudança completa, zero bloat), Scrum 2020/híbrido, arquitetura SOA/ESB/BPMS, regras versionadas, testes pré-produção e feedback técnico ao Twins sobre modelos externos de código.",
    "merovingian": "Preserve coerência estética com padrão Unslop (quiet chrome, direção autoral) e fluxo iterativo sem burocracia excessiva, bloqueando scope creep fora dos critérios de aceitação.",
    "brown": "Exija verificação factual, neutralidade em temas polêmicos, gestão de stakeholders (4 fluxos) e bloqueio de scope creep.",
    "jones": "Exija precisão numérica, premissas explícitas, EVM (CPI/SPI), VE/TVD, reservas sigilosas e integridade histórica de custos.",
    "jackson": "Exija rigor metodológico iterativo, Três Pontos/Monte Carlo/causa-raiz, fontes primárias e transparência radical em desvios.",
    "johnson": "Exija BPM CBOK ponta a ponta (AS-IS->TO-BE, outside-in), dono do processo, mínimos handoffs, fórmula, linha de base, meta e PDCA.",
    "thompson": "Exija unidades explícitas, interfaces Hard/ICAT/ICD, PDRI, VE/TVD, PCO->CO e aderência normativa em 3D, CAD, BIM e engenharias.",
}

DESTRUCTIVE_PLUGIN_RE = re.compile(
    r"(?:\b(?:rm|del|erase|rmdir|remove-item|ri|rd|unlink)\b|shutil\.rmtree|os\.remove).*(\.gemini[\\/]+config[\\/]+plugins)",
    re.IGNORECASE,
)
SCOPED_PKG_RE = re.compile(r"@[A-Za-z0-9._-]+/[A-Za-z0-9._-]+")
CORE_SHELL_WRITE_RE = re.compile(
    r"(?:^|[\s\"'=(,;/\\])core(?:[\\/]|(?=$|[\s\"'`;|&)]))",
    re.IGNORECASE,
)


def _shell_cmd_references_core(cmd: str) -> bool:
    """Return True if a shell command references a `core` path segment (ignoring @scope/core packages)."""
    cleaned = SCOPED_PKG_RE.sub("", cmd)
    return bool(CORE_SHELL_WRITE_RE.search(cleaned))

_DANGEROUS_SYSTEM_RE = re.compile(
    r'(?:'
    r'\brm\s+-[a-zA-Z]*r[a-zA-Z]*f[a-zA-Z]*\s+(/\s*$|/\S|[*])'
    r'|\bformat\b\s+(?:/Q|/FS|[A-Z]:|/S)'
    r'|\bdiskpart\b'
    r'|\bRemove-Item\b.*\b-Recurse\b.*\b-Force\b'
    r'|\bdel\s+/[a-zA-Z]*f[a-zA-Z]*s[a-zA-Z]*q[a-zA-Z]*\s'
    r'\|\s*(?:ba)?sh\b'
    r'|\b(?:curl|wget)\b.*\|'
    r'(?:&&|;)\s*(?:rm\s+-|format\s|diskpart\b|Remove-Item\b|del\s+/|sh\b|bash\b)'
    r')',
    re.IGNORECASE,
)


def _is_dangerous_system_cmd(cmd: str) -> bool:
    """Return True if the command targets dangerous system-level operations."""
    return bool(_DANGEROUS_SYSTEM_RE.search(cmd))




NEO_EVOLUTION_CMD_RE = re.compile(r"neo_learning\.py\s+(?:approve|deprecate)\b", re.IGNORECASE)
L4_ENTITY_PATH_RE = re.compile(
    r"(?:^|[\\/])(?:\.agents|\.agent|_agents|_agent)[\\/](?:skills|agents)[\\/]"
    r"|(?:^|[\\/])(?:plugins|agents)[\\/][^\\/]+[\\/](?:skill|agent)-[^\\/]+",
    re.IGNORECASE,
)
L4_SHELL_DELETE_RE = re.compile(
    r"(?:\b(?:rm|del|erase|rmdir|remove-item|ri|rd|unlink)\b|shutil\.rmtree|os\.remove).*"
    r"(?:(?:\.agents|\.agent|_agents|_agent)[\\/](?:skills|agents)|(?:plugins|agents)[\\/][^\\/\s]+[\\/](?:skill|agent)-)",
    re.IGNORECASE,
)
L4_LIFECYCLE_TOOLS = {"write_file", "write_to_file", "create_file", "write", "delete_file", "remove_file"}



TRIAGE_STOPWORDS = {
    "de", "da", "do", "das", "dos", "para", "com", "sem", "em", "no", "na", "nos", "nas",
    "um", "uma", "uns", "umas", "este", "esta", "esse", "essa", "que", "por", "como",
    "ao", "aos", "as", "os", "ou", "se", "the", "and", "for", "with", "this", "that",
    "from", "into", "your", "are", "was", "all", "any", "revise", "crie", "fazer",
    "usar", "modelo", "sobre", "aqui",
}
_LEARNED_CACHE: dict[tuple[str, int, int], dict[str, list[tuple[str, re.Pattern[str]]]]] = {}
_REGISTRY_CACHE: dict[tuple[str, int, int], dict[str, Any]] = {}


def is_write_edit_tool(tool_name: str) -> bool:
    low = tool_name.strip().lower()
    if low in WRITE_EDIT_TOOLS:
        return True
    return any(hint in low for hint in WRITE_EDIT_NAME_HINTS)


def is_shell_tool(tool_name: str) -> bool:
    return tool_name.strip().lower() in SHELL_TOOLS



def write_json_safe(path: Path, data: Any) -> None:
    tmp_path = path.with_suffix(f".tmp.{os.getpid()}")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp_path, path)
    except Exception:
        try:
            if tmp_path.exists():
                tmp_path.unlink()
        except Exception:
            pass



def _validate_git_root(candidate_path: Path) -> bool:
    """Validate that candidate_path is a git repository root.

    Runs ``git rev-parse --show-toplevel`` inside the candidate directory
    and compares the result (case-insensitive on Windows).  Returns True
    only when the candidate is the actual git top-level directory.
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=str(candidate_path),
            capture_output=True,
            text=True,
            timeout=5,
        )
        if result.returncode != 0:
            return False
        actual_root = Path(result.stdout.strip())
        # Case-insensitive comparison for Windows
        return actual_root.resolve() == candidate_path.resolve()
    except Exception:
        return False


def resolve_matrix_root(payload: dict[str, Any]) -> Path | None:
    for env_key in ("ARCHMATRIX_ROOT", "MATRIX_ROOT"):
        val = os.environ.get(env_key, "").strip()
        if val:
            p = Path(val)
            if (p / "plugins" / "_registry.json").is_file() and _validate_git_root(p):
                return p

    cfg_path = Path(
        os.environ.get("ARCHMATRIX_CONFIG_PATH")
        or str(Path.home() / ".archmatrix" / "config.json")
    )
    cfg = read_json_safe(cfg_path, {})
    if isinstance(cfg, dict) and isinstance(cfg.get("archmatrix_root"), str):
        p = Path(cfg["archmatrix_root"])
        if (p / "plugins" / "_registry.json").is_file() and _validate_git_root(p):
            return p

    candidates: list[str] = []
    if isinstance(payload.get("cwd"), str):
        candidates.append(payload["cwd"])
    if isinstance(payload.get("workspacePaths"), list):
        candidates.extend(str(w) for w in payload["workspacePaths"] if w)
    for raw in candidates:
        p = Path(raw)
        if (p / "plugins" / "_registry.json").is_file() and _validate_git_root(p):
            return p

    # Fallback when running from integrations/antigravity-plugin/archmatrix-governance/hooks/
    rel_root = Path(__file__).resolve().parents[4]
    if (rel_root / "plugins" / "_registry.json").is_file() and _validate_git_root(rel_root):
        return rel_root
    return None


def get_plugin_data_dir() -> Path:
    env_dir = os.environ.get("PLUGIN_DATA")
    if env_dir:
        base = Path(env_dir)
    else:
        base = Path.home() / ".gemini" / "antigravity" / "plugin_data" / "archmatrix-governance"
    base.mkdir(parents=True, exist_ok=True)
    return base


def norm_path_posix(raw: str) -> str:
    return raw.replace("\\", "/").lower()


def resolve_candidate_path(path_str: str, matrix_root: Path | None, cwd: str | None = None) -> Path:
    p = Path(path_str).expanduser()
    if not p.is_absolute():
        base = Path(cwd) if cwd and cwd.strip() else (matrix_root if matrix_root else Path.cwd())
        p = base / p
    return p.resolve(strict=False)


def is_in_matrix_core(path_str: str, matrix_root: Path | None, cwd: str | None = None) -> bool:
    if matrix_root is None:
        return False
    target = resolve_candidate_path(path_str, matrix_root, cwd)
    core_dir = (matrix_root / "core").resolve(strict=False)
    return target == core_dir or target.is_relative_to(core_dir)


def is_orphan_matrix_entity_path(path_str: str, matrix_root: Path | None, cwd: str | None = None) -> bool:
    if matrix_root is None:
        return False
    target = resolve_candidate_path(path_str, matrix_root, cwd)
    for folder, prefix in (("plugins", "skill-"), ("agents", "agent-")):
        base_dir = (matrix_root / folder).resolve(strict=False)
        if target.is_relative_to(base_dir) and target != base_dir:
            rel_parts = target.relative_to(base_dir).parts
            if rel_parts and rel_parts[0].startswith(prefix):
                return True
    return False


def is_in_matrix_entities(path_str: str, matrix_root: Path | None, cwd: str | None = None) -> bool:
    return _extract_entity_rel_path(path_str, matrix_root, cwd) is not None


def _extract_entity_rel_path(path_str: str, matrix_root: Path | None, cwd: str | None = None) -> str | None:
    if matrix_root is None:
        return None
    target = resolve_candidate_path(path_str, matrix_root, cwd)
    for folder, prefix in (("plugins", "skill-"), ("agents", "agent-")):
        base_dir = (matrix_root / folder).resolve(strict=False)
        if target == base_dir or target.is_relative_to(base_dir):
            if target == base_dir:
                return None
            rel_parts = target.relative_to(base_dir).parts
            if len(rel_parts) >= 2 and rel_parts[1].startswith(prefix):
                return f"{folder}/{rel_parts[0]}/{rel_parts[1]}"
    return None


def _flag_smith_target(conv: dict[str, Any], entity_rel: str | None, trigger: str) -> None:
    if entity_rel:
        conv["smithPendingTarget"] = entity_rel
    triggers = list(conv.get("smithTriggers") or [])
    if trigger not in triggers:
        triggers.append(trigger)
    conv["smithTriggers"] = triggers




PATCH_TARGET_RE = re.compile(
    r"(?:^\*\*\*\s+(?:Update|Add|Delete)\s+File:\s*(.+)$|^\+\+\+\s+b/(.+)$)",
    re.MULTILINE,
)




def extract_candidate_paths(args: dict[str, Any]) -> list[str]:
    paths: list[str] = []
    for key in (
        "Path", "TargetFile", "AbsolutePath", "FilePath", "NotebookPath",
        "path", "file_path", "notebook_path", "DirectoryPath", "file", "target", "filename",
    ):
        val = args.get(key)
        if isinstance(val, str) and val.strip():
            paths.append(val.strip())
    for val in args.values():
        if isinstance(val, str) and ("*** " in val or "+++ b/" in val):
            for m in PATCH_TARGET_RE.finditer(val):
                target = (m.group(1) or m.group(2) or "").strip()
                if target:
                    paths.append(target)
    return list(dict.fromkeys(paths))



def fold_accents(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii").lower()



def tokenize(text: str) -> set[str]:
    folded = fold_accents(text)
    return {t for t in re.findall(r"[a-z0-9_-]{2,}", folded) if t not in TRIAGE_STOPWORDS}



def _read_registry_cached(path: Path) -> dict[str, Any] | None:
    try:
        st = path.stat()
    except OSError:
        return None
    cache_key = (str(path), st.st_mtime_ns, st.st_size)
    cached = _REGISTRY_CACHE.get(cache_key)
    if cached is not None:
        return cached
    data = read_json_safe(path, None)
    if isinstance(data, dict):
        _REGISTRY_CACHE[cache_key] = data
        return data
    return None



def resolve_active_workspace_dir(payload: dict[str, Any]) -> Path | None:
    ws_paths = payload.get("workspacePaths")
    if isinstance(ws_paths, list):
        for item in ws_paths:
            raw = str(item or "").strip()
            if raw:
                return Path(raw)
        return None
    cwd = str(payload.get("cwd") or "").strip()
    if cwd:
        p = Path(cwd)
        if p.exists() and p.is_dir():
            return p
    return None


def _normalize_fs_path_key(raw: str) -> str:
    s = unquote(str(raw or "").strip())
    if s.lower().startswith("file:///"):
        s = s[8:]
    elif s.lower().startswith("file://"):
        s = s[7:]
    s = s.replace("/", "\\") if os.name == "nt" else s
    return s.rstrip("\\/").lower()

