#!/usr/bin/env python3
"""
A Dark World Project MCP Server (T02 - MCP Architecture).
Implements JSON-RPC 2.0 Model Context Protocol over BOTH:
  - stdio (--transport stdio) for local IDE / CLI host-managed processes
  - Streamable HTTP (--transport http --port 8765) at POST /mcp

Exposes all 3 MCP primitives:
  - Tools: search_project_specs, get_feature_spec_status, check_ac_test_readiness
  - Resources: adarkworld://project/constraints, adarkworld://specs/FEAT-01..05
  - Prompts: webgl-feature-review, unity-test-plan
"""

from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

T02_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
T01_SRC = REPO_ROOT / "Agentic/03-tool-mcp/T01-tool-schemas/src"
SPECS_DIR = REPO_ROOT / "Agentic/01-prompting/P01-instruction-context-design/outputs"

if str(T01_SRC) not in sys.path:
    sys.path.insert(0, str(T01_SRC))

from adarkworld_spec_tools import execute_tool_call, load_spec, load_tools_catalog  # noqa: E402
from host_validator import make_error, make_success, validate_tool_arguments  # noqa: E402

FEATURE_IDS = ["FEAT-01", "FEAT-02", "FEAT-03", "FEAT-04", "FEAT-05"]

SEARCH_TOOL_DEF: dict[str, Any] = {
    "name": "search_project_specs",
    "description": (
        "Tìm kiếm theo từ khóa trong toàn bộ Feature Specs (FEAT-01..05), "
        "Acceptance Criteria và missing_context của dự án A Dark World."
    ),
    "inputSchema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "Từ khóa cần tìm (ví dụ: Light2D, IndexedDB, Outpost, InputSystem, cooldown).",
            },
            "scope": {
                "type": "string",
                "description": "Phạm vi tìm kiếm.",
                "enum": ["all", "acceptance_criteria", "missing_context"],
                "default": "all",
            },
        },
        "required": ["query"],
        "additionalProperties": false if False else False,
    },
}


def handle_search_project_specs(args: dict[str, Any]) -> dict[str, Any]:
    query = args["query"].strip()
    if len(query) < 2:
        return make_error(
            "QUERY_TOO_SHORT",
            "Search query must be at least 2 characters.",
            invalid_field="query",
            fix_hint="Provide a keyword with at least 2 characters (e.g. 'Light2D' or 'WebGL').",
        )
    scope = args.get("scope", "all")
    q_low = query.lower()
    matches: list[dict[str, Any]] = []

    for fid in FEATURE_IDS:
        spec = load_spec(fid)
        if scope in {"all", "acceptance_criteria"}:
            for ac in spec.get("acceptance_criteria", []):
                blob = f"{ac.get('given', '')} {ac.get('when', '')} {ac.get('then', '')} {ac.get('source_quote', '')}".lower()
                if q_low in blob:
                    matches.append(
                        {
                            "feature_id": fid,
                            "kind": "acceptance_criterion",
                            "item_id": ac.get("ac_id"),
                            "verification_method": ac.get("verification_method"),
                            "excerpt": ac.get("then", "")[:160],
                        }
                    )
        if scope in {"all", "missing_context"}:
            for mc in spec.get("missing_context", []):
                blob = f"{mc.get('field_or_topic', '')} {mc.get('question_for_human', '')}".lower()
                if q_low in blob:
                    matches.append(
                        {
                            "feature_id": fid,
                            "kind": "missing_context",
                            "item_id": mc.get("field_or_topic"),
                            "excerpt": mc.get("question_for_human", "")[:160],
                        }
                    )

    return make_success(
        {
            "query": query,
            "scope": scope,
            "total_matches": len(matches),
            "matches": matches,
        }
    )


