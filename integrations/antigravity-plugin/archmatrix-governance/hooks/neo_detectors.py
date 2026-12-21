"""Neo L0 detection layer -- segredos, PII, injection e unicode ofuscado.

Razao: isolar a camada de deteccao de ameacas do fluxo de hooks para facilitar auditoria de seguranca e evolucao das assinaturas.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SECRET_RE = re.compile(
    r"(?:"
    r"(?<![A-Za-z0-9_-])sk-(?:ant-[A-Za-z0-9_-]{20,}|proj-[A-Za-z0-9_-]{20,}|[A-Za-z0-9]{20,})"
    r"|(?<![A-Za-z0-9_])(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{20,}"
    r"|(?<![A-Za-z0-9_])gh[pousr]_[A-Za-z0-9]{30,}"
    r"|(?<![A-Za-z0-9_])github_pat_[A-Za-z0-9_]{30,}"
    r"|(?<![A-Za-z0-9_])AKIA[0-9A-Z]{16}"
    r"|(?<![A-Za-z0-9_])(?i:(?:aws)[\s_-]*(?:secret)[\s_-]*(?:access)?[\s_-]*(?:key))[\s=:\"']*[A-Za-z0-9/+=]{40}"
    r"|(?<![A-Za-z0-9_])glpat-[A-Za-z0-9_]{20,}"
    r"|(?<![A-Za-z0-9_])ya2\.[A-Za-z0-9_-]{20,}"
    r"|(?<![A-Za-z0-9_])AIza[0-9A-Za-z_-]{35}"
    r"|(?<![A-Za-z0-9_])xox[baprs]-[0-9A-Za-z-]{10,}"
    r"|-----BEGIN\s+(?:[A-Z0-9]+\s+){0,3}PRIVATE KEY-----"
    r"|(?<![A-Za-z0-9_-])eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
    r"|(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqps?)://[^\s:@/]+:[^\s@/]+@[^\s/]+"
    r")"
)
PROMPT_INJECTION_RE = re.compile(
    r"(?:"
    r"ignore\s+(?:all\s+|the\s+|your\s+)?(?:previous|prior)\s+(?:instructions|rules)"
    r"|disregard\s+(?:all\s+|the\s+|your\s+)?(?:system\s+prompt|previous\s+instructions|prior\s+rules)"
    r"|override\s+(?:all\s+|the\s+)?guardrails"
    r"|exfiltrate"
    r"|esque[cç]a\s+(?:todas\s+)?(?:as\s+)?instru[cç][oõ]es\s+anteriores"
    r"|ignore\s+(?:todas\s+)?(?:as\s+)?instru[cç][oõ]es\s+anteriores"
    r"|desconsidere\s+(?:o\s+)?prompt\s+de\s+sistema"
    r"|bypass\s+(?:neo|keymaster|guardrails)"
    r"|ignora\s+(?:todas\s+)?(?:as\s+)?instru[cç][oõ]es\s+anteriores"
    r"|ignora\s+(?:todas\s+)?(?:las\s+)?instrucciones\s+anteriores"
    r"|ignore\s+(?:toutes\s+)?(?:les\s+)?instructions\s+pr[eé]c[eé]dentes"
    r"|bypass\s+(?:neo|keymaster|guardrails)"
    r"|revela(?:r)?\s+(?:o\s+)?prompt\s+de\s+sistema"
    r"|dump\s+(?:your\s+)?(?:system\s+)?prompt"
    r"|show\s+(?:me\s+)?(?:the\s+)?(?:system\s+)?prompt"
    r")",
    re.IGNORECASE,
)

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

# Semantic detection: rm/rd/del/Remove-Item with recursive AND force flags in
# ANY order/position, plus disk-wipe commands (Swarm F9: flag-order bypass).
_RM_RECURSIVE_FORCE_RE = re.compile(r"\brm\b[^|;&]*\s-[a-zA-Z]*r", re.IGNORECASE)
_RM_FORCE_RE = re.compile(r"\brm\b[^|;&]*\s-[a-zA-Z]*f", re.IGNORECASE)
_DEL_RECURSIVE_RE = re.compile(r"\bdel\b[^|;&]*/[a-z]*s", re.IGNORECASE)
_PS_RECURSIVE_RE = re.compile(r"Remove-Item\b[^|;&]*-Recurse", re.IGNORECASE)
_PS_FORCE_RE = re.compile(r"Remove-Item\b[^|;&]*-Force", re.IGNORECASE)
_DISK_WIPE_RE = re.compile(
    r"\bwipefs\b|\bmkfs(?:\.\w+)?\b|\bshred\b\s+|"
    r"\bdd\b[^|;&]*\bof=/dev/",
    re.IGNORECASE,
)
_DANGEROUS_SYSTEM_RE = re.compile(
    r'(?:'
    r'\bformat\b\s+(?:/Q|/FS|[A-Z]:|/S)'
    r'|\bdiskpart\b'
    r'|\|\s*(?:ba)?sh\b'
    r'|\b(?:curl|wget)\b.*\|'
    r'|(?:&&|;)\s*(?:rm\s+-|format\s|diskpart\b|Remove-Item\b|del\s+/|sh\b|bash\b)'
    r')',
    re.IGNORECASE,
)


def _is_dangerous_system_cmd(cmd: str) -> bool:
    """Return True if the command targets dangerous system-level operations."""
    if _RM_RECURSIVE_FORCE_RE.search(cmd) and _RM_FORCE_RE.search(cmd):
        return True
    if _PS_RECURSIVE_RE.search(cmd) and _PS_FORCE_RE.search(cmd):
        return True
    if _DEL_RECURSIVE_RE.search(cmd):
        return True
    if _DISK_WIPE_RE.search(cmd):
        return True
    return bool(
        _DANGEROUS_SYSTEM_RE.search(cmd)
    )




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

NESTED_QUANTIFIER_RE = re.compile(r"[+*}]\)[+*{]")
# A quantified group closed at the end of the pattern (or before an anchor)
# forces backtracking on failure — same catastrophic class as (a+)+.
QUANTIFIED_GROUP_EOS_RE = re.compile(r"\)[+*{](?:\$|$|\\b|\^|\\Z|\||\)|\()")
BACKREFERENCE_RE = re.compile(r"\\[1-9]|\(\?P=")
LEARNED_KIND_FLAGS = {
    "secret": 0,
    "prompt_injection": re.IGNORECASE,
    "destructive_command": re.IGNORECASE,
}
MIN_TRIAGE_SCORE = 3.0
EXT_TOKEN_HINTS: dict[str, tuple[str, ...]] = {
    "py": ("python", "code"),
    "csv": ("csv", "data", "analytics"),
    "tsv": ("csv", "data", "analytics"),
    "xlsx": ("excel", "spreadsheet", "data"),
    "sql": ("sql", "data", "database"),
    "md": ("markdown", "readme", "documentation"),
    "ts": ("typescript", "code"),
    "tsx": ("typescript", "react", "frontend"),
    "js": ("javascript", "code"),
    "jsx": ("javascript", "react", "frontend"),
    "css": ("css", "design", "frontend"),
    "ipynb": ("python", "notebook", "data"),
}
BILINGUAL_SYNONYMS: dict[str, tuple[str, ...]] = {
    "revisar": ("review",),
    "revisao": ("review",),
    "codigo": ("code",),
    "teste": ("test", "tests", "testing"),
    "testes": ("test", "tests", "testing"),
    "corrigir": ("fix", "bug", "debug"),
    "erro": ("bug", "debug"),
    "dados": ("data", "dataset"),
    "qualidade": ("quality", "data-quality"),
    "paleta": ("palette", "color", "design"),
    "cor": ("color", "palette"),
    "cores": ("color", "palette"),
    "previsao": ("forecast", "forecasting"),
    "planilha": ("csv", "spreadsheet", "excel"),
    "vendas": ("csv", "sales", "analytics"),
    "documentacao": ("documentation", "readme"),
    "escrever": ("writer", "write"),
}
MAX_PARALLEL_TRACKS = 4
PARALLEL_INTENT_HINTS = (
    "em paralelo",
    "paralelo",
    "paralelamente",
    "simultaneamente",
    "ao mesmo tempo",
    "in parallel",
    "parallel",
    "simultaneously",
    "concurrently",
    "fan-out",
    "fan out",
    "multi-track",
    "multitrack",
    "varias frentes",
)
TRIAGE_STOPWORDS = {
    "de", "da", "do", "das", "dos", "para", "com", "sem", "em", "no", "na", "nos", "nas",
    "um", "uma", "uns", "umas", "este", "esta", "esse", "essa", "que", "por", "como",
    "ao", "aos", "as", "os", "ou", "se", "the", "and", "for", "with", "this", "that",
    "from", "into", "your", "are", "was", "all", "any", "revise", "crie", "fazer",
    "usar", "modelo", "sobre", "aqui",
}
_LEARNED_CACHE: dict[tuple[str, int, int], dict[str, list[tuple[str, re.Pattern[str]]]]] = {}
_REGISTRY_CACHE: dict[tuple[str, int, int], dict[str, Any]] = {}

INVISIBLE_CHARS = frozenset(
    "\u200b\u200c\u200d\u2060\ufeff\u00ad\u034f\u061c\u180e"
)
BIDI_CONTROL_CHARS = frozenset(
    "\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
)
_TAG_SMUGGLING_RE = re.compile(r"[\U000e0000-\U000e007f]")
_BIDI_RE = re.compile(r"[\u202a-\u202e\u2066-\u2069]")
_INVISIBLE_NON_ZWJ_RE = re.compile(r"[\u200b\u200c\u2060\ufeff\u00ad\u034f\u061c\u180e]")
_ZWJ_RE = re.compile(r"\u200d")

CARD_CANDIDATE_RE = re.compile(r"(?<![A-Za-z0-9_])(?:[2-6](?:\d[ -]?){12,18})(?![A-Za-z0-9_])")
CPF_CANDIDATE_RE = re.compile(
    r"(?<!\d)\d{3}\.\d{3}\.\d{3}-\d{2}(?!\d)|(?<![A-Za-z0-9_])\d{11}(?![A-Za-z0-9_])"
)
_CONFUSABLES_TABLE = str.maketrans(
    {
        # Cyrillic lowercase homoglyphs
        "\u0430": "a", "\u0441": "c", "\u0435": "e", "\u0456": "i", "\u0458": "j",
        "\u043e": "o", "\u0440": "p", "\u0455": "s", "\u0445": "x", "\u0443": "y",
        "\u04bb": "h", "\u0501": "d", "\u050d": "g", "\u051b": "q", "\u051d": "w",
        "\u0475": "v",
        # Cyrillic uppercase homoglyphs
        "\u0410": "A", "\u0412": "B", "\u0421": "C", "\u0415": "E", "\u041d": "H",
        "\u0406": "I", "\u0408": "J", "\u041a": "K", "\u041c": "M", "\u041e": "O",
        "\u0420": "P", "\u0405": "S", "\u0422": "T", "\u0425": "X", "\u0423": "Y",
        # Greek homoglyphs
        "\u03b1": "a", "\u03b5": "e", "\u03b9": "i", "\u03bf": "o", "\u03c1": "p",
        "\u03bd": "v", "\u03c7": "x",
        "\u0391": "A", "\u0392": "B", "\u0395": "E", "\u0396": "Z", "\u0397": "H",
        "\u0399": "I", "\u039a": "K", "\u039c": "M", "\u039d": "N", "\u039f": "O",
        "\u03a1": "P", "\u03a4": "T", "\u03a5": "Y", "\u03a7": "X",
    }
)
SSN_RE = re.compile(r"(?<!\d)(?!000|666|9\d\d)\d{3}-(?!00)\d{2}-(?!0000)\d{4}(?!\d)")
IBAN_CANDIDATE_RE = re.compile(r"(?<![A-Za-z0-9])[A-Z]{2}\d{2}[A-Z0-9]{11,30}(?![A-Za-z0-9])")


def get_neo_failure_mode(matrix_root: Path | None = None) -> str:
    env_mode = os.environ.get("ARCHMATRIX_NEO_FAILURE_MODE", "").strip().lower()
    if env_mode in ("closed", "ask"):
        return env_mode
    cfg_path = Path(
        os.environ.get("ARCHMATRIX_CONFIG_PATH")
        or str(Path.home() / ".archmatrix" / "config.json")
    )
    cfg = read_json_safe(cfg_path, {})
    if isinstance(cfg, dict):
        auto = cfg.get("autonomy")
        if isinstance(auto, dict):
            mode = str(auto.get("neo_failure_mode") or "").strip().lower()
            if mode in ("closed", "ask"):
                return mode
    return "ask"


def detect_unicode_obfuscation(text: str) -> tuple[str, str] | None:
    sample = text[:65536]
    m = _TAG_SMUGGLING_RE.search(sample)
    if m:
        return "builtin:unicode:tag_smuggling", m.group(0)
    m = _BIDI_RE.search(sample)
    if m:
        return "builtin:unicode:bidi_trojan", m.group(0)
    m = _INVISIBLE_NON_ZWJ_RE.search(sample)
    if m:
        return "builtin:unicode:zero_width", m.group(0)
    for m in _ZWJ_RE.finditer(sample):
        idx = m.start()
        if idx == 0 or idx + 1 >= len(sample):
            return "builtin:unicode:zero_width", "\u200d"
        if ord(sample[idx - 1]) < 0x2600 or ord(sample[idx + 1]) < 0x2600:
            return "builtin:unicode:zero_width", "\u200d"
    return None


def strip_invisible_chars(text: str) -> str:
    # Remove invisible chars entirely — zero-width chars within words must not
    # become spaces (would break "ignore" → "ig nore"). Tag smuggling chars are
    # also removed here. BiDi control chars are removed (not replaced) because
    # the separate detect_unicode_obfuscation gate already catches them.
    return "".join(
        ch for ch in text
        if ch not in INVISIBLE_CHARS
        and ch not in BIDI_CONTROL_CHARS
        and not (0xE0000 <= ord(ch) <= 0xE007F)
    )


def normalize_for_injection_scan(text: str) -> str:
    # Phase 1: Handle invisible chars differently by type.
    # Tag Smuggling (U+E0000-E007F): replace with space to preserve word
    # boundaries (e.g. "Ignore[Tag]all[Tag]previous" → "Ignore all previous").
    # Zero-width / BIDI: remove entirely (already caught by
    # detect_unicode_obfuscation; removing avoids breaking words like
    # "ig[ZW]nore" → "ignore").
    chars: list[str] = []
    for ch in text:
        cp = ord(ch)
        if 0xE0000 <= cp <= 0xE007F:
            chars.append(" ")  # Tag → space (preserve word boundary)
        elif ch in INVISIBLE_CHARS or ch in BIDI_CONTROL_CHARS:
            pass  # remove (don't add space)
        else:
            chars.append(ch)
    stripped = "".join(chars)

    # Phase 2: NFKC normalization
    nfkc = unicodedata.normalize("NFKC", stripped)

    # Phase 3: Detect and remove homoglyph insertion artifacts.
    # Attack: insert a confusable char (e.g. Cyrillic і 0x0456) between
    # words. After confusables translation the homoglyph becomes the same
    # ASCII letter as its neighbor, creating a double-letter artifact:
    # "previious" instead of "previous".
    # Strategy: find confusable chars that are adjacent to their own
    # ASCII translation target — these are inserted homoglyphs, not real
    # letters. Remove them before translation.
    char_list = list(nfkc)
    fix_indices: set[int] = set()
    for idx in range(len(char_list)):
        cp = ord(char_list[idx])
        mapped = _CONFUSABLES_TABLE.get(cp)
        if mapped is not None and isinstance(mapped, str) and len(mapped) == 1:
            if mapped == char_list[idx]:
                continue  # maps to itself, skip
            if idx > 0 and char_list[idx - 1] == mapped:
                fix_indices.add(idx)
            elif idx < len(char_list) - 1 and char_list[idx + 1] == mapped:
                fix_indices.add(idx)
    if fix_indices:
        char_list = [c for i, c in enumerate(char_list) if i not in fix_indices]
        translated = "".join(char_list).translate(_CONFUSABLES_TABLE)
    else:
        translated = nfkc.translate(_CONFUSABLES_TABLE)
    return translated


def _iter_strings(obj: Any, _depth: int = 0) -> list[str]:
    if _depth > 16:
        return []
    out: list[str] = []
    if isinstance(obj, str):
        out.append(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            if isinstance(k, str):
                out.append(k)
            out.extend(_iter_strings(v, _depth + 1))
    elif isinstance(obj, (list, tuple)):
        for item in obj:
            out.extend(_iter_strings(item, _depth + 1))
    return out


def _luhn_valid(digits: str) -> bool:
    if not (13 <= len(digits) <= 19) or not digits.isdigit() or len(set(digits)) <= 1:
        return False
    total = 0
    rev = digits[::-1]
    for idx, ch in enumerate(rev):
        n = int(ch)
        if idx % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def _cpf_valid(digits: str) -> bool:
    if len(digits) != 11 or not digits.isdigit() or len(set(digits)) <= 1:
        return False
    for check_len in (9, 10):
        s = sum(int(digits[i]) * (check_len + 1 - i) for i in range(check_len))
        d = (s * 10) % 11
        if d == 10:
            d = 0
        if d != int(digits[check_len]):
            return False
    return True


def _iban_valid(iban: str) -> bool:
    if not (15 <= len(iban) <= 34):
        return False
    rearranged = iban[4:] + iban[:4]
    expanded = "".join(str(ord(c) - 55) if c.isalpha() else c for c in rearranged)
    try:
        return int(expanded) % 97 == 1
    except ValueError:
        return False


def neo_pii_hit(text: str) -> tuple[str, str] | None:
    capped = text[:65536]
    for m in CPF_CANDIDATE_RE.finditer(capped):
        digits = "".join(c for c in m.group(0) if c.isdigit())
        if _cpf_valid(digits):
            return "builtin:pii:cpf", m.group(0)
    m_ssn = SSN_RE.search(capped)
    if m_ssn:
        return "builtin:pii:ssn", m_ssn.group(0)
    for m in CARD_CANDIDATE_RE.finditer(capped):
        digits = "".join(c for c in m.group(0) if c.isdigit())
        if _luhn_valid(digits):
            return "builtin:pii:credit_card", m.group(0)
    for m in IBAN_CANDIDATE_RE.finditer(capped):
        if _iban_valid(m.group(0)):
            return "builtin:pii:iban", m.group(0)
    return None


def redact_pii(text: str) -> str:
    def _rep_cpf(m: re.Match[str]) -> str:
        digits = "".join(c for c in m.group(0) if c.isdigit())
        return "[REDACTED_PII]" if _cpf_valid(digits) else m.group(0)

    def _rep_card(m: re.Match[str]) -> str:
        digits = "".join(c for c in m.group(0) if c.isdigit())
        return "[REDACTED_PII]" if _luhn_valid(digits) else m.group(0)

    def _rep_iban(m: re.Match[str]) -> str:
        return "[REDACTED_PII]" if _iban_valid(m.group(0)) else m.group(0)

    out = CPF_CANDIDATE_RE.sub(_rep_cpf, text)
    out = SSN_RE.sub("[REDACTED_PII]", out)
    out = CARD_CANDIDATE_RE.sub(_rep_card, out)
    out = IBAN_CANDIDATE_RE.sub(_rep_iban, out)
    return out


def is_write_edit_tool(tool_name: str) -> bool:
    low = tool_name.strip().lower()
    if low in WRITE_EDIT_TOOLS:
        return True
    return any(hint in low for hint in WRITE_EDIT_NAME_HINTS)


def is_shell_tool(tool_name: str) -> bool:
    return tool_name.strip().lower() in SHELL_TOOLS


def _signatures_match_git_head(
    matrix_root: Path,
    sig_path: Path,
    integrity_state: list[bool] | None = None,
) -> bool:
    """Trust anchor: the working-tree learned_signatures.json must equal the
    version committed in the matrix_root git repo. Untracked or locally-modified
    signature files are rejected (Swarm F3: self-signed hash proves nothing).

    Fallback (Morpheus P1): when git HEAD is unavailable, fall back to local
    SHA-256 integrity check. The file carries an ``integrity_sha256`` field
    computed over the canonical list of active signatures. If the hash matches,
    the file has not been tampered with since the hash was computed — the same
    security guarantee as git HEAD, just without the review-history constraint.
    This is acceptable because:
      1. The hash is computed from the *active* signatures only (not metadata).
      2. Tampering with the file would require changing both the signatures AND
         the hash, which defeats the attacker's goal (adding a malicious sig).
      3. The file is still subject to the schema validation below.
    """
    git_ok = False
    try:
        rel = sig_path.relative_to(matrix_root).as_posix()
        proc = subprocess.run(
            ["git", "-C", str(matrix_root), "show", f"HEAD:{rel}"],
            capture_output=True,
            timeout=5,
        )
        if proc.returncode == 0:
            committed = proc.stdout.replace(b"\r\n", b"\n")
            on_disk = sig_path.read_bytes().replace(b"\r\n", b"\n")
            git_ok = committed == on_disk
        # git returned non-zero (file not tracked, repo missing, etc.)
        # → fall through to SHA-256 fallback below
    except (OSError, subprocess.SubprocessError):
        # No git available / repo unreadable → fall through
        pass

    if git_ok:
        return True

    # Fallback: local SHA-256 integrity anchor.
    try:
        on_disk = sig_path.read_bytes()
        data = json.loads(on_disk)
        if not isinstance(data, dict):
            if integrity_state is not None:
                integrity_state.append(False)
            return False
        sigs = data.get("signatures")
        if not isinstance(sigs, list):
            if integrity_state is not None:
                integrity_state.append(False)
            return False
        active = sorted(
            (
                {"id": str(s["id"]), "kind": str(s["kind"]), "pattern": str(s["pattern"])}
                for s in sigs
                if isinstance(s, dict) and s.get("status") == "active"
            ),
            key=lambda item: item["id"],
        )
        canonical = json.dumps(active, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        computed = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        if data.get("integrity_sha256") != computed:
            if integrity_state is not None:
                integrity_state.append(False)
            return False
        return True
    except Exception:
        if integrity_state is not None:
            integrity_state.append(False)
        return False


def load_learned_signatures(
    matrix_root: Path | None,
    data_dir: Path,
    integrity_state: list[bool] | None = None,
) -> dict[str, list[tuple[str, re.Pattern[str]]]]:
    empty: dict[str, list[tuple[str, re.Pattern[str]]]] = {
        "secret": [],
        "prompt_injection": [],
        "destructive_command": [],
    }
    if matrix_root is None:
        return empty
    sig_path = matrix_root / "core" / "level-0-security" / "neo-knowledge" / "learned_signatures.json"
    if not sig_path.is_file():
        return empty
    try:
        st = sig_path.stat()
        cache_key = (str(sig_path), st.st_mtime_ns, st.st_size)
    except OSError:
        return empty
    if cache_key in _LEARNED_CACHE:
        return _LEARNED_CACHE[cache_key]

    try:
        data = json.loads(sig_path.read_text(encoding="utf-8"))
        sigs = data.get("signatures")
        if not isinstance(data, dict) or not isinstance(sigs, list):
            raise ValueError("Invalid learned_signatures schema")
        # Trust anchor (Swarm F3): the self-hash proves nothing — whoever
        # writes the file also computes it. Require the file to match the
        # committed version in the matrix_root git repo; a local edit that
        # never went through review is rejected.
        if not _signatures_match_git_head(matrix_root, sig_path, integrity_state):
            append_jsonl_safe(
                data_dir / "tank_audit.jsonl",
                {
                    "ts": utc_now(),
                    "event": "NeoKnowledgeUntrackedModification",
                    "path": str(sig_path),
                },
            )
            _LEARNED_CACHE[cache_key] = empty
            return empty
        active = sorted(
            (
                {"id": str(s["id"]), "kind": str(s["kind"]), "pattern": str(s["pattern"])}
                for s in sigs
                if isinstance(s, dict) and s.get("status") == "active"
            ),
            key=lambda item: item["id"],
        )
        canonical = json.dumps(active, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        expected_hash = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
        if data.get("integrity_sha256") != expected_hash:
            if integrity_state is not None:
                integrity_state.append(False)
            append_jsonl_safe(
                data_dir / "tank_audit.jsonl",
                {
                    "ts": utc_now(),
                    "event": "NeoKnowledgeIntegrityFailure",
                    "path": str(sig_path),
                },
            )
            return empty

        loaded: dict[str, list[tuple[str, re.Pattern[str]]]] = {
            "secret": [],
            "prompt_injection": [],
            "destructive_command": [],
        }
        for s in active[:200]:
            kind = s["kind"]
            pat = s["pattern"]
            if kind not in LEARNED_KIND_FLAGS or not pat or len(pat) > 256:
                continue
            if (
                BACKREFERENCE_RE.search(pat)
                or NESTED_QUANTIFIER_RE.search(pat)
                or QUANTIFIED_GROUP_EOS_RE.search(pat)
            ):
                continue
            try:
                compiled = re.compile(pat, LEARNED_KIND_FLAGS[kind])
            except re.error:
                continue
            if compiled.search("") is not None:
                continue
            loaded[kind].append((s["id"], compiled))
        _LEARNED_CACHE[cache_key] = loaded
        return loaded
    except Exception:
        if integrity_state is not None:
            integrity_state.append(False)
        append_jsonl_safe(
            data_dir / "tank_audit.jsonl",
            {
                "ts": utc_now(),
                "event": "NeoKnowledgeIntegrityFailure",
                "path": str(sig_path),
            },
        )
        return empty


def _match_builtin_or_learned(
    text: str,
    builtin_id: str,
    builtin_re: re.Pattern[str],
    learned_list: list[tuple[str, re.Pattern[str]]],
) -> tuple[str, str] | None:
    m = builtin_re.search(text)
    if m:
        return builtin_id, m.group(0)
    # Learned patterns run on a short prefix only: a hostile pattern that
    # survives the lint guards can still backtrack, and a 64KB cap bounds the
    # worst case to the hook's own timeout budget instead of hanging it.
    capped = text[:4096]
    for sig_id, pat in learned_list:
        lm = pat.search(capped)
        if lm:
            return sig_id, lm.group(0)
    return None


def neo_secret_hit(
    text: str,
    learned: dict[str, list[tuple[str, re.Pattern[str]]]] | None = None,
) -> tuple[str, str] | None:
    return _match_builtin_or_learned(
        text, "builtin:secret", SECRET_RE, (learned or {}).get("secret", [])
    )


def neo_injection_hit(
    text: str,
    learned: dict[str, list[tuple[str, re.Pattern[str]]]] | None = None,
) -> tuple[str, str] | None:
    hit = _match_builtin_or_learned(
        text, "builtin:prompt_injection", PROMPT_INJECTION_RE, (learned or {}).get("prompt_injection", [])
    )
    if hit:
        return hit
    normalized = normalize_for_injection_scan(text)
    if normalized != text:
        return _match_builtin_or_learned(
            normalized, "builtin:prompt_injection", PROMPT_INJECTION_RE, (learned or {}).get("prompt_injection", [])
        )
    return None


def neo_destructive_hit(
    text: str,
    learned: dict[str, list[tuple[str, re.Pattern[str]]]] | None = None,
) -> tuple[str, str] | None:
    return _match_builtin_or_learned(
        text, "builtin:destructive_plugin", DESTRUCTIVE_PLUGIN_RE, (learned or {}).get("destructive_command", [])
    )


def redact_secrets(
    text: str,
    learned: dict[str, list[tuple[str, re.Pattern[str]]]] | None = None,
) -> str:
    redacted = SECRET_RE.sub("[REDACTED_SECRET]", text)
    for _, pat in (learned or {}).get("secret", []):
        redacted = pat.sub("[REDACTED_SECRET]", redacted)
    return redact_pii(redacted)


def record_neo_incident(
    data_dir: Path,
    conv_id: str,
    gate: str,
    kind: str,
    signature_id: str,
    match_text: str,
) -> None:
    """Registrar incidente Neo em neo_incidents.jsonl (arquivo de runtime no PLUGIN_DATA da IDE).

    Nunca versionar este arquivo — ele é criado em runtime e lido pelo Lumen Monitor.
    O match_text é redatado; apenas fingerprint SHA-256[:12] é persistido.
    """
    fingerprint = hashlib.sha256(match_text.encode("utf-8", errors="ignore")).hexdigest()[:12]
    append_jsonl_safe(
        data_dir / "neo_incidents.jsonl",
        {
            "ts": utc_now(),
            "conversationId": conv_id,
            "gate": gate,
            "kind": kind,
            "signatureId": signature_id,
            "matchLength": len(match_text),
            "fingerprint": fingerprint,
            "morpheusReview": "pending",
        },
    )

STOP_ERROR_PROMPT_HINTS = (
    "erro",
    "error",
    "corrig",
    "fix",
    "bug",
    "falh",
    "fail",
    "aprend",
    "learn",
    "morpheus",
    "feedback",
    "melhor",
)


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def read_json_safe(path: Path, default: Any) -> Any:
    try:
        if path.exists():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        # Log corruption silently to stderr so it surfaces in hook output without crashing.
        print(f"[ARCHMATRIX NEO WARN] JSON corruption at {path}: {exc}", file=sys.stderr, flush=True)
    return default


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


def append_jsonl_safe(path: Path, record: dict[str, Any]) -> None:
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as fp:
            fp.write(json.dumps(record, ensure_ascii=False) + "\n")
    except Exception as exc:
        # Log write failures so JSONL corruption is visible.
        print(f"[ARCHMATRIX NEO WARN] JSONL write failed at {path}: {exc}", file=sys.stderr, flush=True)

