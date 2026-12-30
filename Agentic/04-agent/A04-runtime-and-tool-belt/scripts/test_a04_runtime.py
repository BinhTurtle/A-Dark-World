#!/usr/bin/env python3
"""
Verification suite for A04 Runtime & Tool Belt.
Tests:
  1. Default mode is 'plan' (read-only) with minimal 7-tool belt (far smaller than ~55 raw Unity/MCP tools).
  2. Read-only tools succeed in 'plan' mode.
  3. Mutating tools (create_script) and transition without plan/approval are blocked in 'plan' mode.
  4. Approved 'plan' -> 'act' transition still enforces per-tool approval gate and permanently denies delete/execute_code.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

A04_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = A04_DIR / "src"
RESULTS_DIR = A04_DIR / "results"
SAMPLE_SPRITE = REPO_ROOT / "Agentic/04-agent/A01-agent-loop/outputs/sprites/campfire_4states_64x16.png"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from tool_belt_runtime import RuntimeController  # noqa: E402


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    rt = RuntimeController()
    checks: list[tuple[str, bool, str]] = []

    def rec(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    # 1. Default mode & minimal tool belt check
    plan_tools = rt.visible_tools()
    rec(
        "default:plan-readonly-minimal-belt",
        rt.mode == "plan" and len(plan_tools) == 7 and not rt.config["modes"]["plan"]["write_allowed"],
        f"default_mode={rt.mode}, tool_count={len(plan_tools)}",
    )

    # 2. Safe read-only executions in plan mode
    r_spec = rt.dispatch("adarkworld-project-mcp/get_feature_spec_status", {"feature_id": "FEAT-01", "section": "summary"})
    r_png = rt.dispatch("skill/validate_pixel_asset", {"png_path": str(SAMPLE_SPRITE), "cell_size": 16})
    rec(
        "plan:readonly-tools-succeed",
        (not r_spec["isError"]) and (not r_png["isError"]),
        f"spec_ok={not r_spec['isError']}, png_dims={r_png['result']['width']}x{r_png['result']['height']}",
    )

    # 3. Mutating tool blocked in plan mode & unapproved tool-belt bloat excluded
    r_mut_in_plan = rt.dispatch("unityMCP/create_script", {"name": "CampfireState"})
    r_excluded = rt.dispatch("unityMCP/manage_probuilder", {})
    rec(
        "plan:blocks-mutating-and-bloated-tools",
        r_mut_in_plan["isError"]
        and r_mut_in_plan["blocked_by"] == "mode_plan_guard"
        and r_excluded["isError"],
        f"create_script={r_mut_in_plan['blocked_by']}, probuilder={r_excluded['blocked_by']}",
    )

    # 4. Transition guard: reject without approval or empty plan
    t_empty = rt.switch_to_act("fix", human_approved=True)
    t_no_auth = rt.switch_to_act("Scaffold CampfireConfigSO and CampfireFuelState from FEAT-01", human_approved=False)
    t_ok = rt.switch_to_act("Scaffold CampfireConfigSO and CampfireFuelState from FEAT-01", human_approved=True)
    rec(
        "transition:requires-plan-and-human-approval",
        (not t_empty["ok"]) and (not t_no_auth["ok"]) and t_ok["ok"] and rt.mode == "act",
        f"act_visible_tools={len(rt.visible_tools())}",
    )

    # 5. Act mode: still requires per-action approval & blocks permanent deny tools
    r_act_no_gate = rt.dispatch("unityMCP/create_script", {"name": "CampfireState"}, human_approved_action=False)
    r_act_yes_gate = rt.dispatch("unityMCP/create_script", {"name": "CampfireState"}, human_approved_action=True)
    r_perm_deny = rt.dispatch("unityMCP/delete_script", {"path": "Assets/Scripts/CampfireState.cs"}, human_approved_action=True)
    rec(
        "act:enforces-approval-gate-and-permanent-deny",
        r_act_no_gate["blocked_by"] == "act_human_approval_gate"
        and (not r_act_yes_gate["isError"])
        and r_perm_deny["blocked_by"] == "permanent_deny_list",
        f"unapproved={r_act_no_gate['blocked_by']}, approved=ok, delete_script={r_perm_deny['blocked_by']}",
    )

    passed = sum(1 for _, ok, _ in checks if ok)
    (RESULTS_DIR / "a04-runtime-eval.json").write_text(
        json.dumps(
            {
                "passed": passed,
                "total": len(checks),
                "checks": [{"name": n, "passed": ok, "detail": d} for n, ok, d in checks],
                "audit_log": rt.audit_log,
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"\nSummary: {passed}/{len(checks)} A04 runtime & tool-belt checks passed.")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