class ADarkWorldMCPServer:
    """Protocol handler implementing MCP initialize, tools, resources, and prompts."""

    PROTOCOL_VERSION = "2025-03-26"

    def _all_tools(self) -> dict[str, dict[str, Any]]:
        tools = load_tools_catalog()
        tools["search_project_specs"] = SEARCH_TOOL_DEF
        return tools

    def _list_resources(self) -> list[dict[str, Any]]:
        res = [
            {
                "uri": "adarkworld://project/constraints",
                "name": "project_constraints",
                "description": "Inherited Unity 6000.7.1f1 / URP 2D / WebGL / ScriptableObject rules (CTX-01..04).",
                "mimeType": "application/json",
            }
        ]
        for fid in FEATURE_IDS:
            spec = load_spec(fid)
            res.append(
                {
                    "uri": f"adarkworld://specs/{fid}",
                    "name": fid.lower().replace("-", "_"),
                    "description": f"{fid}: {spec.get('feature_name', '')}",
                    "mimeType": "application/json",
                }
            )
        return res

    def _read_resource(self, uri: str) -> dict[str, Any]:
        if uri == "adarkworld://project/constraints":
            feat01 = load_spec("FEAT-01")
            payload = {
                "project": "A Dark World",
                "unity_version": "6000.7.1f1",
                "constraints": feat01.get("inherited_constraints", []),
            }
            return {
                "contents": [
                    {
                        "uri": uri,
                        "mimeType": "application/json",
                        "text": json.dumps(payload, ensure_ascii=False, indent=2),
                    }
                ]
            }
        if uri.startswith("adarkworld://specs/"):
            fid = uri.split("adarkworld://specs/", 1)[1]
            if fid in FEATURE_IDS:
                spec = load_spec(fid)
                return {
                    "contents": [
                        {
                            "uri": uri,
                            "mimeType": "application/json",
                            "text": json.dumps(spec, ensure_ascii=False, indent=2),
                        }
                    ]
                }
        raise KeyError(f"Resource not found: {uri}")

    def _list_prompts(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "webgl-feature-review",
                "description": "Sinh prompt kiểm tra tính tương thích WebGL, Input System và ScriptableObject cho 1 Feature Spec.",
                "arguments": [
                    {"name": "feature_id", "description": "FEAT-01..FEAT-05", "required": True}
                ],
            },
            {
                "name": "unity-test-plan",
                "description": "Sinh prompt lập kế hoạch test EditMode + PlayMode từ P01 FEAT-*.json và S05 decisions.",
                "arguments": [
                    {"name": "feature_id", "description": "FEAT-01..FEAT-05", "required": True}
                ],
            },
        ]

    def _get_prompt(self, name: str, arguments: dict[str, Any] | None) -> dict[str, Any]:
        args = arguments or {}
        fid = str(args.get("feature_id", ""))
        if fid not in FEATURE_IDS:
            raise ValueError(f"Invalid feature_id '{fid}'; expected one of {FEATURE_IDS}")
        spec = load_spec(fid)
        fname = spec.get("feature_name", fid)
        if name == "webgl-feature-review":
            text = (
                f"Review toàn bộ script C# cho {fid} ({fname}) của A Dark World "
                f"(Unity 6000.7.1f1 URP 2D WebGL): cấm System.IO, Thread.Sleep, Legacy Input, Resources.Load; "
                f"tách asset placeholder qua ScriptableObject và kiểm tra {len(spec.get('acceptance_criteria', []))} Acceptance Criteria."
            )
            return {
                "description": f"WebGL readiness review prompt for {fid}",
                "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
            }
        if name == "unity-test-plan":
            text = (
                f"Lập kế hoạch Unity Test Framework cho {fid} ({fname}): "
                f"sinh NUnit [Test] cho pure logic, [UnityTest] cho Scene/InputSystem, "
                f"và giữ [Ignore] cho {len(spec.get('missing_context', []))} mục missing_context chưa chốt ở S05."
            )
            return {
                "description": f"Unity EditMode/PlayMode test plan prompt for {fid}",
                "messages": [{"role": "user", "content": {"type": "text", "text": text}}],
            }
        raise KeyError(f"Unknown prompt: {name}")

    def handle_message(self, msg: dict[str, Any]) -> dict[str, Any] | None:
        req_id = msg.get("id")
        method = msg.get("method", "")
        params = msg.get("params") or {}

        # JSON-RPC 2.0 notifications have no id and expect no response
        if req_id is None:
            return None

        try:
            if method == "initialize":
                client_proto = str(params.get("protocolVersion", self.PROTOCOL_VERSION))
                negotiated = client_proto if client_proto in {"2024-11-05", "2025-03-26"} else self.PROTOCOL_VERSION
                result: Any = {
                    "protocolVersion": negotiated,
                    "serverInfo": {"name": "adarkworld-project-mcp", "version": "1.0.0"},
                    "capabilities": {
                        "tools": {"listChanged": False},
                        "resources": {"subscribe": False, "listChanged": False},
                        "prompts": {"listChanged": False},
                    },
                }
            elif method == "ping":
                result = {}
            elif method == "tools/list":
                result = {"tools": list(self._all_tools().values())}
            elif method == "tools/call":
                tool_name = params.get("name", "")
                raw_args = params.get("arguments", {})
                if tool_name == "search_project_specs":
                    validated, err = validate_tool_arguments(SEARCH_TOOL_DEF, raw_args)
                    result = err if err is not None else handle_search_project_specs(validated)  # type: ignore[arg-type]
                else:
                    result = execute_tool_call(tool_name, raw_args)
            elif method == "resources/list":
                result = {"resources": self._list_resources()}
            elif method == "resources/read":
                result = self._read_resource(str(params.get("uri", "")))
            elif method == "prompts/list":
                result = {"prompts": self._list_prompts()}
            elif method == "prompts/get":
                result = self._get_prompt(str(params.get("name", "")), params.get("arguments"))
            else:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "error": {"code": -32601, "message": f"Method not found: {method}"},
                }
            return {"jsonrpc": "2.0", "id": req_id, "result": result}
        except KeyError as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32002, "message": str(exc)}}
        except ValueError as exc:
            return {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32602, "message": str(exc)}}


def serve_stdio(core: ADarkWorldMCPServer) -> int:
    sys.stdin.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)  # type: ignore[attr-defined]
    for raw_line in sys.stdin:
        line = raw_line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError as exc:
            err_resp = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
            sys.stdout.write(json.dumps(err_resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
            continue
        resp = core.handle_message(msg)
        if resp is not None:
            sys.stdout.write(json.dumps(resp, ensure_ascii=False) + "\n")
            sys.stdout.flush()
    return 0


def create_http_server(core: ADarkWorldMCPServer, host: str, port: int) -> ThreadingHTTPServer:
    class MCPHttpHandler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return  # Keep HTTP logs quiet during tests

        def do_POST(self) -> None:
            if self.path.rstrip("/") != "/mcp":
                self.send_response(404)
                self.end_headers()
                return
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length).decode("utf-8")
            msg = json.loads(body)
            resp = core.handle_message(msg)
            if resp is None:
                self.send_response(202)
                self.end_headers()
                return
            encoded = json.dumps(resp, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

    return ThreadingHTTPServer((host, port), MCPHttpHandler)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run A Dark World MCP Server over stdio or Streamable HTTP.")
    parser.add_argument("--transport", choices=["stdio", "http"], default="stdio")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    core = ADarkWorldMCPServer()
    if args.transport == "stdio":
        return serve_stdio(core)

    httpd = create_http_server(core, args.host, args.port)
    print(f"[MCP HTTP] Listening on http://{args.host}:{httpd.server_address[1]}/mcp", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
