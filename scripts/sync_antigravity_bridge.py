#!/usr/bin/env python3
"""
Synchronizes the portable Antigravity plugin (`archmatrix-governance`) into the
user's Antigravity plugins directory and records the local ARCHMATRIX root path
in `~/.archmatrix/config.json` so hooks work from any workspace on any OS.
"""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path

MATRIX_ROOT = Path(__file__).resolve().parent.parent
SRC_PLUGIN = MATRIX_ROOT / "integrations" / "antigravity-plugin" / "archmatrix-governance"
DEFAULT_DST_PLUGIN = Path.home() / ".gemini" / "config" / "plugins" / "archmatrix-governance"
DEFAULT_CONFIG_PATH = Path.home() / ".archmatrix" / "config.json"


def sync_bridge(dst_plugin: Path, config_path: Path) -> None:
    if not SRC_PLUGIN.is_dir():
        raise FileNotFoundError(f"Source bridge plugin not found: {SRC_PLUGIN}")

    dst_plugin.parent.mkdir(parents=True, exist_ok=True)
    if dst_plugin.exists():
        shutil.rmtree(dst_plugin)
    shutil.copytree(SRC_PLUGIN, dst_plugin)

    config_path.parent.mkdir(parents=True, exist_ok=True)
    config_path.write_text(
        json.dumps({"archmatrix_root": str(MATRIX_ROOT)}, indent=2) + "\n",
        encoding="utf-8",
    )

    installed_files = sorted(p.relative_to(dst_plugin) for p in dst_plugin.rglob("*") if p.is_file())
    print(f"Synced archmatrix-governance bridge to {dst_plugin} ({len(installed_files)} files)")
    print(f"Recorded ARCHMATRIX root in {config_path}: {MATRIX_ROOT}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Install/sync ARCHMATRIX Antigravity bridge.")
    parser.add_argument("--target", type=Path, default=DEFAULT_DST_PLUGIN)
    parser.add_argument("--config-path", type=Path, default=DEFAULT_CONFIG_PATH)
    args = parser.parse_args()
    sync_bridge(args.target, args.config_path)


if __name__ == "__main__":
    main()
