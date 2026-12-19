#!/usr/bin/env python3
"""
Single-source generator and drift checker for ARCHMATRIX universal adapters.

Reads `integrations/universal-adapters/SOURCE.md` and renders:
  - integrations/universal-adapters/CLAUDE.md
  - integrations/universal-adapters/.cursorrules
  - integrations/universal-adapters/GEMINI.md
  - integrations/universal-adapters/AGENTS.md
"""

from __future__ import annotations

import argparse
import html
import re
import sys
from pathlib import Path

DEFAULT_ROOT = Path(__file__).resolve().parent.parent
ADAPTER_TARGETS: dict[str, str] = {
    "claude-code": "CLAUDE.md",
    "cursor": ".cursorrules",
    "gemini-cli": "GEMINI.md",
    "codex": "AGENTS.md",
}
TAG_RE = re.compile(
    r"\[(?P<tag>claude-code|cursor|gemini-cli|codex)\]\r?\n(?P<body>.*?)\r?\n\[/(?P=tag)\]\r?\n?",
    re.DOTALL,
)
GENERATED_HEADER = (
    "<!-- GENERATED FROM integrations/universal-adapters/SOURCE.md — "
    "DO NOT EDIT DIRECTLY; RUN python scripts/sync_adapters.py -->\n\n"
)


def render_adapter(source_text: str, target_tag: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        if match.group("tag") == target_tag:
            body = html.escape(match.group("body").rstrip("\r\n"))
            return body + "\n"
        return ""

    rendered = TAG_RE.sub(_replace, source_text)
    rendered = re.sub(r"\n{3,}", "\n\n", rendered).strip() + "\n"
    return GENERATED_HEADER + rendered


def sync_adapters(root: Path, check_only: bool = False) -> list[str]:
    adapters_dir = root / "integrations" / "universal-adapters"
    source_path = adapters_dir / "SOURCE.md"
    if not source_path.is_file():
        raise FileNotFoundError(f"Adapter source file not found: {source_path}")
    source_text = source_path.read_text(encoding="utf-8")

    drifted: list[str] = []
    for tag, filename in ADAPTER_TARGETS.items():
        expected = render_adapter(source_text, tag)
        target_path = adapters_dir / filename
        current = target_path.read_text(encoding="utf-8") if target_path.is_file() else ""
        if current != expected:
            drifted.append(filename)
            if not check_only:
                target_path.write_text(expected, encoding="utf-8")
    return drifted


def check_adapters(root: Path) -> list[str]:
    return sync_adapters(root, check_only=True)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate or verify universal adapters from SOURCE.md.")
    parser.add_argument("--root", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--check", action="store_true", help="Fail with exit 1 if any adapter is out of sync.")
    args = parser.parse_args(argv)
    root = args.root.resolve()

    drifted = sync_adapters(root, check_only=args.check)
    if args.check:
        if drifted:
            print(f"[ARCHITECT ADAPTERS] Drift detected in: {', '.join(drifted)}. Run: python scripts/sync_adapters.py")
            return 1
        print("[ARCHITECT ADAPTERS] All 4 universal adapters are in sync with SOURCE.md.")
        return 0

    if drifted:
        print(f"[ARCHITECT ADAPTERS] Regenerated from SOURCE.md: {', '.join(drifted)}")
    else:
        print("[ARCHITECT ADAPTERS] All 4 universal adapters already up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
