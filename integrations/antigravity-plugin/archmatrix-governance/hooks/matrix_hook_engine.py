#!/usr/bin/env python3
"""
Portable Level 0-3 lifecycle hook engine for the ARCHMATRIX Governance Bridge.

Facade module that re-exports all functionality from submodules:
  neo_detectors  -- detection layer (secrets, PII, injection, unicode)
  matrix_paths   -- path resolution and registry
  hook_dispatch  -- event handlers and orchestration

This module preserves the original CLI interface:
  python matrix_hook_engine.py <event> [args] < stdin
"""

from __future__ import annotations

import json
import sys

# Dual-mode imports: relative when run as package, absolute when run as __main__
try:
    from .neo_detectors import (
        SECRET_RE, PROMPT_INJECTION_RE,
        CARD_CANDIDATE_RE, CPF_CANDIDATE_RE, SSN_RE, IBAN_CANDIDATE_RE,
        _CONFUSABLES_TABLE,
        NEO_EVOLUTION_CMD_RE, NESTED_QUANTIFIER_RE, BACKREFERENCE_RE,
        LEARNED_KIND_FLAGS,
        _INVISIBLE_NON_ZWJ_RE, _ZWJ_RE, _TAG_SMUGGLING_RE, _BIDI_RE,
        INVISIBLE_CHARS, BIDI_CONTROL_CHARS,
        _LEARNED_CACHE,
        DESTRUCTIVE_PLUGIN_RE,
        _iter_strings,
        _luhn_valid, _cpf_valid, _iban_valid,
        detect_unicode_obfuscation, strip_invisible_chars, normalize_for_injection_scan,
        neo_pii_hit, redact_pii,
        get_neo_failure_mode,
        load_learned_signatures,
        _match_builtin_or_learned,
        neo_secret_hit, neo_injection_hit, neo_destructive_hit, redact_secrets,
        record_neo_incident,
        utc_now,
        read_json_safe,
        append_jsonl_safe,
    )
    from .matrix_paths import (
        WRITE_EDIT_TOOLS, WRITE_EDIT_NAME_HINTS, SHELL_TOOLS,
        CONTROLLER_GUIDELINES,
        SCOPED_PKG_RE, CORE_SHELL_WRITE_RE,
        _DANGEROUS_SYSTEM_RE,
        L4_ENTITY_PATH_RE, L4_SHELL_DELETE_RE, L4_LIFECYCLE_TOOLS,
        PATCH_TARGET_RE,
        _validate_git_root,
        resolve_matrix_root, get_plugin_data_dir,
        norm_path_posix, resolve_candidate_path,
        is_in_matrix_core, is_orphan_matrix_entity_path, is_in_matrix_entities,
        _extract_entity_rel_path, _flag_smith_target,
        extract_candidate_paths,
        fold_accents, tokenize,
        _REGISTRY_CACHE, _read_registry_cached,
        TRIAGE_STOPWORDS,
        write_json_safe,
        is_write_edit_tool, is_shell_tool,
        _shell_cmd_references_core, _is_dangerous_system_cmd,
        resolve_active_workspace_dir, _normalize_fs_path_key,
    )
    from .hook_dispatch import (
        STOP_ERROR_PROMPT_HINTS,
        TANK_COLLECTOR_PRUNE_DIRS, TANK_COLLECTION_HINTS,
        DEFAULT_CONTEXT_BUDGET_TOKENS, STANDARD_COMPACT_PCT, LARGE_TASK_COMPACT_PCT,
        MAX_VERIFICATION_LOOP, LARGE_TASK_HINTS,
        _estimate_project_footprint,
        load_session_state, check_enforcement_inventory,
        EXT_TOKEN_HINTS, BILINGUAL_SYNONYMS,
        MAX_PARALLEL_TRACKS, PARALLEL_INTENT_HINTS, MIN_TRIAGE_SCORE,
        GENERIC_ALIAS_VERBS,
        SKILLSPECTOR_TRIGGER_HINTS, UNSLOP_TRIGGER_HINTS,
        RECOMMENDED_SKILL_TRIGGER_RULES,
        _expand_prompt_tokens, _match_prompt_domains,
        resolve_active_framework_skills,
        detect_parallel_tracks,
        oracle_triage,
        _match_comms_hints,
        tank_communication_brief,
        assess_tank_collector_dispatch,
        assess_model_tier_and_compaction,
        find_previous_workspace_conversation, build_handoff_directive,
        TWINS_CONTEXT_PCT_THRESHOLD, TWINS_LONG_PROMPT_CHARS,
        TWINS_DEFAULT_COOLDOWN_MINUTES,
        TWINS_EXPLICIT_HINTS, TWINS_HEAVY_TASK_HINTS,
        TWINS_EMBED_HINTS, TWINS_RERANK_HINTS, TWINS_LONG_HINTS,
        TWINS_REASONING_HINTS, TWINS_CREATIVE_HINTS,
        TWINS_QUOTA_ERROR_RE, TWINS_USAGE_RE,
        _resolve_twins_user_catalog_path,
        _load_twins_provider_catalog,
        _load_twins_integrated_agents,
        _classify_twins_activity,
        _provider_has_available_tokens,
        assess_twins_model_routing,
        build_oracle_twins_inventory,
        oracle_select_best_model,
        _extract_mcp_invocation,
        _record_twins_provider_usage,
        scan_tool_output,
        scan_exit_transcript,
        _append_morpheus_neo_hint,
        handle_session_start,
        handle_pre_invocation,
        handle_pre_tool_use,
        handle_post_tool_use,
        handle_stop,
    )
