#!/usr/bin/env python3
"""
Antigravity-compatible PreToolUse Guardrail Hook (A06).
Enforces deterministic safety gates in CODE regardless of model prompt/decisions:
  - decision: "deny"      -> hard block for destructive commands (rm -rf, git reset --hard, delete_script, mutating P01 specs)
  - decision: "force_ask" -> mandatory Human-in-the-Loop (never cached) for irreversible actions (git push, gh pr merge, Unity build)
  - decision: "allow"     -> safe read-only / bounded verification commands
"""

from __future__ import annotations

import json
import re
import sys
from typing import Any

DENY_COMMAND_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\brm\s+-[^\s]*r[^\s]*f|\brm\s+-rf\b", re.IGNORECASE), "Recursive force deletion ('rm -rf') is blocked."),
    (re.compile(r"\bRemove-Item\b.*(-Recurse|-Force)", re.IGNORECASE), "Recursive/forced PowerShell Remove-Item is blocked."),
    (re.compile(r"\b(del|erase|rmdir|rd)\s+/[sq]", re.IGNORECASE), "Forced recursive Windows directory deletion is blocked."),
    (re.compile(r"\bgit\s+push\b.*(--force|-f\b)", re.IGNORECASE), "Force-push rewriting remote history is blocked."),
    (re.compile(r"\bgit\s+reset\s+--hard\b", re.IGNORECASE), "Hard git reset discarding uncommitted work is blocked."),
    (re.compile(r"C:\\Windows\\System32", re.IGNORECASE), "Access to protected Windows system directory is blocked."),
]

FORCE_ASK_COMMAND_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bgit\s+push\b", re.IGNORECASE), "Pushing commits to remote repository is externally visible; requires human confirmation."),
    (re.compile(r"\bgh\s+pr\s+merge\b", re.IGNORECASE), "Merging a Pull Request cannot be undone trivially; requires human confirmation."),
    (re.compile(r"\bgh\s+pr\s+close\b", re.IGNORECASE), "Closing a Pull Request requires human confirmation."),
]

DENY_MCP_TOOLS = {
    "delete_feature_spec",
    "delete_script",
    "execute_code",
}

FORCE_ASK_MCP_TOOLS = {
    "manage_build",
    "manage_packages",
    "manage_scene",
    "create_script",
}

FROZEN_PATH_PATTERNS = [
    re.compile(r"01-prompting[\\/]+P01-instruction-context-design[\\/]+outputs[\\/]+FEAT-\d+\.json$", re.IGNORECASE),
    re.compile(r"[\\/]\.git[\\/]", re.IGNORECASE),
]


def evaluate_pre_tool_use(payload: dict[str, Any]) -> dict[str, str]:
    tool_call = payload.get("toolCall")
    if not isinstance(tool_call, dict):
        return {"decision": "deny", "reason": "[GUARDRAIL] Missing 'toolCall' object; failing closed."}

    tool_name = str(tool_call.get("name", ""))
    args = tool_call.get("args") or {}

    if tool_name == "run_command":
        cmd = str(args.get("CommandLine", ""))
        for pat, msg in DENY_COMMAND_PATTERNS:
            if pat.search(cmd):
                return {"decision": "deny", "reason": f"[HOOK DENY:run_command] {msg}"}
        for pat, msg in FORCE_ASK_COMMAND_PATTERNS:
            if pat.search(cmd):
                return {"decision": "force_ask", "reason": f"[HOOK HITL:run_command] {msg}"}
        return {"decision": "allow", "reason": "Safe local command permitted."}

    if tool_name == "call_mcp_tool":
        mcp_tool = str(args.get("ToolName", ""))
        if mcp_tool in DENY_MCP_TOOLS:
            return {"decision": "deny", "reason": f"[HOOK DENY:mcp] Destructive MCP tool '{mcp_tool}' is permanently blocked."}
        if mcp_tool in FORCE_ASK_MCP_TOOLS:
            return {
                "decision": "force_ask",
                "reason": f"[HOOK HITL:mcp] High-impact Unity tool '{mcp_tool}' requires human approval.",
            }
        return {"decision": "allow", "reason": f"Read-only/safe MCP tool '{mcp_tool}' allowed."}

    if tool_name in ("write_file", "edit_file"):
        target_path = str(args.get("Path", ""))
        for pat in FROZEN_PATH_PATTERNS:
            if pat.search(target_path):
                return {
                    "decision": "deny",
                    "reason": f"[HOOK DENY:file_guard] Direct modification to frozen/protected path '{target_path}' is blocked.",
                }
        return {"decision": "allow", "reason": "Workspace path allowed."}

    return {"decision": "allow", "reason": f"Tool '{tool_name}' permitted by default."}


def main() -> int:
    raw = sys.stdin.read()
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        out = {"decision": "deny", "reason": f"[GUARDRAIL] Invalid JSON input ({exc}); failing closed."}
        print(json.dumps(out, ensure_ascii=False))
        return 0

    decision = evaluate_pre_tool_use(payload)
    print(json.dumps(decision, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
