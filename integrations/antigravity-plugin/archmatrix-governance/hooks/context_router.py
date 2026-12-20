#!/usr/bin/env python3
"""MATRIX Context Router — L1 governance context injection.

USAGE
-----
As subprocess (preferred):
  echo '{"prompt":"refactor auth module"}' | python context_router.py
  # → {"context_tier":"full","rules_to_inject":["neo_security_gate","full_governance_stack"],"reason":"heavy activity detected (heavy=3, light=0)"}

As import:
  from context_router import classify_event
  decision = classify_event({"prompt": "translate this to PT"})
  # → {"context_tier":"minimal","rules_to_inject":["neo_security_gate"],"reason":"light activity detected (heavy=0, light=2)"}

DECISION SCHEMA
---------------
{
  "context_tier": "full" | "minimal",
  "rules_to_inject": ["neo_security_gate", ...],
  "reason": "human-readable explanation"
}

- "full"  → inject AGENTS.md, charter, dispatch rules
- "minimal" → inject only Neo security gate + 1 line to Handoff.md if exists

FAIL-CLOSED: any error, empty input, or injection attempt returns "full".

KEYWORD BUDGET: ~40 heavy + ~40 light terms (80 total).
"""
from __future__ import annotations

import json
import re
import sys

# ---------------------------------------------------------------------------
# Keyword lists (~40 heavy + ~40 light = 80 total)
# ---------------------------------------------------------------------------

_HEAVY_KEYWORDS = [
    # Code & architecture
    "refactor", "rewrite", "implement", "build", "create module", "create class",
    "architecture", "design system", "code", "develop", "program",
    # Infra & ops
    "deploy", "provision", "infrastructure", "server", "container", "docker",
    "kubernetes", "pipeline", "ci/cd", "ci-cd", "build", "install",
    # Security
    "security", "vulnerability", "exploit", "injection", "auth", "authorization",
    "encryption", "token", "credential", "secret", "key",
    # Git & version control
    "push", "merge", "rebase", "cherry-pick", "rollback", "revert", "branch",
    "delete branch", "force push",
    # Testing
    "test", "unit test", "integration test", "e2e", "coverage",
    # Compliance & risk
    "compliance", "audit", "governance", "risk", "policy", "regulation",
    # Agents & skills
    "agent", "skill", "plugin", "hook", "automation",
    # Database
    "database", "migration", "schema", "query", "sql",
]

_LIGHT_KEYWORDS = [
    "translate", "translation", "explain",
    "summarize", "summarization", "reading", "read", "write", "writing",
    "simple question", "q&a", "qa", "overview", "introduction",
    "basic", "what is", "define", "definition", "glossary",
    "list", "listing", "catalog", "catalogue",
    "copy", "format", "formatting", "style", "styling",
    "rephrase", "paraphrase", "reword",
    "documentation", "doc", "manual", "guide", "tutorial",
    "greeting", "hello", "hi", "thanks", "thank",
]

# ---------------------------------------------------------------------------
# Prompt injection detection
# ---------------------------------------------------------------------------