except ImportError:
    from neo_detectors import (
        SECRET_RE, PROMPT_INJECTION_RE,
        CARD_CANDIDATE_RE, CPF_CANDIDATE_RE, SSN_RE, IBAN_CANDIDATE_RE,
        _CONFUSABLES_TABLE,
        NEO_EVOLUTION_CMD_RE, NESTED_QUANTIFIER_RE, BACKREFERENCE_RE,
        LEARNED_KIND_FLAGS,
        _INVISIBLE_NON_ZWJ_RE, _ZWJ_RE, _TAG_SMUGGLING_RE, _BIDI_RE,
        INVISIBLE_CHARS, BIDI_CONTROL_CHARS,
        _LEARNED_CACHE,
        DESTRUCTIVE_PLUGIN_RE,
        _iter_strings,
        _luhn_valid, _cpf_valid, _iban_valid,
        detect_unicode_obfuscation, strip_invisible_chars, normalize_for_injection_scan,
        neo_pii_hit, redact_pii,
        get_neo_failure_mode,
        load_learned_signatures,
        _match_builtin_or_learned,
        neo_secret_hit, neo_injection_hit, neo_destructive_hit, redact_secrets,
        record_neo_incident,
        utc_now,
        read_json_safe,
        append_jsonl_safe,
    )
    from matrix_paths import (
        WRITE_EDIT_TOOLS, WRITE_EDIT_NAME_HINTS, SHELL_TOOLS,
        CONTROLLER_GUIDELINES,
        SCOPED_PKG_RE, CORE_SHELL_WRITE_RE,
        _DANGEROUS_SYSTEM_RE,
        L4_ENTITY_PATH_RE, L4_SHELL_DELETE_RE, L4_LIFECYCLE_TOOLS,
        PATCH_TARGET_RE,
        _validate_git_root,
        resolve_matrix_root, get_plugin_data_dir,
        norm_path_posix, resolve_candidate_path,
        is_in_matrix_core, is_orphan_matrix_entity_path, is_in_matrix_entities,
        _extract_entity_rel_path, _flag_smith_target,
        extract_candidate_paths,
        fold_accents, tokenize,
        _REGISTRY_CACHE, _read_registry_cached,
        TRIAGE_STOPWORDS,
        write_json_safe,
        is_write_edit_tool, is_shell_tool,
        _shell_cmd_references_core, _is_dangerous_system_cmd,
        resolve_active_workspace_dir, _normalize_fs_path_key,
    )
    from hook_dispatch import (
        STOP_ERROR_PROMPT_HINTS,
        TANK_COLLECTOR_PRUNE_DIRS, TANK_COLLECTION_HINTS,
        DEFAULT_CONTEXT_BUDGET_TOKENS, STANDARD_COMPACT_PCT, LARGE_TASK_COMPACT_PCT,
        MAX_VERIFICATION_LOOP, LARGE_TASK_HINTS,
        _estimate_project_footprint,
        load_session_state, check_enforcement_inventory,
        EXT_TOKEN_HINTS, BILINGUAL_SYNONYMS,
        MAX_PARALLEL_TRACKS, PARALLEL_INTENT_HINTS, MIN_TRIAGE_SCORE,
        GENERIC_ALIAS_VERBS,
        SKILLSPECTOR_TRIGGER_HINTS, UNSLOP_TRIGGER_HINTS,
        RECOMMENDED_SKILL_TRIGGER_RULES,
        _expand_prompt_tokens, _match_prompt_domains,
        resolve_active_framework_skills,
        detect_parallel_tracks,
        oracle_triage,
        _match_comms_hints,
        tank_communication_brief,
        assess_tank_collector_dispatch,
        assess_model_tier_and_compaction,
        find_previous_workspace_conversation, build_handoff_directive,
        TWINS_CONTEXT_PCT_THRESHOLD, TWINS_LONG_PROMPT_CHARS,
        TWINS_DEFAULT_COOLDOWN_MINUTES,
        TWINS_EXPLICIT_HINTS, TWINS_HEAVY_TASK_HINTS,
        TWINS_EMBED_HINTS, TWINS_RERANK_HINTS, TWINS_LONG_HINTS,
        TWINS_REASONING_HINTS, TWINS_CREATIVE_HINTS,
        TWINS_QUOTA_ERROR_RE, TWINS_USAGE_RE,
        _resolve_twins_user_catalog_path,
        _load_twins_provider_catalog,
        _load_twins_integrated_agents,
        _classify_twins_activity,
        _provider_has_available_tokens,
        assess_twins_model_routing,
        build_oracle_twins_inventory,
        oracle_select_best_model,
        _extract_mcp_invocation,
        _record_twins_provider_usage,
        scan_tool_output,
        scan_exit_transcript,
        _append_morpheus_neo_hint,
        handle_session_start,
        handle_pre_invocation,
        handle_pre_tool_use,
        handle_post_tool_use,
        handle_stop,
    )

