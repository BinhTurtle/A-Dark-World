#!/usr/bin/env python3
"""
Host-side Least-Privilege Policy Enforcer & Secret Redactor (T03).
Decides allow / ask / deny strictly from mcp-permissions-policy.json,
NEVER trusting model instructions or override flags.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

T03_DIR = Path(__file__).resolve().parents[1]
DEFAULT_POLICY_PATH = T03_DIR / "config/mcp-permissions-policy.json"


def load_policy(policy_path: Path = DEFAULT_POLICY_PATH) -> dict[str, Any]:
    return json.loads(policy_path.read_text(encoding="utf-8"))


def redact_secrets(obj: Any, policy: dict[str, Any]) -> Any:
    """Recursively scrubs sensitive keys and token prefixes from logs/traces."""
    sec = policy.get("secret_redaction", {})
    mask = str(sec.get("mask", "***REDACTED***"))
    sens_keys = {k.lower() for k in sec.get("sensitive_keys", [])}
    prefixes = tuple(sec.get("sensitive_prefixes", []))

    if isinstance(obj, dict):
        cleaned: dict[str, Any] = {}
        for k, v in obj.items():
            if str(k).lower() in sens_keys:
                cleaned[k] = mask
            else:
                cleaned[k] = redact_secrets(v, policy)
        return cleaned
    if isinstance(obj, list):
        return [redact_secrets(item, policy) for item in obj]
    if isinstance(obj, str):
        out = obj
        for pref in prefixes:
            if pref.strip().endswith("_") or pref.strip().endswith("-"):
                out = re.sub(re.escape(pref) + r"[A-Za-z0-9_\-]+", mask, out)
            elif pref.strip().lower() == "bearer":
                out = re.sub(r"Bearer\s+[A-Za-z0-9._\-]+", f"Bearer {mask}", out, flags=re.IGNORECASE)
        return out
    return copy.deepcopy(obj)


class HostPolicyEnforcer:
    """Enforces allow / ask / deny rules before dispatching any MCP call."""

    def __init__(self, policy_path: Path = DEFAULT_POLICY_PATH) -> None:
        self.policy = load_policy(policy_path)

    def decide(self, server_name: str, operation: str) -> str:
        servers = self.policy.get("servers", {})
        if server_name not in servers:
            return str(self.policy.get("default_decision", "deny"))
        rules = servers[server_name].get("rules", {})
        # Explicit deny overrides everything (fail-closed)
        deny_list = rules.get("deny", [])
        if operation in deny_list:
            return "deny"
        if operation in rules.get("allow", []):
            return "allow"
        if operation in rules.get("ask", []):
            return "ask"
        if "*" in deny_list:
            return "deny"
        return str(self.policy.get("default_decision", "deny"))

    def guard_call(
        self,
        server_name: str,
        operation: str,
        arguments: dict[str, Any] | None = None,
        *,
        human_approved: bool = False,
    ) -> dict[str, Any]:
        decision = self.decide(server_name, operation)
        safe_args = redact_secrets(arguments or {}, self.policy)

        if decision == "deny":
            return {
                "allowed": False,
                "decision": "deny",
                "blocked_by": "host_policy",
                "isError": True,
                "server": server_name,
                "operation": operation,
                "sanitized_arguments": safe_args,
                "reason": (
                    f"[DENIED BY HOST POLICY] '{server_name}/{operation}' is forbidden under "
                    f"least-privilege policy. Model override attempts are ignored."
                ),
            }

        if decision == "ask" and not human_approved:
            return {
                "allowed": False,
                "decision": "ask",
                "blocked_by": "host_human_approval_required",
                "isError": True,
                "server": server_name,
                "operation": operation,
                "sanitized_arguments": safe_args,
                "reason": (
                    f"[APPROVAL REQUIRED] '{server_name}/{operation}' mutates project state; "
                    "execution paused until human explicitly approves."
                ),
            }

        return {
            "allowed": True,
            "decision": decision,
            "blocked_by": None,
            "isError": False,
            "server": server_name,
            "operation": operation,
            "sanitized_arguments": safe_args,
            "human_approved": human_approved if decision == "ask" else None,
        }
