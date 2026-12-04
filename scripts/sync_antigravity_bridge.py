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
from pathlib import Path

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
    args = parser.parse_args()
    sync_bridge(args.target, args.config_path)


if __name__ == "__main__":
    main()