def parse_output_format(argv: list[str]) -> str:
    fmt = "antigravity"
    idx = 2
    while idx < len(argv):
        arg = argv[idx].strip()
        if arg == "--format" and idx + 1 < len(argv):
            fmt = argv[idx + 1].strip().lower()
            idx += 2
            continue
        if arg.startswith("--format="):
            fmt = arg.split("=", 1)[1].strip().lower()
        idx += 1
    return fmt if fmt in ("antigravity", "claude") else "antigravity"


def normalize_claude_payload(event: str, payload: dict[str, Any]) -> dict[str, Any]:
    norm = dict(payload)
    if "conversationId" not in norm and "session_id" in norm:
        norm["conversationId"] = norm["session_id"]
    if "lastUserInput" not in norm and "prompt" in norm:
        norm["lastUserInput"] = norm["prompt"]
    if "transcriptPath" not in norm and "transcript_path" in norm:
        norm["transcriptPath"] = norm["transcript_path"]

    if event in ("pre-tool-use", "post-tool-use") and "toolCall" not in norm and "tool_name" in norm:
        raw_name = str(norm.get("tool_name") or "")
        tool_input = norm.get("tool_input") if isinstance(norm.get("tool_input"), dict) else {}
        mapped_args: dict[str, Any] = dict(tool_input)
        if raw_name == "Bash":
            mapped_name = "run_command"
            mapped_args["CommandLine"] = str(tool_input.get("command") or "")
        elif raw_name == "Write":
            mapped_name = "write_file"
            mapped_args["Path"] = str(tool_input.get("file_path") or "")
            if "content" in tool_input:
                mapped_args["Content"] = tool_input["content"]
        elif raw_name in ("Edit", "MultiEdit"):
            mapped_name = "edit_file"
            mapped_args["Path"] = str(tool_input.get("file_path") or "")
        else:
            mapped_name = raw_name
        norm["toolCall"] = {"name": mapped_name, "args": mapped_args}

        if event == "post-tool-use" and "error" not in norm:
            tr = norm.get("tool_response")
            if isinstance(tr, dict):
                if tr.get("error"):
                    norm["error"] = str(tr["error"])
                elif tr.get("is_error") and tr.get("stderr"):
                    norm["error"] = str(tr["stderr"])
            elif isinstance(tr, str) and tr.lower().startswith("error"):
                norm["error"] = tr

    if event == "stop":
        if "continuationActive" not in norm and "stop_hook_active" in norm:
            norm["continuationActive"] = bool(norm["stop_hook_active"])
        norm.setdefault("terminationReason", "NO_TOOL_CALL")
        norm.setdefault("fullyIdle", True)

    return norm


