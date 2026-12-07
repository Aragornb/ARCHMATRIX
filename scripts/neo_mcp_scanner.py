#!/usr/bin/env python3
"""
Neo MCP & Catalog Supply-Chain / Rug-Pull Scanner (CrowdStrike/mcpscanner inspired).

Inspects IDE MCP server configurations and ARCHMATRIX skill/agent catalogs for:
  - Hardcoded secrets or checksum-validated PII
  - Insecure remote HTTP transport (non-localhost)
  - Dangerous stdio execution patterns (curl|sh, encoded PowerShell, rm -rf)
  - Hidden prompt injections, Unicode Tag smuggling, and BiDi Trojan Source
  - Silent post-approval mutations ("rug pulls") via SRI sha256-<base64> lockfiles
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

SCRIPT_DIR = Path(__file__).resolve().parent
DEFAULT_ROOT = SCRIPT_DIR.parent
HOOKS_DIR = DEFAULT_ROOT / "integrations" / "antigravity-plugin" / "archmatrix-governance" / "hooks"
if str(HOOKS_DIR) not in sys.path:
    sys.path.insert(0, str(HOOKS_DIR))

import matrix_hook_engine as engine  # noqa: E402

DANGEROUS_STDIO_RE = re.compile(
    r"(?:"
    r"(?:curl|wget)\s+[^\n|]*\|\s*(?:sh|bash|zsh)"
    r"|powershell(?:\.exe)?[^\n]*(?:-enc|-encodedcommand)"
    r"|\b(?:iex|invoke-expression|eval)\b\s*\("
    r"|\brm\s+-rf\s+/(?:\s|$)"
    r")",
    re.IGNORECASE,
)


def sri_sha256(text: str) -> str:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return f"sha256-{base64.b64encode(digest).decode('ascii')}"


def discover_mcp_configs(home: Path) -> list[Path]:
    candidates = [
        home / ".cursor" / "mcp.json",
        home / ".codeium" / "windsurf" / "mcp_config.json",
        home / ".gemini" / "antigravity" / "mcp_config.json",
        home / ".config" / "Claude" / "claude_desktop_config.json",
        home / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json",
        home / "AppData" / "Roaming" / "Claude" / "claude_desktop_config.json",
    ]
    found: list[Path] = []
    seen: set[Path] = set()
    for p in candidates:
        if p.is_file() and not p.is_symlink():
            rp = p.resolve()
            if rp not in seen:
                seen.add(rp)
                found.append(p)
    return found


def _server_entries(raw: dict[str, Any]) -> dict[str, dict[str, Any]]:
    servers = raw.get("mcpServers") or raw.get("servers") or {}
    if not isinstance(servers, dict):
        return {}
    return {str(k): v for k, v in servers.items() if isinstance(v, dict)}


def scan_mcp_config(config_path: Path, root: Path | None = None) -> dict[str, Any]:
    if config_path.is_symlink() or not config_path.is_file():
        return {"config": str(config_path), "findings": [{"severity": "BLOCK", "rule": "missing_config", "detail": "File not found or symlink"}], "sris": {}}

    try:
        raw = json.loads(config_path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"config": str(config_path), "findings": [{"severity": "BLOCK", "rule": "invalid_json", "detail": str(exc)}], "sris": {}}

    learned = engine.load_learned_signatures(root, Path.cwd() / ".tmp_audit") if root else None
    findings: list[dict[str, Any]] = []
    sris: dict[str, str] = {}

    for srv_name, srv_cfg in sorted(_server_entries(raw).items()):
        canonical = json.dumps(srv_cfg, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        sris[f"mcp:{config_path.name}:{srv_name}"] = sri_sha256(canonical)

        serialized = json.dumps(srv_cfg, ensure_ascii=False)
        sec_hit = engine.neo_secret_hit(serialized, learned)
        if sec_hit:
            findings.append({
                "severity": "BLOCK",
                "server": srv_name,
                "rule": "hardcoded_secret",
                "signatureId": sec_hit[0],
            })
        pii_hit = engine.neo_pii_hit(serialized)
        if pii_hit:
            findings.append({
                "severity": "BLOCK",
                "server": srv_name,
                "rule": "hardcoded_pii",
                "signatureId": pii_hit[0],
            })
        uni_hit = engine.detect_unicode_obfuscation(serialized)
        if uni_hit:
            findings.append({
                "severity": "BLOCK",
                "server": srv_name,
                "rule": "unicode_obfuscation",
                "signatureId": uni_hit[0],
            })
        inj_hit = engine.neo_injection_hit(serialized, learned)
        if inj_hit:
            findings.append({
                "severity": "BLOCK",
                "server": srv_name,
                "rule": "hidden_prompt_injection",
                "signatureId": inj_hit[0],
            })

        url = str(srv_cfg.get("url") or "").strip()
        if url:
            parsed = urlparse(url)
            host = (parsed.hostname or "").lower()
            if parsed.scheme == "http" and host not in ("localhost", "127.0.0.1", "::1"):
                findings.append({
                    "severity": "BLOCK",
                    "server": srv_name,
                    "rule": "insecure_http_transport",
                    "detail": f"Insecure non-localhost HTTP MCP URL: {url}",
                })

        cmd_parts = [str(srv_cfg.get("command") or "")]
        if isinstance(srv_cfg.get("args"), list):
            cmd_parts.extend(str(a) for a in srv_cfg["args"])
        cmd_line = " ".join(cmd_parts).strip()
        if cmd_line and DANGEROUS_STDIO_RE.search(cmd_line):
            findings.append({
                "severity": "BLOCK",
                "server": srv_name,
                "rule": "dangerous_stdio_command",
                "detail": "Potentially dangerous remote pipe or encoded shell execution in MCP stdio config.",
            })

    return {"config": str(config_path), "findings": findings, "sris": sris}


def scan_catalog_poisoning(root: Path) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    for sub in ("plugins", "agents", "core", "integrations"):
        base = root / sub
        if not base.is_dir():
            continue
        for fp in sorted(base.rglob("*")):
            if fp.is_symlink() or not fp.is_file() or ".git" in fp.parts:
                continue
            try:
                content = fp.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            uni_hit = engine.detect_unicode_obfuscation(content)
            if uni_hit:
                findings.append({
                    "severity": "BLOCK",
                    "file": fp.relative_to(root).as_posix(),
                    "rule": "catalog_unicode_poisoning",
                    "signatureId": uni_hit[0],
                })
    return findings


def collect_catalog_sris(root: Path) -> dict[str, str]:
    sris: dict[str, str] = {}
    for folder, doc in (("plugins", "SKILL.md"), ("agents", "AGENT.md")):
        base = root / folder
        if not base.is_dir():
            continue
        for fp in sorted(base.rglob(doc)):
            if fp.is_file() and not fp.is_symlink():
                rel = fp.relative_to(root).as_posix()
                sris[f"catalog:{rel}"] = sri_sha256(fp.read_text(encoding="utf-8", errors="replace"))
    return sris


def run_scan(
    root: Path,
    configs: list[Path] | None = None,
    discover: bool = False,
    home: Path | None = None,
    scan_catalog: bool = True,
    write_lock: Path | None = None,
    verify_lock: Path | None = None,
) -> dict[str, Any]:
    root = root.resolve()
    target_home = (home or Path.home()).resolve()
    target_configs = list(configs or [])
    if discover:
        for cfg in discover_mcp_configs(target_home):
            if cfg not in target_configs:
                target_configs.append(cfg)

    findings: list[dict[str, Any]] = []
    all_sris: dict[str, str] = {}

    for cfg in target_configs:
        res = scan_mcp_config(cfg, root=root)
        findings.extend(res["findings"])
        all_sris.update(res["sris"])

    if scan_catalog:
        findings.extend(scan_catalog_poisoning(root))
        all_sris.update(collect_catalog_sris(root))

    if write_lock:
        write_lock.parent.mkdir(parents=True, exist_ok=True)
        write_lock.write_text(
            json.dumps({"schema_version": "1.0.0", "entries": all_sris}, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    if verify_lock:
        if not verify_lock.is_file():
            findings.append({"severity": "BLOCK", "rule": "missing_lockfile", "detail": str(verify_lock)})
        else:
            locked = json.loads(verify_lock.read_text(encoding="utf-8")).get("entries", {})
            for key, cur_sri in sorted(all_sris.items()):
                if key not in locked:
                    findings.append({
                        "severity": "BLOCK",
                        "rule": "RUG_PULL_DETECTED",
                        "target": key,
                        "detail": "New unapproved MCP/catalog entry added after lockfile.",
                    })
                elif locked[key] != cur_sri:
                    findings.append({
                        "severity": "BLOCK",
                        "rule": "RUG_PULL_DETECTED",
                        "target": key,
                        "detail": f"SRI hash mutated ({locked[key][:18]} != {cur_sri[:18]}).",
                    })

    verdict = "BLOCK" if findings else "PASS"
    return {
        "verdict": verdict,
        "configs_scanned": [str(c) for c in target_configs],
        "sri_entries": len(all_sris),
        "findings": findings,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Neo MCP & catalog supply-chain / rug-pull scanner.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--config", type=Path, action="append", default=[], help="MCP config JSON path (repeatable).")
    parser.add_argument("--discover", action="store_true", help="Discover IDE MCP config files automatically.")
    parser.add_argument("--home", type=Path, default=Path.home())
    parser.add_argument("--scan-catalog", action="store_true", help="Scan plugins/agents/core/integrations for poisoning.")
    parser.add_argument("--no-catalog", action="store_true", help="Skip catalog scan.")
    parser.add_argument("--write-lock", type=Path, default=None, help="Write SRI sha256 lockfile.")
    parser.add_argument("--verify-lock", type=Path, default=None, help="Verify SRI sha256 lockfile for rug pulls.")
    parser.add_argument("--json-report", action="store_true")
    args = parser.parse_args(argv)

    scan_cat = not args.no_catalog if (args.scan_catalog or not args.config) else False
    report = run_scan(
        root=args.root,
        configs=args.config,
        discover=args.discover,
        home=args.home,
        scan_catalog=scan_cat,
        write_lock=args.write_lock,
        verify_lock=args.verify_lock,
    )
    if args.json_report:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(
            f"[NEO MCP SCANNER] configs={len(report['configs_scanned'])} | "
            f"sri_entries={report['sri_entries']} | findings={len(report['findings'])}"
        )
        for f in report["findings"]:
            print(f"  ! [{f.get('severity', 'BLOCK')}] {f.get('rule')} -> {f.get('target') or f.get('file') or f.get('server') or ''}")
        print(f"[ARCHMATRIX VERDICT] {report['verdict']}")
    return 1 if report["verdict"] == "BLOCK" else 0


if __name__ == "__main__":
    sys.exit(main())
