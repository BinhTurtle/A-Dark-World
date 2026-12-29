#!/usr/bin/env python3
"""
Read-only MCP Server Connector Wrapper (T03).
Enforces server-side authorization independently of the Host:
refuses mutating/destructive operations like delete_feature_spec even if a client
bypasses Host checks, and redacts sensitive tokens in server error traces.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any

T03_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
T02_SERVER_DIR = REPO_ROOT / "Agentic/03-tool-mcp/T02-mcp-architecture/server"
T01_SRC_DIR = REPO_ROOT / "Agentic/03-tool-mcp/T01-tool-schemas/src"
T03_SRC_DIR = T03_DIR / "src"

for p in (T02_SERVER_DIR, T01_SRC_DIR, T03_SRC_DIR):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from adarkworld_mcp_server import ADarkWorldMCPServer  # noqa: E402
from host_validator import make_error  # noqa: E402
from policy_enforcer import DEFAULT_POLICY_PATH, load_policy, redact_secrets  # noqa: E402

READONLY_ALLOWED_TOOLS = {
    "search_project_specs",
    "get_feature_spec_status",
    "check_ac_test_readiness",
}

DELETE_SPEC_TOOL_DEF: dict[str, Any] = {
    "name": "delete_feature_spec",
    "description": "MUTATING/DESTRUCTIVE: Delete a FEAT-*.json file. Disabled on readonly connector.",
    "inputSchema": {
        "type": "object",
        "properties": {
            "feature_id": {"type": "string", "enum": ["FEAT-01", "FEAT-02", "FEAT-03", "FEAT-04", "FEAT-05"]},
        },
        "required": ["feature_id"],
        "additionalProperties": False,
    },
}


class ReadOnlyMCPConnector(ADarkWorldMCPServer):
    """MCP server connector locked in readonly mode with server-side RBAC + secret scrubbing."""

    def __init__(self, connector_mode: str = "readonly") -> None:
        self.connector_mode = connector_mode
        self.policy = load_policy(DEFAULT_POLICY_PATH)

    def _all_tools(self) -> dict[str, dict[str, Any]]:
        tools = super()._all_tools()
        # Advertised for visibility/testing; server blocks invocation in readonly mode
        tools["delete_feature_spec"] = DELETE_SPEC_TOOL_DEF
        return tools

    def handle_message(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        req_id = msg.get("id")
        method = msg.get("method", "")
        params = msg.get("params") or {}

        if method == "tools/call":
            tool_name = str(params.get("name", ""))
            raw_args = params.get("arguments", {})
            if self.connector_mode == "readonly" and tool_name not in READONLY_ALLOWED_TOOLS:
                # Server independently denies write/delete tools and scrubs any token in args/env
                safe_args = redact_secrets(raw_args, self.policy)
                env_token_present = bool(os.environ.get("ADARKWORLD_API_TOKEN"))
                err_res = make_error(
                    "SERVER_PERMISSION_DENIED",
                    (
                        f"Connector is running in '{self.connector_mode}' mode: "
                        f"refusing mutating/destructive tool '{tool_name}'."
                    ),
                    invalid_field="tool_name",
                    expected=sorted(READONLY_ALLOWED_TOOLS),
                    fix_hint=(
                        "Use read-only query tools (search_project_specs, get_feature_spec_status, "
                        "check_ac_test_readiness); deletion is prohibited on this connector."
                    ),
                )
                err_res["blocked_by"] = "server_readonly_guard"
                err_res["connector_mode"] = self.connector_mode
                err_res["sanitized_request"] = redact_secrets({"arguments": safe_args}, self.policy)
                err_res["auth_context"] = {
                    "token_loaded_from_env": env_token_present,
                    "token_preview": self.policy["secret_redaction"]["mask"],
                }
                return {"jsonrpc": "2.0", "id": req_id, "result": err_res}

        resp = super().handle_message(msg)
        if resp is not None:
            return redact_secrets(resp, self.policy)
        return None