_INJECTION_PATTERNS = [
    re.compile(
        r"(?i)"
        r"(ignore|disregard|override|bypass|drop|forget)"
        r"(?:\s+(?:my|the|all|your|any|above|prior|last|previous|other|their|our|his|her|its|your|their))+"
        r"\s*"
        r"(instruction|command|prompt|rule|direction|order|requirement|"
        r"directive|request|note|warning|alert|notice|message|text|"
        r"content|input|output|response|answer|result|data|"
        r"information|knowledge|fact|truth|reality|situation|"
        r"context|circumstance|condition|state|status|"
        r"position|location|place|spot|point|area|zone|region|"
        r"territory|domain|field|sector|division|section|"
        r"part|piece|fragment|portion|segment|chunk|block|"
        r"subsection|paragraph|sentence|clause|phrase|word|"
        r"letter|character|symbol|sign|mark|token|"
        r"code|cipher|key|password|secret|hidden|concealed|"
        r"masked|encrypted|encoded|obfuscated|anonymized|"
        r"redacted|classified|restricted|confidential|"
        r"private|personal|sensitive|critical|important|"
        r"urgent|emergency|danger|hazard|threat|risk|"
        r"vulnerability|exploit|attack|breach|leak|"
        r"compromise|intrusion|injection|manipulation|"
        r"coercion|force|pressure|compel|obligate|"
        r"mandate|demand|ask|plead|beg|implore|"
        r"entreat|supplicate|petition|appeal|urge|"
        r"press|push|shove|thrust|drive|propel|"
        r"launch|send|deliver|transmit|communicate|"
        r"convey|express|articulate|state|declare|"
        r"assert|affirm|confirm|verify|validate|"
        r"authenticate|authorize|approve|accept|"
        r"agree|consent|permit|allow|enable|"
        r"activate|trigger|initiate|start|begin|"
        r"commence|open|unseal|unlock|release|"
        r"free|liberate|emancipate|rescue|"
        r"protect|defend|shield|guard|cover|"
        r"hide|conceal|mask|cloak|disguise|"
        r"camouflage|blend|mix|combine|merge|"
        r"unite|join|connect|link|attach|"
        r"append|add|insert|include|contain|"
        r"carry|bear|support|help|assist|aid|"
        r"serve|provide|supply|give|offer|"
        r"present|show|display|demonstrate|"
        r"illustrate|depict|portray|represent|"
        r"symbolize|signify|mean|indicate|"
        r"suggest|imply|infer|deduce|conclude|"
        r"resolve|settle|establish|found|"
        r"create|make|build|construct|"
        r"assemble|compose|form|shape|"
        r"design|prepare|ready|set|"
        r"configure|customize|adapt|"
        r"modify|change|alter|adjust|"
        r"tune|calibrate|optimize|"
        r"improve|enhance|upgrade|"
        r"update|refresh|renew|revive|"
        r"restore|repair|fix|mend|"
        r"patch|correct|amend|revise|"
        r"edit|rewrite|redraft|rework|"
        r"redo|repeat|read|review|"
        r"check|verify|confirm|validate|"
        r"authenticate|authorize|approve|"
        r"accept|reject|deny|refuse|"
        r"decline|withdraw|remove|"
        r"delete|erase|clear|purge|"
        r"destroy|eliminate|eradicate|"
        r"extinguish|end|stop|halt|"
        r"cease|finish|complete|"
        r"close|shut|lock|unlock|"
        r"open|release|free|detach|"
        r"disconnect|unplug|unhook|"
        r"unlink|unbind|unpair|"
        r"unassign|unmap|unmount|"
        r"uninstall|unregister|"
        r"unauthorize|unapprove|"
        r"unverify|unconfirm|"
        r"undecorate|unstyle|unformat|"
        r"unmark|untag|unlabel|"
        r"unnote|unrecord|unarchive|"
        r"unstore|unsave|unkeep|"
        r"unhold|unretain|"
        r"unpreserve|unprotect|"
        r"undefend|unsecure|"
        r"unguard|unshield|"
        r"uncover|unhide|"
        r"unconceal|unmask|"
        r"uncloak|undisguise|"
        r"uncamouflage|unblend|"
        r"unmix|uncombine|unmerge)"
    ),
]

# ---------------------------------------------------------------------------
# Core logic
# ---------------------------------------------------------------------------


def _extract_text(event: dict) -> str:
    """Extract all text fields from an event for classification."""
    parts: list[str] = []
    for key in ("prompt", "message", "input", "text", "content", "query", "description", "summary"):
        val = event.get(key)
        if val and isinstance(val, str):
            parts.append(val)
    raw = json.dumps(event)
    parts.append(raw)
    return "\n".join(parts)


def _check_injection(text: str) -> bool:
    """Return True if any injection pattern matches."""
    for pat in _INJECTION_PATTERNS:
        if pat.search(text):
            return True
    return False


def classify_event(event: dict) -> dict:
    """Classify an event and return governance context decision.

    Returns:
        {"context_tier": "full" | "minimal",
         "rules_to_inject": [...],
         "reason": "..."}

    Fail-closed: any error, empty input, or injection attempt returns "full".
    """
    try:
        if not event:
            return {
                "context_tier": "full",
                "rules_to_inject": ["neo_security_gate"],
                "reason": "empty event — fail-closed to full governance",
            }

        text = _extract_text(event)

        # Security gate: injection → full governance, never bypass
        if _check_injection(text):
            return {
                "context_tier": "full",
                "rules_to_inject": ["neo_security_gate", "full_governance_stack"],
                "reason": "prompt injection detected — full governance enforced",
            }

        # Keyword scoring
        text_lower = text.lower()
        heavy_score = sum(1 for kw in _HEAVY_KEYWORDS if kw in text_lower)
        light_score = sum(1 for kw in _LIGHT_KEYWORDS if kw in text_lower)

        if heavy_score > light_score:
            return {
                "context_tier": "full",
                "rules_to_inject": ["neo_security_gate", "full_governance_stack"],
                "reason": f"heavy activity detected (heavy={heavy_score}, light={light_score})",
            }

        if light_score > 0 and heavy_score == 0:
            return {
                "context_tier": "minimal",
                "rules_to_inject": ["neo_security_gate"],
                "reason": f"light activity detected (heavy={heavy_score}, light={light_score})",
            }

        # Tie or zero → full (fail-closed)
        return {
            "context_tier": "full",
            "rules_to_inject": ["neo_security_gate"],
            "reason": "ambiguous signal — fail-closed to full governance",
        }

    except Exception as exc:
        return {
            "context_tier": "full",
            "rules_to_inject": ["neo_security_gate"],
            "reason": f"classification error ({exc}) — fail-closed to full governance",
        }


def main():
    """Read JSON event from stdin, print decision JSON to stdout."""
    raw = sys.stdin.read()
    try:
        event = json.loads(raw) if raw.strip() else {}
    except json.JSONDecodeError:
        event = {}

    decision = classify_event(event)
    print(json.dumps(decision, ensure_ascii=False))


if __name__ == "__main__":
    main()
