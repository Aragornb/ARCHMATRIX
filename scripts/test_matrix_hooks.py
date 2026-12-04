#!/usr/bin/env python3
"""
Deterministic test suite for the portable ARCHMATRIX Level 0-3 lifecycle hook engine.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

MATRIX_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_ROOT = MATRIX_ROOT / "integrations" / "antigravity-plugin" / "archmatrix-governance"
HOOK_SCRIPT = PLUGIN_ROOT / "hooks" / "matrix_hook_engine.py"


def run_hook(event: str, payload: dict, plugin_data: Path) -> dict:
    env = os.environ.copy()
    env["PLUGIN_DATA"] = str(plugin_data)
    env["ARCHMATRIX_ROOT"] = str(MATRIX_ROOT)
    proc = subprocess.run(
        [sys.executable, str(HOOK_SCRIPT), event],
        input=json.dumps(payload, ensure_ascii=False),
        text=True,
        capture_output=True,
        cwd=str(PLUGIN_ROOT),
        env=env,
        check=True,
    )
    out = proc.stdout.strip()
    return json.loads(out) if out else {}


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        data_dir = Path(tmp)

        # 1. PreInvocation: Niobe triage (data-quality-checklist) + deduplication
        p1 = {
            "conversationId": "conv-test-1",
            "lastUserInput": "Auditar schema e data quality checklist do dataset",
            "hookEventName": "PreInvocation",
            "cwd": str(MATRIX_ROOT),
        }
        r1 = run_hook("pre-invocation", p1, data_dir)
        msg1 = r1["injectSteps"][0]["systemMessage"]["systemMessage"]
        assert "domain=niobe" in msg1, f"Expected niobe triage, got: {msg1}"
        assert "example-data-analytics" in msg1, f"Expected example-data-analytics section, got: {msg1}"

        r1_dup = run_hook("pre-invocation", p1, data_dir)
        assert r1_dup == {}, f"Expected deduplicated empty dict, got: {r1_dup}"

        # 2. PreInvocation: Cypher triage (clean-code-review / software-engineer)
        p2 = {
            "conversationId": "conv-test-2",
            "lastUserInput": "Fazer refactor e clean code review da API com testes",
            "hookEventName": "PreInvocation",
            "cwd": str(MATRIX_ROOT),
        }
        r2 = run_hook("pre-invocation", p2, data_dir)
        msg2 = r2["injectSteps"][0]["systemMessage"]["systemMessage"]
        assert "domain=cypher" in msg2, f"Expected cypher triage, got: {msg2}"
        assert "example-software-engineering" in msg2, f"Expected example-software-engineering, got: {msg2}"

        # 3. PreInvocation: Merovingian triage (visual-direction-brief)
        p3 = {
            "conversationId": "conv-test-3",
            "lastUserInput": "Definir visual direction brief, typography e brand layout",
            "hookEventName": "PreInvocation",
            "cwd": str(MATRIX_ROOT),
        }
        r3 = run_hook("pre-invocation", p3, data_dir)
        msg3 = r3["injectSteps"][0]["systemMessage"]["systemMessage"]
        assert "domain=merovingian" in msg3, f"Expected merovingian triage, got: {msg3}"
        assert "example-creative-design" in msg3, f"Expected example-creative-design, got: {msg3}"

        # 4. PreInvocation: Neo secret alert (synthetic token constructed dynamically)
        synthetic_secret = "sk-" + ("X" * 24)
        p4 = {
            "conversationId": "conv-test-4",
            "lastUserInput": f"Use esta chave {synthetic_secret}",
            "hookEventName": "PreInvocation",
            "cwd": str(MATRIX_ROOT),
        }
        r4 = run_hook("pre-invocation", p4, data_dir)
        msg4 = r4["injectSteps"][0]["systemMessage"]["systemMessage"]
        assert "[NEO LEVEL 0 ALERT]" in msg4, f"Expected Neo alert, got: {msg4}"

        # 5. PreToolUse: Neo blocks writing synthetic secret
        t_secret = run_hook(
            "pre-tool-use",
            {
                "conversationId": "conv-test-5",
                "lastUserInput": "Salvar config",
                "toolCall": {
                    "id": "t1",
                    "name": "write_file",
                    "args": {"Path": "tmp/out.txt", "Content": synthetic_secret},
                },
            },
            data_dir,
        )
        assert t_secret.get("decision") == "deny", f"Expected Neo deny, got: {t_secret}"

        # 6. PreToolUse: Keymaster asks confirmation before editing core/ without clearance keyword
        t_core = run_hook(
            "pre-tool-use",
            {
                "conversationId": "conv-test-5",
                "lastUserInput": "Ajustar texto qualquer",
                "toolCall": {
                    "id": "t2",
                    "name": "edit_file",
                    "args": {"Path": str(MATRIX_ROOT / "core" / "level-0-security" / "neo.md")},
                },
            },
            data_dir,
        )
        assert t_core.get("decision") == "ask", f"Expected Keymaster ask, got: {t_core}"

        # 7. PreToolUse: Trinity + Architect block orphan skill outside section
        t_orphan = run_hook(
            "pre-tool-use",
            {
                "conversationId": "conv-test-5",
                "lastUserInput": "Criar skill",
                "toolCall": {
                    "id": "t3",
                    "name": "write_file",
                    "args": {"Path": str(MATRIX_ROOT / "plugins" / "skill-999" / "SKILL.md")},
                },
            },
            data_dir,
        )
        assert t_orphan.get("decision") == "deny", f"Expected Trinity+Architect deny, got: {t_orphan}"

        # 8. PreToolUse: normal write allowed
        t_ok = run_hook(
            "pre-tool-use",
            {
                "conversationId": "conv-test-5",
                "lastUserInput": "Atualizar README",
                "toolCall": {
                    "id": "t4",
                    "name": "edit_file",
                    "args": {"Path": str(MATRIX_ROOT / "README.md")},
                },
            },
            data_dir,
        )
        assert t_ok.get("decision") == "allow", f"Expected allow, got: {t_ok}"

        # 9. PostToolUse + Stop: editing plugins/ without validate_matrix.py triggers Bugs+Architect continue
        run_hook(
            "post-tool-use",
            {
                "conversationId": "conv-test-6",
                "stepIdx": 1,
                "toolCall": {
                    "id": "t5",
                    "name": "edit_file",
                    "args": {
                        "Path": str(
                            MATRIX_ROOT
                            / "plugins"
                            / "example-software-engineering"
                            / "skill-002"
                            / "manifest.json"
                        )
                    },
                },
            },
            data_dir,
        )
        s_pending = run_hook(
            "stop",
            {
                "conversationId": "conv-test-6",
                "terminationReason": "NO_TOOL_CALL",
                "fullyIdle": True,
                "continuationActive": False,
                "lastUserInput": "Atualizar skill-002",
                "cwd": str(MATRIX_ROOT),
            },
            data_dir,
        )
        assert s_pending.get("decision") == "continue", f"Expected Stop continue, got: {s_pending}"
        assert "[BUGS + ARCHITECT]" in s_pending.get("reason", "")

        s_loop_guard = run_hook(
            "stop",
            {
                "conversationId": "conv-test-6",
                "terminationReason": "NO_TOOL_CALL",
                "fullyIdle": True,
                "continuationActive": True,
                "lastUserInput": "Atualizar skill-002",
                "cwd": str(MATRIX_ROOT),
            },
            data_dir,
        )
        assert s_loop_guard == {}, f"Expected empty dict on continuationActive=True, got: {s_loop_guard}"

        # 10. PostToolUse error -> Bugs feedback queue + Morpheus stop prompt
        run_hook(
            "post-tool-use",
            {
                "conversationId": "conv-test-7",
                "stepIdx": 2,
                "error": "exit status 1: syntax error",
                "toolCall": {"id": "t6", "name": "run_command", "args": {"CommandLine": "python foo.py"}},
            },
            data_dir,
        )
        s_err = run_hook(
            "stop",
            {
                "conversationId": "conv-test-7",
                "terminationReason": "NO_TOOL_CALL",
                "fullyIdle": True,
                "continuationActive": False,
                "lastUserInput": "Corrigir erro no script",
                "cwd": str(MATRIX_ROOT),
            },
            data_dir,
        )
        assert s_err.get("decision") == "continue" and "[MORPHEUS + BUGS]" in s_err.get("reason", ""), (
            f"Expected Morpheus+Bugs continue, got: {s_err}"
        )

        assert (data_dir / "tank_audit.jsonl").exists()
        assert (data_dir / "bugs_feedback_queue.jsonl").exists()

        # 11. Stop Exit Gate (Neo Level 0): secret leaked in transcriptPath triggers block
        transcript_file = data_dir / "transcript.jsonl"
        synthetic_gh_token = "ghp_" + ("Z" * 36)
        transcript_file.write_text(
            json.dumps({"role": "assistant", "text": f"token={synthetic_gh_token}"}) + "\n",
            encoding="utf-8",
        )
        s_exit_block = run_hook(
            "stop",
            {
                "conversationId": "conv-test-8",
                "terminationReason": "NO_TOOL_CALL",
                "fullyIdle": True,
                "continuationActive": False,
                "transcriptPath": str(transcript_file),
                "lastUserInput": "Gerar resumo",
                "cwd": str(MATRIX_ROOT),
            },
            data_dir,
        )
        assert s_exit_block.get("decision") == "continue", f"Expected Neo exit gate continue, got: {s_exit_block}"
        assert "[NEO NÍVEL 0 — PORTÃO DE SAÍDA]" in s_exit_block.get("reason", ""), (
            f"Expected Neo exit gate reason, got: {s_exit_block}"
        )

        # 12. PreToolUse: path traversal & relative path into core/ cannot bypass Keymaster
        for bad_core_path in (
            str(MATRIX_ROOT / "README.md" / ".." / "core" / "level-0-security" / "neo.md"),
            "core/level-0-security/neo.md",
        ):
            t_core_bypass = run_hook(
                "pre-tool-use",
                {
                    "conversationId": "conv-test-9",
                    "cwd": str(MATRIX_ROOT),
                    "lastUserInput": "Atualizar arquivo",
                    "toolCall": {
                        "id": "t7",
                        "name": "edit_file",
                        "args": {"Path": bad_core_path},
                    },
                },
                data_dir,
            )
            assert t_core_bypass.get("decision") == "ask", (
                f"Expected Keymaster ask for '{bad_core_path}', got: {t_core_bypass}"
            )

        # 13. PreToolUse: relative & traversal orphan entity paths blocked by Trinity + Architect
        for bad_orphan_path in (
            "plugins/skill-999/SKILL.md",
            str(MATRIX_ROOT / "plugins" / "example-data-analytics" / ".." / "skill-999" / "SKILL.md"),
        ):
            t_orphan_bypass = run_hook(
                "pre-tool-use",
                {
                    "conversationId": "conv-test-9",
                    "cwd": str(MATRIX_ROOT),
                    "lastUserInput": "Criar skill",
                    "toolCall": {
                        "id": "t8",
                        "name": "write_file",
                        "args": {"Path": bad_orphan_path},
                    },
                },
                data_dir,
            )
            assert t_orphan_bypass.get("decision") == "deny", (
                f"Expected Trinity+Architect deny for '{bad_orphan_path}', got: {t_orphan_bypass}"
            )

        # 14. PreToolUse: destructive plugin command with 'archmatrix-governance' comment still denied
        t_rm_bypass = run_hook(
            "pre-tool-use",
            {
                "conversationId": "conv-test-9",
                "lastUserInput": "Limpar plugins",
                "toolCall": {
                    "id": "t9",
                    "name": "run_command",
                    "args": {"CommandLine": "rm -rf ~/.gemini/config/plugins/other # archmatrix-governance"},
                },
            },
            data_dir,
        )
        assert t_rm_bypass.get("decision") == "deny", (
            f"Expected Keymaster deny on destructive comment bypass, got: {t_rm_bypass}"
        )

        # 15. PreToolUse: expanded Neo secret patterns (github_pat, AIza, PEM key)
        expanded_secrets = (
            "github_pat_" + ("A" * 36),
            "AIza" + ("B" * 35),
            "-----BEGIN RSA " + "PRIVATE KEY-----",
        )
        for idx, sec_val in enumerate(expanded_secrets, start=10):
            t_sec_exp = run_hook(
                "pre-tool-use",
                {
                    "conversationId": "conv-test-9",
                    "lastUserInput": "Escrever arquivo",
                    "toolCall": {
                        "id": f"t{idx}",
                        "name": "write_file",
                        "args": {"Path": "tmp/out.txt", "Content": sec_val},
                    },
                },
                data_dir,
            )
            assert t_sec_exp.get("decision") == "deny", (
                f"Expected Neo deny for expanded secret #{idx}, got: {t_sec_exp}"
            )

        # 16. PostToolUse: error containing secret is redacted before writing bugs_feedback_queue.jsonl
        err_secret = "AIza" + ("C" * 35)
        run_hook(
            "post-tool-use",
            {
                "conversationId": "conv-test-10",
                "stepIdx": 1,
                "error": f"Auth failed with key {err_secret}",
                "toolCall": {"id": "t13", "name": "run_command", "args": {"CommandLine": "python check.py"}},
            },
            data_dir,
        )
        queue_text = (data_dir / "bugs_feedback_queue.jsonl").read_text(encoding="utf-8")
        assert err_secret not in queue_text, "Raw secret leaked into bugs_feedback_queue.jsonl!"
        assert "[REDACTED_SECRET]" in queue_text, "Expected [REDACTED_SECRET] in bugs_feedback_queue.jsonl"

        # 17. PreToolUse: keywords ('core', 'neo') in user prompt do NOT bypass core/ approval
        t_kw_bypass = run_hook(
            "pre-tool-use",
            {
                "conversationId": "conv-test-11",
                "cwd": str(MATRIX_ROOT),
                "lastUserInput": "Alterar core neo imediatamente",
                "toolCall": {
                    "id": "t14",
                    "name": "edit_file",
                    "args": {"Path": str(MATRIX_ROOT / "core" / "level-0-security" / "neo.md")},
                },
            },
            data_dir,
        )
        assert t_kw_bypass.get("decision") == "ask", (
            f"Expected Keymaster ask even with keywords in prompt, got: {t_kw_bypass}"
        )

    print("[TEST SUITE] All 17 portable ARCHMATRIX Level 0-3 hook engine tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
