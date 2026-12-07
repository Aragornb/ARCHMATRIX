#!/usr/bin/env python3
"""
Synchronizes the portable Antigravity plugin (`archmatrix-governance`) into the
user's Antigravity plugins directory and records the local ARCHMATRIX root path
in `~/.archmatrix/config.json` so hooks work from any workspace on any OS.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

MATRIX_ROOT = Path(__file__).resolve().parent.parent
SRC_PLUGIN = MATRIX_ROOT / "integrations" / "antigravity-plugin" / "archmatrix-governance"
DEFAULT_DST_PLUGIN = Path.home() / ".gemini" / "config" / "plugins" / "archmatrix-governance"
DEFAULT_CONFIG_PATH = Path.home() / ".archmatrix" / "config.json"


def sync_bridge(dst_plugin: Path, config_path: Path) -> None:
    if not SRC_PLUGIN.is_dir():
        raise FileNotFoundError(f"Source bridge plugin not found: {SRC_PLUGIN}")
    if dst_plugin.is_symlink():
        raise ValueError(f"Refusing to overwrite symlink target: {dst_plugin}")

    resolved_dst = dst_plugin.resolve(strict=False)
    home_resolved = Path.home().resolve(strict=False)
    if (
        resolved_dst.name != "archmatrix-governance"
        or resolved_dst == home_resolved
        or resolved_dst.parent == resolved_dst
    ):
        raise ValueError(
            f"Unsafe target directory '{dst_plugin}'; final directory name must be 'archmatrix-governance'."
        )

    resolved_dst.parent.mkdir(parents=True, exist_ok=True)
    if resolved_dst.exists():
        shutil.rmtree(resolved_dst)
    shutil.copytree(SRC_PLUGIN, resolved_dst, symlinks=False)

    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps({"archmatrix_root": str(MATRIX_ROOT)}, indent=2) + "\n",
        encoding="utf-8",
    )
    if os.name != "nt":
        config_path.chmod(0o600)

    installed_files = sorted(p.relative_to(resolved_dst) for p in resolved_dst.rglob("*") if p.is_file())
    print(f"Synced archmatrix-governance bridge to {resolved_dst} ({len(installed_files)} files)")
    print(f"Recorded ARCHMATRIX root in {config_path}: {MATRIX_ROOT}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Install/sync ARCHMATRIX Antigravity bridge.")
    parser.add_argument("--target", type=Path, default=DEFAULT_DST_PLUGIN)
    parser.add_argument("--config-path", type=Path, default=DEFAULT_CONFIG_PATH)
    parser.add_argument(
        "--organize",
        action="store_true",
        help="Automatically organize skills and agents into thematic sections after syncing.",
    )
    parser.add_argument("--discover", action="store_true", help="Auto-discover skills/agents from common IDE folders.")
    parser.add_argument("--source", type=Path, action="append", default=[], help="Source folder to import (repeatable).")
    parser.add_argument("--reorganize-existing", action="store_true", help="Move loose orphan entities into sections.")
    parser.add_argument("--replace-examples", action="store_true", help="Remove starter example-* sections once real entities exist.")
    parser.add_argument("--dry-run", action="store_true", help="Preview organization without writing catalog files.")
    args = parser.parse_args()
    sync_bridge(args.target, args.config_path)

    if args.organize or args.discover or args.source or args.reorganize_existing:
        import organize_catalog

        discover_flag = args.discover or (not args.source and not args.reorganize_existing)
        rep = organize_catalog.organize(
            root=MATRIX_ROOT,
            sources=args.source,
            discover=discover_flag,
            reorganize_existing=args.reorganize_existing,
            replace_examples=args.replace_examples,
            dry_run=args.dry_run,
        )
        mode = "DRY-RUN" if rep["dry_run"] else "APPLIED"
        print(
            f"[ARCHITECT ORGANIZER | {mode}] allocated={len(rep['allocated'])} | "
            f"skipped_existing={len(rep['skipped_existing'])} | "
            f"blocked_by_neo={len(rep['blocked_by_neo'])}"
        )
    else:
        print("Tip: run `python scripts/organize_catalog.py --discover --dry-run` to preview automatic section organization.")


if __name__ == "__main__":
    main()
