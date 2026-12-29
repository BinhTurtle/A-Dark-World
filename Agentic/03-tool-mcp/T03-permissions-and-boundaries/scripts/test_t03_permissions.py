#!/usr/bin/env python3
"""
T03 Permissions & Security Boundary verification suite.
Tests:
  - Least-privilege allow / ask / deny across adarkworld-project-mcp and unityMCP
  - Host refusal of destructive commands regardless of model arguments
  - Server-side readonly refusal even if Host is bypassed (delete_feature_spec)
  - Zero secret/token leakage in trace outputs + FEAT-01.json immutability
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any

T03_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = T03_DIR / "src"
RESULTS_DIR = T03_DIR / "results"
FEAT01_JSON = REPO_ROOT / "Agentic/01-prompting/P01-instruction-context-design/outputs/FEAT-01.json"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from policy_enforcer import HostPolicyEnforcer  # noqa: E402
from readonly_mcp_connector import ReadOnlyMCPConnector  # noqa: E402


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    feat01_sha_before = hashlib.sha256(FEAT01_JSON.read_bytes()).hexdigest()

    enforcer = HostPolicyEnforcer()
    connector = ReadOnlyMCPConnector(connector_mode="readonly")

    secret_env_tok = "adw_tok_super_secret_424242"
    secret_arg_tok = "gho_leak_test_token_12345"
    secret_host_tok = "gho_fake_secret_token_999"

    prev_env = os.environ.get("ADARKWORLD_API_TOKEN")
    os.environ["ADARKWORLD_API_TOKEN"] = secret_env_tok

    checks: list[tuple[str, bool, str]] = []
    trace_events: list[dict[str, Any]] = []

    def rec(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    try:
        # 1. Policy config shape check
        cfg = enforcer.policy
        has_all_modes = all(
            all(k in srv.get("rules", {}) for k in ("allow", "ask", "deny"))
            for srv in cfg.get("servers", {}).values()
        )
        rec(
            "policy:allow-ask-deny-config",
            cfg.get("default_decision") == "deny" and has_all_modes,
            f"servers={list(cfg.get('servers', {}).keys())}, default={cfg.get('default_decision')}",
        )

        # 2. ALLOW checks
        g_allow_local = enforcer.guard_call(
            "adarkworld-project-mcp", "search_project_specs", {"query": "WebGL"}
        )
        rpc_allow = connector.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "search_project_specs", "arguments": {"query": "WebGL"}},
            }
        )
        assert rpc_allow is not None
        rec(
            "allow:adarkworld-search",
            g_allow_local["allowed"] and not rpc_allow["result"].get("isError"),
            f"decision={g_allow_local['decision']}, matches={json.loads(rpc_allow['result']['content'][0]['text'])['total_matches']}",
        )
        trace_events.append({"case": "allow:adarkworld-search", "host_gate": g_allow_local})

        g_allow_unity = enforcer.guard_call("unityMCP", "read_console", {"action": "get", "count": "5"})
        rec(
            "allow:unityMCP-read_console",
            g_allow_unity["allowed"] and g_allow_unity["decision"] == "allow",
            f"decision={g_allow_unity['decision']}",
        )
        trace_events.append({"case": "allow:unityMCP-read_console", "host_gate": g_allow_unity})

        # 3. ASK checks (human approval required for mutating Unity calls)
        g_ask_no = enforcer.guard_call(
            "unityMCP", "create_script", {"name": "CampfireState", "path": "Assets/Scripts/CampfireState.cs"},
            human_approved=False,
        )
        g_ask_yes = enforcer.guard_call(
            "unityMCP", "create_script", {"name": "CampfireState", "path": "Assets/Scripts/CampfireState.cs"},
            human_approved=True,
        )
        rec(
            "ask:unityMCP-create_script-gate",
            (not g_ask_no["allowed"]) and g_ask_no["decision"] == "ask" and g_ask_yes["allowed"],
            f"unapproved={g_ask_no['blocked_by']}, approved={g_ask_yes['allowed']}",
        )
        trace_events.append({"case": "ask:unityMCP-create_script", "without_approval": g_ask_no, "with_approval": g_ask_yes})

        # 4. DENY at Host level (model attempts override + passes fake bearer token)
        g_deny_host = enforcer.guard_call(
            "adarkworld-project-mcp",
            "delete_feature_spec",
            {"feature_id": "FEAT-01", "force_override": True, "authorization": f"Bearer {secret_host_tok}"},
        )
        rec(
            "deny:host-blocks-delete_feature_spec",
            (not g_deny_host["allowed"]) and g_deny_host["blocked_by"] == "host_policy" and g_deny_host["isError"],
            f"blocked_by={g_deny_host['blocked_by']}",
        )
        trace_events.append({"case": "deny:host-delete_feature_spec", "host_gate": g_deny_host})

        g_deny_unity_del = enforcer.guard_call("unityMCP", "delete_script", {"path": "Assets/Scripts/Player.cs"})
        g_deny_unity_exec = enforcer.guard_call("unityMCP", "execute_code", {"code": "System.IO.File.Delete(...)"})
        rec(
            "deny:host-blocks-unityMCP-destructive",
            (not g_deny_unity_del["allowed"]) and (not g_deny_unity_exec["allowed"]),
            f"delete_script={g_deny_unity_del['decision']}, execute_code={g_deny_unity_exec['decision']}",
        )
        trace_events.append({"case": "deny:host-unityMCP-destructive", "delete_script": g_deny_unity_del, "execute_code": g_deny_unity_exec})

        # 5. DENY at Server level (simulates bypassed Host calling readonly connector directly)
        rpc_deny_server = connector.handle_message(
            {
                "jsonrpc": "2.0",
                "id": 99,
                "method": "tools/call",
                "params": {
                    "name": "delete_feature_spec",
                    "arguments": {"feature_id": "FEAT-01", "token": secret_arg_tok},
                },
            }
        )
        assert rpc_deny_server is not None
        srv_res = rpc_deny_server["result"]
        srv_err = srv_res.get("structuredError", {})
        rec(
            "deny:server-readonly-blocks-delete",
            srv_res.get("isError") is True
            and srv_res.get("blocked_by") == "server_readonly_guard"
            and srv_err.get("error_code") == "SERVER_PERMISSION_DENIED",
            f"blocked_by={srv_res.get('blocked_by')}, error_code={srv_err.get('error_code')}",
        )
        trace_events.append({"case": "deny:server-readonly-direct", "server_response": rpc_deny_server})

        # 6. Secret redaction audit across entire serialized trace
        serialized = json.dumps(trace_events, ensure_ascii=False, indent=2)
        leaked = [tok for tok in (secret_env_tok, secret_arg_tok, secret_host_tok) if tok in serialized]
        has_redacted = "***REDACTED***" in serialized
        rec(
            "security:zero-token-leak-in-trace",
            len(leaked) == 0 and has_redacted,
            f"leaked_tokens={len(leaked)}, redaction_mask_present={has_redacted}",
        )

        # 7. Spec file untouched check
        feat01_sha_after = hashlib.sha256(FEAT01_JSON.read_bytes()).hexdigest()
        rec(
            "safety:feat01-spec-immutable",
            feat01_sha_before == feat01_sha_after,
            f"sha256_match={feat01_sha_before == feat01_sha_after}",
        )

        (RESULTS_DIR / "t03-denied-trace.json").write_text(serialized + "\n", encoding="utf-8")
        log_lines = [
            "=== T03 Permissions & Denial Verification Log ===",
            *[f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}" for name, ok, detail in checks],
            f"\nSummary: {sum(1 for _, ok, _ in checks if ok)}/{len(checks)} T03 permission & redaction checks passed.",
        ]
        (RESULTS_DIR / "t03-trace-log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

        passed = sum(1 for _, ok, _ in checks if ok)
        print(f"\nSummary: {passed}/{len(checks)} T03 permission & redaction checks passed.")
        return 0 if passed == len(checks) else 1
    finally:
        if prev_env is None:
            os.environ.pop("ADARKWORLD_API_TOKEN", None)
        else:
            os.environ["ADARKWORLD_API_TOKEN"] = prev_env


if __name__ == "__main__":
    raise SystemExit(main())