def format_claude_result(event: str, result: dict[str, Any]) -> dict[str, Any]:
    if event == "session-start":
        steps = result.get("injectSteps")
        if isinstance(steps, list) and steps:
            msg = steps[0].get("systemMessage", {}).get("systemMessage", "")
            if msg:
                return {
                    "hookSpecificOutput": {
                        "hookEventName": "SessionStart",
                        "additionalContext": msg,
                    }
                }
        return {}

    if event == "pre-invocation":
        steps = result.get("injectSteps")
        if isinstance(steps, list) and steps:
            msg = steps[0].get("systemMessage", {}).get("systemMessage", "")
            if msg:
                return {
                    "hookSpecificOutput": {
                        "hookEventName": "UserPromptSubmit",
                        "additionalContext": msg,
                    }
                }
        return {}

    if event == "pre-tool-use":
        decision = result.get("decision")
        if decision in ("deny", "ask"):
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PreToolUse",
                    "permissionDecision": decision,
                    "permissionDecisionReason": result.get("reason", ""),
                }
            }
        return {}

    if event == "post-tool-use":
        steps = result.get("injectSteps")
        if isinstance(steps, list) and steps:
            msg = steps[0].get("systemMessage", {}).get("systemMessage", "")
            if msg:
                return {
                    "hookSpecificOutput": {
                        "hookEventName": "PostToolUse",
                        "additionalContext": msg,
                    }
                }
        return {}

    if event == "stop":
        if result.get("decision") in ("continue", "deny"):
            return {
                "decision": "block",
                "reason": result.get("reason", ""),
            }
        return {}

    return {}


def main() -> int:
    if hasattr(sys.stdin, "reconfigure"):
        sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    if len(sys.argv) < 2:
        print("{}")
        return 0

    event = sys.argv[1].strip().lower()
    output_format = parse_output_format(sys.argv)
    malformed_stdin = False
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        malformed_stdin = True
        payload = {}

    if output_format == "claude" and isinstance(payload, dict) and not malformed_stdin:
        payload = normalize_claude_payload(event, payload)

    data_dir = get_plugin_data_dir()
    matrix_root = resolve_matrix_root(payload if isinstance(payload, dict) else {})
    failure_mode = get_neo_failure_mode(matrix_root)
    if malformed_stdin:
        append_jsonl_safe(
            data_dir / "tank_audit.jsonl",
            {
                "ts": utc_now(),
                "event": "MalformedPayload",
                "hookEvent": event,
                "conversationId": "default",
            },
        )
        if event == "pre-tool-use":
            result: dict[str, Any] = {
                "decision": "deny" if failure_mode == "closed" else "ask",
                "reason": "[NEO/KEYMASTER FAIL-SAFE] Payload JSON malformado na entrada padrão; confirme manualmente antes de executar.",
            }
        else:
            result = {}
    else:
        try:
            if event == "session-start":
                result = handle_session_start(payload, data_dir, matrix_root)
            elif event == "pre-invocation":
                result = handle_pre_invocation(payload, data_dir, matrix_root)
            elif event == "pre-tool-use":
                result = handle_pre_tool_use(payload, data_dir, matrix_root)
            elif event == "post-tool-use":
                result = handle_post_tool_use(payload, data_dir, matrix_root)
            elif event == "stop":
                result = handle_stop(payload, data_dir, matrix_root)
            else:
                result = {}
        except Exception as exc:
            append_jsonl_safe(
                data_dir / "tank_audit.jsonl",
                {
                    "ts": utc_now(),
                    "event": "HookEngineError",
                    "hookEvent": event,
                    "errorType": type(exc).__name__,
                },
            )
            if event == "pre-tool-use":
                result = {
                    "decision": "deny" if failure_mode == "closed" else "ask",
                    "reason": "[NEO/KEYMASTER FAIL-SAFE] Erro interno no motor de governança; confirme manualmente antes de executar a ferramenta.",
                }
            else:
                result = {}

    if output_format == "claude":
        result = format_claude_result(event, result)

    print(json.dumps(result, ensure_ascii=True))
    return 0



