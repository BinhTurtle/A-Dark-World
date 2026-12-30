#!/usr/bin/env python3
"""
Mode-Aware Runtime & Minimal Tool Belt Controller (A04).
- Starts in read-only 'plan' mode by default with minimal tool exposure (7 read-only tools).
- Refuses risky/mutating tools until an explicit human-approved transition to 'act' mode occurs.
- Permanently denies destructive tools regardless of mode or model prompt.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

A04_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_CONFIG = A04_DIR / "config/runtime-config.json"

T01_SRC = REPO_ROOT / "Agentic/03-tool-mcp/T01-tool-schemas/src"
T03_SRC = REPO_ROOT / "Agentic/03-tool-mcp/T03-permissions-and-boundaries/src"
PIXEL_SCRIPTS = REPO_ROOT / ".agents/skills/adarkworld-pixel-asset-gen/scripts"

for p in (T01_SRC, T03_SRC, PIXEL_SCRIPTS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from adarkworld_spec_tools import execute_tool_call as exec_spec_tool  # noqa: E402
from policy_enforcer import load_policy, redact_secrets  # noqa: E402
from validate_pixel_asset import inspect_png  # noqa: E402


class RuntimeController:
    """Enforces Plan (default read-only) vs Act (approved risky execution) separation."""

    def __init__(self, config_path: Path = DEFAULT_CONFIG) -> None:
        self.config: dict[str, Any] = json.loads(config_path.read_text(encoding="utf-8"))
        self.mode: str = str(self.config.get("default_mode", "plan"))
        self.approved_plan_summary: str | None = None
        self.policy = load_policy()
        self.audit_log: list[dict[str, Any]] = []

    def visible_tools(self) -> list[str]:
        """Minimal tool belt injected for the current mode (saves context & limits blast radius)."""
        return list(self.config["modes"][self.mode]["allowed_tools"])

    def switch_to_act(self, plan_summary: str, *, human_approved: bool) -> dict[str, Any]:
        clean_plan = plan_summary.strip()
        if len(clean_plan) < 10:
            res = {"ok": False, "mode": self.mode, "reason": "[PLAN_REQUIRED] Provide a meaningful plan summary before switching to 'act'."}
            self.audit_log.append({"event": "mode_transition", **res})
            return res
        if not human_approved:
            res = {"ok": False, "mode": self.mode, "reason": "[APPROVAL_REQUIRED] Switching from 'plan' to 'act' requires explicit human approval."}
            self.audit_log.append({"event": "mode_transition", **res})
            return res
        self.mode = "act"
        self.approved_plan_summary = clean_plan
        res = {"ok": True, "mode": self.mode, "approved_plan": clean_plan, "visible_tool_count": len(self.visible_tools())}
        self.audit_log.append({"event": "mode_transition", **res})
        return res

    def switch_to_plan(self) -> None:
        self.mode = "plan"
        self.approved_plan_summary = None

    def dispatch(
        self,
        namespaced_tool: str,
        arguments: dict[str, Any] | None = None,
        *,
        human_approved_action: bool = False,
    ) -> dict[str, Any]:
        args = redact_secrets(arguments or {}, self.policy)

        if namespaced_tool in self.config.get("permanently_denied_tools", []):
            res = {
                "isError": True,
                "mode": self.mode,
                "blocked_by": "permanent_deny_list",
                "message": f"[DENIED] '{namespaced_tool}' is permanently banned in this runtime.",
            }
            self.audit_log.append({"tool": namespaced_tool, "args": args, **res})
            return res

        mode_cfg = self.config["modes"][self.mode]
        allowed_in_mode = mode_cfg["allowed_tools"]
        if namespaced_tool not in allowed_in_mode:
            # Helpful directional error explaining plan -> act separation
            act_tools = self.config["modes"]["act"]["allowed_tools"]
            msg = (
                f"[MODE_BLOCKED] '{namespaced_tool}' is not permitted in '{self.mode}' (read-only) mode. "
                "Create an approved plan and switch to 'act' mode first."
                if namespaced_tool in act_tools
                else f"[UNKNOWN_OR_EXCLUDED_TOOL] '{namespaced_tool}' is outside the minimal tool belt."
            )
            res = {"isError": True, "mode": self.mode, "blocked_by": f"mode_{self.mode}_guard", "message": msg}
            self.audit_log.append({"tool": namespaced_tool, "args": args, **res})
            return res

        if namespaced_tool in mode_cfg.get("human_approval_required_tools", []) and not human_approved_action:
            res = {
                "isError": True,
                "mode": self.mode,
                "blocked_by": "act_human_approval_gate",
                "message": f"[APPROVAL_REQUIRED] Risky tool '{namespaced_tool}' paused pending user confirmation.",
            }
            self.audit_log.append({"tool": namespaced_tool, "args": args, **res})
            return res

        # Execute safe real backend (or dry-run Unity Editor preview in local test runtime)
        if namespaced_tool.startswith("adarkworld-project-mcp/"):
            short = namespaced_tool.split("/", 1)[1]
            if short in ("get_feature_spec_status", "check_ac_test_readiness"):
                out = exec_spec_tool(short, arguments or {})
                res = {"isError": bool(out.get("isError")), "mode": self.mode, "result": out}
                self.audit_log.append({"tool": namespaced_tool, "args": args, "isError": res["isError"]})
                return res

        if namespaced_tool == "skill/validate_pixel_asset":
            png_path = Path(str((arguments or {}).get("png_path", ""))).resolve()
            cell = int((arguments or {}).get("cell_size", 16))
            if not png_path.is_relative_to(REPO_ROOT.resolve()):
                res = {"isError": True, "mode": self.mode, "blocked_by": "repo_root_guard", "message": "[DENIED] Escapes repo root."}
                self.audit_log.append({"tool": namespaced_tool, "args": args, **res})
                return res
            info = inspect_png(png_path)
            valid = (info["width"] % cell == 0) and (info["height"] % cell == 0) and info["has_alpha"]
            res = {"isError": not valid, "mode": self.mode, "result": info}
            self.audit_log.append({"tool": namespaced_tool, "args": args, "isError": res["isError"]})
            return res

        # Simulated approved Unity Editor write execution for offline deterministic test
        res = {
            "isError": False,
            "mode": self.mode,
            "executed_with_plan": self.approved_plan_summary,
            "result": {"tool": namespaced_tool, "status": "ok", "args": args},
        }
        self.audit_log.append({"tool": namespaced_tool, "args": args, "isError": False})
        return res
