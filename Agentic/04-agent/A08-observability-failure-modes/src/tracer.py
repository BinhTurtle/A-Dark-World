#!/usr/bin/env python3
"""
Structured Observability Tracer (A08) wrapping A01 Agent Loop.
Assigns a unique trace_id per run, times every tool execution (latency_ms),
logs sanitized arguments (zero leaked secrets), tracks tokens, stop_reason,
and classifies observed failure modes for regression testing.
"""

from __future__ import annotations

import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

A08_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
A01_SRC = REPO_ROOT / "Agentic/04-agent/A01-agent-loop/src"
T03_SRC = REPO_ROOT / "Agentic/03-tool-mcp/T03-permissions-and-boundaries/src"

for p in (A01_SRC, T03_SRC):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from agent_loop import LoopBudgets, ModelDriver, run_agent_loop  # noqa: E402
from policy_enforcer import load_policy, redact_secrets  # noqa: E402


def classify_failure(stop_reason: str, turn_events: list[dict[str, Any]], error_detail: str | None) -> str:
    if stop_reason == "repeated_tool_loop":
        return "FM-02:REPEATED_TOOL_STUCK_LOOP"
    if stop_reason == "timeout_exceeded":
        return "FM-05:UNBOUNDED_SUBPROCESS_HANG"
    if stop_reason == "tool_fatal_error":
        if error_detail and "503" in error_detail:
            return "FM-06:EXTERNAL_CAPACITY_503_FAILURE"
        return "TOOL_FATAL_ERROR"
    if stop_reason == "completed":
        had_enum_err = any(
            "ENUM_VIOLATION" in json.dumps(ev.get("tool_result", {}))
            for ev in turn_events
        )
        if had_enum_err:
            return "FM-01:SCHEMA_ENUM_HALLUCINATION(RECOVERED)"
        return "NONE"
    return stop_reason.upper()


def execute_traced_run(
    eval_id: str,
    goal: str,
    model: ModelDriver,
    tool_fn: Callable[[str, dict[str, Any]], dict[str, Any]],
    budgets: LoopBudgets,
    *,
    clock: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    policy = load_policy()
    trace_id = f"trc-{uuid.uuid4().hex[:10]}"
    started_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    run_t0 = time.perf_counter()
    span_logs: list[dict[str, Any]] = []

    def metered_tool(tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
        t0 = time.perf_counter()
        result = tool_fn(tool_name, args)
        latency_ms = round((time.perf_counter() - t0) * 1000.0, 3)
        span_logs.append(
            {
                "trace_id": trace_id,
                "span_index": len(span_logs) + 1,
                "tool": tool_name,
                "sanitized_args": redact_secrets(args, policy),
                "latency_ms": latency_ms,
                "is_error": bool(result.get("isError") or result.get("fatal")),
            }
        )
        return redact_secrets(result, policy)

    agent_res = run_agent_loop(
        goal,
        model,
        metered_tool,
        budgets,
        clock=clock,
        arg_sanitizer=lambda a: redact_secrets(a, policy),
    ).to_dict()

    total_latency_ms = round((time.perf_counter() - run_t0) * 1000.0, 3)
    failure_class = classify_failure(agent_res["stop_reason"], agent_res["trace"], agent_res["error_detail"])

    return redact_secrets(
        {
            "trace_id": trace_id,
            "eval_id": eval_id,
            "started_at_utc": started_utc,
            "goal": goal,
            "stop_reason": agent_res["stop_reason"],
            "success": agent_res["success"],
            "failure_classification": failure_class,
            "turns_used": agent_res["turns_used"],
            "tokens_used": agent_res["tokens_used"],
            "total_latency_ms": total_latency_ms,
            "error_detail": agent_res["error_detail"],
            "spans": span_logs,
            "turn_trace": agent_res["trace"],
            "final_answer": agent_res["final_answer"],
        },
        policy,
    )