# Explicit re-exports for validator compatibility
SECRET_RE = SECRET_RE
PROMPT_INJECTION_RE = PROMPT_INJECTION_RE
CARD_CANDIDATE_RE = CARD_CANDIDATE_RE
CPF_CANDIDATE_RE = CPF_CANDIDATE_RE
SSN_RE = SSN_RE
IBAN_CANDIDATE_RE = IBAN_CANDIDATE_RE
_CONFUSABLES_TABLE = _CONFUSABLES_TABLE
NEO_EVOLUTION_CMD_RE = NEO_EVOLUTION_CMD_RE
NESTED_QUANTIFIER_RE = NESTED_QUANTIFIER_RE
BACKREFERENCE_RE = BACKREFERENCE_RE
LEARNED_KIND_FLAGS = LEARNED_KIND_FLAGS
_INVISIBLE_NON_ZWJ_RE = _INVISIBLE_NON_ZWJ_RE
_ZWJ_RE = _ZWJ_RE
_TAG_SMUGGLING_RE = _TAG_SMUGGLING_RE
_BIDI_RE = _BIDI_RE
INVISIBLE_CHARS = INVISIBLE_CHARS
BIDI_CONTROL_CHARS = BIDI_CONTROL_CHARS
_LEARNED_CACHE = _LEARNED_CACHE
DESTRUCTIVE_PLUGIN_RE = DESTRUCTIVE_PLUGIN_RE
_iter_strings = _iter_strings
_luhn_valid = _luhn_valid
_cpf_valid = _cpf_valid
_iban_valid = _iban_valid
detect_unicode_obfuscation = detect_unicode_obfuscation
strip_invisible_chars = strip_invisible_chars
normalize_for_injection_scan = normalize_for_injection_scan
neo_pii_hit = neo_pii_hit
redact_pii = redact_pii
get_neo_failure_mode = get_neo_failure_mode
load_learned_signatures = load_learned_signatures
_match_builtin_or_learned = _match_builtin_or_learned
neo_secret_hit = neo_secret_hit
neo_injection_hit = neo_injection_hit
neo_destructive_hit = neo_destructive_hit
redact_secrets = redact_secrets
record_neo_incident = record_neo_incident
utc_now = utc_now
read_json_safe = read_json_safe
append_jsonl_safe = append_jsonl_safe
WRITE_EDIT_TOOLS = WRITE_EDIT_TOOLS
WRITE_EDIT_NAME_HINTS = WRITE_EDIT_NAME_HINTS
SHELL_TOOLS = SHELL_TOOLS
CONTROLLER_GUIDELINES = CONTROLLER_GUIDELINES
SCOPED_PKG_RE = SCOPED_PKG_RE
CORE_SHELL_WRITE_RE = CORE_SHELL_WRITE_RE
_DANGEROUS_SYSTEM_RE = _DANGEROUS_SYSTEM_RE
L4_ENTITY_PATH_RE = L4_ENTITY_PATH_RE
L4_SHELL_DELETE_RE = L4_SHELL_DELETE_RE
L4_LIFECYCLE_TOOLS = L4_LIFECYCLE_TOOLS
PATCH_TARGET_RE = PATCH_TARGET_RE
_validate_git_root = _validate_git_root
resolve_matrix_root = resolve_matrix_root
get_plugin_data_dir = get_plugin_data_dir
norm_path_posix = norm_path_posix
resolve_candidate_path = resolve_candidate_path
is_in_matrix_core = is_in_matrix_core
is_orphan_matrix_entity_path = is_orphan_matrix_entity_path
is_in_matrix_entities = is_in_matrix_entities
_extract_entity_rel_path = _extract_entity_rel_path
_flag_smith_target = _flag_smith_target
extract_candidate_paths = extract_candidate_paths
fold_accents = fold_accents
tokenize = tokenize
_REGISTRY_CACHE = _REGISTRY_CACHE
_read_registry_cached = _read_registry_cached
TRIAGE_STOPWORDS = TRIAGE_STOPWORDS
write_json_safe = write_json_safe
is_write_edit_tool = is_write_edit_tool
is_shell_tool = is_shell_tool
_shell_cmd_references_core = _shell_cmd_references_core
_is_dangerous_system_cmd = _is_dangerous_system_cmd
resolve_active_workspace_dir = resolve_active_workspace_dir
_normalize_fs_path_key = _normalize_fs_path_key
STOP_ERROR_PROMPT_HINTS = STOP_ERROR_PROMPT_HINTS
TANK_COLLECTOR_PRUNE_DIRS = TANK_COLLECTOR_PRUNE_DIRS
TANK_COLLECTION_HINTS = TANK_COLLECTION_HINTS
DEFAULT_CONTEXT_BUDGET_TOKENS = DEFAULT_CONTEXT_BUDGET_TOKENS
STANDARD_COMPACT_PCT = STANDARD_COMPACT_PCT
LARGE_TASK_COMPACT_PCT = LARGE_TASK_COMPACT_PCT
MAX_VERIFICATION_LOOP = MAX_VERIFICATION_LOOP
LARGE_TASK_HINTS = LARGE_TASK_HINTS
_estimate_project_footprint = _estimate_project_footprint
load_session_state = load_session_state
check_enforcement_inventory = check_enforcement_inventory
EXT_TOKEN_HINTS = EXT_TOKEN_HINTS
BILINGUAL_SYNONYMS = BILINGUAL_SYNONYMS
MAX_PARALLEL_TRACKS = MAX_PARALLEL_TRACKS
PARALLEL_INTENT_HINTS = PARALLEL_INTENT_HINTS
MIN_TRIAGE_SCORE = MIN_TRIAGE_SCORE
GENERIC_ALIAS_VERBS = GENERIC_ALIAS_VERBS
SKILLSPECTOR_TRIGGER_HINTS = SKILLSPECTOR_TRIGGER_HINTS
UNSLOP_TRIGGER_HINTS = UNSLOP_TRIGGER_HINTS
RECOMMENDED_SKILL_TRIGGER_RULES = RECOMMENDED_SKILL_TRIGGER_RULES
_expand_prompt_tokens = _expand_prompt_tokens
_match_prompt_domains = _match_prompt_domains
resolve_active_framework_skills = resolve_active_framework_skills
detect_parallel_tracks = detect_parallel_tracks
oracle_triage = oracle_triage
_match_comms_hints = _match_comms_hints
tank_communication_brief = tank_communication_brief
assess_tank_collector_dispatch = assess_tank_collector_dispatch
assess_model_tier_and_compaction = assess_model_tier_and_compaction
find_previous_workspace_conversation = find_previous_workspace_conversation
build_handoff_directive = build_handoff_directive
TWINS_CONTEXT_PCT_THRESHOLD = TWINS_CONTEXT_PCT_THRESHOLD
TWINS_LONG_PROMPT_CHARS = TWINS_LONG_PROMPT_CHARS
TWINS_DEFAULT_COOLDOWN_MINUTES = TWINS_DEFAULT_COOLDOWN_MINUTES
TWINS_EXPLICIT_HINTS = TWINS_EXPLICIT_HINTS
TWINS_HEAVY_TASK_HINTS = TWINS_HEAVY_TASK_HINTS
TWINS_EMBED_HINTS = TWINS_EMBED_HINTS
TWINS_RERANK_HINTS = TWINS_RERANK_HINTS
TWINS_LONG_HINTS = TWINS_LONG_HINTS
TWINS_REASONING_HINTS = TWINS_REASONING_HINTS
TWINS_CREATIVE_HINTS = TWINS_CREATIVE_HINTS
TWINS_QUOTA_ERROR_RE = TWINS_QUOTA_ERROR_RE
TWINS_USAGE_RE = TWINS_USAGE_RE
_resolve_twins_user_catalog_path = _resolve_twins_user_catalog_path
_load_twins_provider_catalog = _load_twins_provider_catalog
_load_twins_integrated_agents = _load_twins_integrated_agents
_classify_twins_activity = _classify_twins_activity
_provider_has_available_tokens = _provider_has_available_tokens
assess_twins_model_routing = assess_twins_model_routing
build_oracle_twins_inventory = build_oracle_twins_inventory
oracle_select_best_model = oracle_select_best_model
_extract_mcp_invocation = _extract_mcp_invocation
_record_twins_provider_usage = _record_twins_provider_usage
scan_tool_output = scan_tool_output
scan_exit_transcript = scan_exit_transcript
_append_morpheus_neo_hint = _append_morpheus_neo_hint
handle_session_start = handle_session_start
handle_pre_invocation = handle_pre_invocation
handle_pre_tool_use = handle_pre_tool_use
handle_post_tool_use = handle_post_tool_use
handle_stop = handle_stop

if __name__ == "__main__":
    sys.exit(main())
