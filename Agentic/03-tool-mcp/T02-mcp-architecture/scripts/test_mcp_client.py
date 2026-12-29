#!/usr/bin/env python3
"""
Real MCP Client verification runner (T02 - MCP Architecture).
Tests adarkworld_mcp_server.py over BOTH:
  1. stdio subprocess pipe (initialize -> tools/list -> tools/call -> resources/list -> resources/read -> prompts/list -> prompts/get)
  2. Streamable HTTP local endpoint (POST http://127.0.0.1:<port>/mcp)
Saves full JSON-RPC trace to results/t02-client-trace.json.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
import urllib.request
from pathlib import Path
from typing import Any

T02_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
SERVER_SCRIPT = T02_DIR / "server/adarkworld_mcp_server.py"
RESULTS_DIR = T02_DIR / "results"

sys.path.insert(0, str(T02_DIR / "server"))
from adarkworld_mcp_server import ADarkWorldMCPServer, create_http_server  # noqa: E402


def run_stdio_client(results: list[tuple[str, bool, str]], trace: dict[str, Any]) -> None:
    proc = subprocess.Popen(
        [sys.executable, str(SERVER_SCRIPT), "--transport", "stdio"],
        cwd=str(REPO_ROOT),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
    )
    assert proc.stdin is not None and proc.stdout is not None

    def rpc(req_id: int | None, method: str, params: dict[str, Any] | None = None) -> dict[str, Any] | None:
        msg: dict[str, Any] = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        if req_id is not None:
            msg["id"] = req_id
        proc.stdin.write(json.dumps(msg, ensure_ascii=False) + "\n")
        proc.stdin.flush()
        if req_id is None:
            return None
        line = proc.stdout.readline()
        return json.loads(line)

    try:
        init_res = rpc(1, "initialize", {"clientInfo": {"name": "t02-stdio-client", "version": "1.0.0"}})
        rpc(None, "notifications/initialized")
        tools_res = rpc(2, "tools/list")
        search_res = rpc(
            3,
            "tools/call",
            {"name": "search_project_specs", "arguments": {"query": "URP 2D", "scope": "all"}},
        )
        res_list = rpc(4, "resources/list")
        res_read = rpc(5, "resources/read", {"uri": "adarkworld://project/constraints"})
        prm_list = rpc(6, "prompts/list")
        prm_get = rpc(7, "prompts/get", {"name": "webgl-feature-review", "arguments": {"feature_id": "FEAT-01"}})

        trace["stdio"] = {
            "initialize": init_res,
            "tools_list_names": [t["name"] for t in tools_res["result"]["tools"]],  # type: ignore[index]
            "search_project_specs_URP_2D": json.loads(search_res["result"]["content"][0]["text"]),  # type: ignore[index]
            "resources_list_uris": [r["uri"] for r in res_list["result"]["resources"]],  # type: ignore[index]
            "resources_read_constraints": json.loads(res_read["result"]["contents"][0]["text"]),  # type: ignore[index]
            "prompts_list_names": [p["name"] for p in prm_list["result"]["prompts"]],  # type: ignore[index]
            "prompts_get_webgl_review": prm_get["result"],  # type: ignore[index]
        }

        def rec(name: str, ok: bool, detail: str) -> None:
            results.append((name, ok, detail))
            print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

        rec(
            "stdio:initialize",
            init_res["result"]["serverInfo"]["name"] == "adarkworld-project-mcp",  # type: ignore[index]
            f"protocol={init_res['result']['protocolVersion']}",  # type: ignore[index]
        )
        rec(
            "stdio:tools/list+call",
            len(trace["stdio"]["tools_list_names"]) == 3
            and trace["stdio"]["search_project_specs_URP_2D"]["total_matches"] >= 3,
            f"tools={trace['stdio']['tools_list_names']}, URP_2D_matches={trace['stdio']['search_project_specs_URP_2D']['total_matches']}",
        )
        rec(
            "stdio:resources/list+read",
            len(trace["stdio"]["resources_list_uris"]) == 6
            and len(trace["stdio"]["resources_read_constraints"]["constraints"]) == 4,
            f"resources={len(trace['stdio']['resources_list_uris'])}, constraints=CTX-01..04",
        )
        rec(
            "stdio:prompts/list+get",
            len(trace["stdio"]["prompts_list_names"]) == 2
            and "FEAT-01" in trace["stdio"]["prompts_get_webgl_review"]["messages"][0]["content"]["text"],
            f"prompts={trace['stdio']['prompts_list_names']}",
        )
    finally:
        proc.stdin.close()
        proc.wait(timeout=5)


def run_http_client(results: list[tuple[str, bool, str]], trace: dict[str, Any]) -> None:
    core = ADarkWorldMCPServer()
    httpd = create_http_server(core, "127.0.0.1", 0)
    port = httpd.server_address[1]
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    endpoint = f"http://127.0.0.1:{port}/mcp"

    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def post_rpc(req_id: int, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        payload: dict[str, Any] = {"jsonrpc": "2.0", "id": req_id, "method": method}
        if params is not None:
            payload["params"] = params
        req = urllib.request.Request(
            endpoint,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with opener.open(req, timeout=5) as resp:
            return json.loads(resp.read().decode("utf-8"))

    try:
        http_init = post_rpc(10, "initialize", {"clientInfo": {"name": "t02-http-client", "version": "1.0.0"}})
        http_call = post_rpc(
            11,
            "tools/call",
            {"name": "get_feature_spec_status", "arguments": {"feature_id": "FEAT-04", "section": "summary"}},
        )
        parsed = json.loads(http_call["result"]["content"][0]["text"])
        trace["streamable_http"] = {
            "endpoint": endpoint,
            "initialize": http_init["result"],
            "feat04_summary": parsed,
        }
        ok = (
            http_init["result"]["serverInfo"]["name"] == "adarkworld-project-mcp"
            and parsed.get("feature_id") == "FEAT-04"
            and not http_call["result"].get("isError")
        )
        results.append(("streamable_http:POST /mcp", ok, f"endpoint={endpoint}, feature={parsed.get('feature_id')}"))
        print(f"[{'PASS' if ok else 'FAIL'}] streamable_http:POST /mcp: endpoint={endpoint}, feature={parsed.get('feature_id')}")
    finally:
        httpd.shutdown()
        httpd.server_close()


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    results: list[tuple[str, bool, str]] = []
    trace: dict[str, Any] = {}

    run_stdio_client(results, trace)
    run_http_client(results, trace)

    (RESULTS_DIR / "t02-client-trace.json").write_text(
        json.dumps(trace, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print(f"\nSummary: {passed}/{total} T02 dual-transport MCP client checks passed.")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
