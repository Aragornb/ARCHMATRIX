#!/usr/bin/env python3
"""
Deterministic test suite for the ARCHMATRIX Neural Network & Knowledge Graph builder.
Runs inside temporary directories without mutating repository files.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import build_archmatrix_graph  # noqa: E402


def main() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        plugin_data = tmp_path / "plugin_data"
        plugin_data.mkdir(parents=True, exist_ok=True)
        out_dir = tmp_path / "graphify-out"

        secret_sample = "sk-" + ("X" * 24)
        (plugin_data / "tank_audit.jsonl").write_text(
            "\n".join(
                [
                    json.dumps({"event": "SessionStartHandoff", "conversationId": "c1"}),
                    json.dumps(
                        {
                            "event": "PreInvocation",
                            "conversationId": "c1",
                            "domainController": "cypher",
                            "section": "example-software-engineering",
                            "executionMode": "parallel",
                            "activeFrameworkSkills": ["ponytail", "handoff"],
                            "twinsOffload": {"offload": True, "provider_id": "custom-gw"},
                        }
                    ),
                    json.dumps({"event": "PreToolUse", "conversationId": "c1", "secret": secret_sample}),
                    json.dumps({"event": "PostToolUse", "conversationId": "c1", "hadError": True, "twinsOffloadUsed": True}),
                    json.dumps({"event": "StopAlert", "conversationId": "c1"}),
                ]
            )
            + "\n",
            encoding="utf-8",
        )
        (plugin_data / "neo_incidents.jsonl").write_text('{"event":"incident"}\n', encoding="utf-8")
        (plugin_data / "bugs_feedback_queue.jsonl").write_text('{"event":"bug"}\n', encoding="utf-8")
        (plugin_data / "twins_cypher_feedback.jsonl").write_text('{"event":"fb"}\n', encoding="utf-8")

        summary = build_archmatrix_graph.build_and_write(
            root=REPO_ROOT,
            out_dir=out_dir,
            plugin_data=plugin_data,
        )
        assert summary["nodes_count"] >= 30, summary
        assert summary["links_count"] >= 80, summary
        assert summary["demand_paths_count"] == 10, summary

        graph = json.loads((out_dir / "graph.json").read_text(encoding="utf-8"))
        node_ids = {n["id"] for n in graph["nodes"]}
        for core_id in ("agent_neo", "agent_oracle", "agent_architect", "agent_smith", "agent_mouse", "agent_swarm", "agent_twins", "tier_hydrogen"):
            assert core_id in node_ids, f"Missing core node {core_id}"
        for hook_id in ("hook_sessionstart", "hook_preinvocation", "hook_pretooluse", "hook_posttooluse", "hook_stop"):
            assert hook_id in node_ids, f"Missing hook node {hook_id}"

        tiers = {l["edge_tier"] for l in graph["links"]}
        assert tiers == {"primary", "transversal"}, f"Unexpected edge tiers: {tiers}"

        for dp in graph["graph"]["demand_paths"]:
            for step_id in dp["steps"]:
                assert step_id in node_ids, f"Demand path {dp['id']} references unknown node {step_id}"

        assert graph["graph"]["telemetry_total_node_activations"] > 0
        assert graph["graph"]["telemetry_total_edge_activations"] > 0

        report_txt = (out_dir / "GRAPH_REPORT.md").read_text(encoding="utf-8")
        html_txt = (out_dir / "graph.html").read_text(encoding="utf-8")
        assert "# Graph Report - ARCHMATRIX" in report_txt
        assert "ARCHMATRIX 3D Neural Network" in html_txt
        assert secret_sample not in json.dumps(graph) and secret_sample not in html_txt
        assert "https://" not in html_txt and "http://" not in html_txt, "3D viewer must remain 100% offline"

        # Verify committed graphify-out artifacts exist and are valid
        repo_out = REPO_ROOT / "integrations" / "antigravity-plugin" / "archmatrix-governance" / "graphify-out"
        for fname in ("graph.json", "GRAPH_REPORT.md", "graph.html"):
            assert (repo_out / fname).is_file(), f"Missing generated artifact: {repo_out / fname}"

        # Verify all 14 recommended skill packs are linked to L3 agents in graph.json
        rec_path = REPO_ROOT / "core" / "governance-knowledge" / "recommended-skills-matrix.json"
        assert rec_path.is_file(), "Missing recommended-skills-matrix.json"
        rec_data = json.loads(rec_path.read_text(encoding="utf-8"))
        packs = rec_data.get("skill_packs") or []
        assert len(packs) >= 14, f"Expected at least 14 recommended skill packs, got {len(packs)}"
        for pack in packs:
            pid = pack["id"]
            nid = "skill_pack_" + "".join(c if c.isalnum() else "_" for c in pid.lower()).strip("_")
            while "__" in nid:
                nid = nid.replace("__", "_")
            assert nid in node_ids, f"Missing recommended skill pack node {nid}"
            primary_agent = f"agent_{pack['primary_l3']}"
            assert primary_agent in node_ids, f"Invalid primary_l3 {primary_agent} for {pid}"
            assert any(
                l["source"] == primary_agent and l["target"] == nid and l["relation"] == "owns_skill_pack"
                for l in graph["links"]
            ), f"Missing owns_skill_pack edge {primary_agent} -> {nid}"

    print("[GRAPH TEST SUITE] All 6 ARCHMATRIX neural network & graph tests passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
