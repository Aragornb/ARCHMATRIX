#!/usr/bin/env python3
"""
Context Router - Conditional governance context injection for the MATRIX Hook Engine.

INTEGRATION SPECIFICATION (for the hook engine dispatcher):
============================================================
After the modularization of matrix_hook_engine.py is complete, the engine's
pre-invocation path must call this router to decide how much governance context
to inject for the current turn.

Dispatch method (choose one):

  A) subprocess (recommended for isolation):
      proc = subprocess.run(
          [sys.executable,
           str(PLUGIN_ROOT / "hooks" / "context_router.py")],
          input=json.dumps(event_dict, ensure_ascii=False),
          text=True, capture_output=True, cwd=str(PLUGIN_ROOT),
      )
      decision = json.loads(proc.stdout)

  B) direct import (after modularization):
      from hooks.context_router import classify_event
      decision = classify_event(event_dict)

The engine must read the decision JSON and:
  - If context_tier == "full": inject the full governance stack
    (AGENTS.md, charter, dispatch rules) into the system prompt.
  - If context_tier == "minimal": inject only the Neo security gate
    (secrets/PII/injection detection - NEVER disabled) plus a single
    line pointing to Handoff.md if it exists in the workspace.

The decision JSON schema:
  {
    "context_tier": "full" | "minimal",
    "rules_to_inject": ["agents", "charter", "dispatch"] | ["neo_security"],
    "reason": "human-readable explanation"
  }

This router is stdlib-only, deterministic, and fail-closed:
  when in doubt, it returns "full" to avoid missing governance rules.
"""

from __future__ import annotations

import json
import re
import sys
