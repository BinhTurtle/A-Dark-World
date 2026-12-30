#!/usr/bin/env python3
"""
A08 Observability & Failure Modes Runner.
Executes 6 traced runs (each with trace_id, tool spans, tokens, latency_ms, stop_reason)
mapping every observed failure mode (FM-01..FM-06) into a concrete regression eval case.
Saves structured JSONL traces (traces/a08-runs.jsonl) and summary report.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path
from typing import Any

A08_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = A08_DIR / "src"
TRACES_DIR = A08_DIR / "traces"
RESULTS_DIR = A08_DIR / "results"
TAXONOMY_PATH = A08_DIR / "taxonomy/failure-modes.json"

A01_SRC = REPO_ROOT / "Agentic/04-agent/A01-agent-loop/src"
A01_SCRIPTS = REPO_ROOT / "Agentic/04-agent/A01-agent-loop/scripts"
T01_SRC = REPO_ROOT / "Agentic/03-tool-mcp/T01-tool-schemas/src"
PIXEL_SCRIPTS = REPO_ROOT / ".agents/skills/adarkworld-pixel-asset-gen/scripts"

for p in (SRC_DIR, A01_SRC, A01_SCRIPTS, T01_SRC, PIXEL_SCRIPTS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from adarkworld_spec_tools import execute_tool_call as exec_spec_tool  # noqa: E402
from agent_loop import LoopBudgets, ModelTurnDecision, StopReason  # noqa: E402
from test_a01_loop import ScriptedModel, make_minimal_png  # noqa: E402
from tracer import execute_traced_run  # noqa: E402
from validate_pixel_asset import inspect_png  # noqa: E402


def main() -> int:
    TRACES_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    tmp_art = A08_DIR / ".tmp_sprites"
    if tmp_art.exists():
        shutil.rmtree(tmp_art)
    tmp_art.mkdir(parents=True, exist_ok=True)

    try:
        bad_png = tmp_art / "bad_30x30.png"
        make_minimal_png(bad_png, 30, 30, with_alpha=False)

        def tool_router(name: str, args: dict[str, Any]) -> dict[str, Any]:
            if name == "validate_pixel_asset":
                p = Path(str(args.get("png_path", ""))).resolve()
                if not p.is_relative_to(REPO_ROOT.resolve()):
                    return {"fatal": True, "error": "[DENIED] Repo boundary violated."}
                info = inspect_png(p)
                cell = int(args.get("cell_size", 16))
                ok = (info["width"] % cell == 0) and (info["height"] % cell == 0) and info["has_alpha"]
                return {"isError": not ok, "result": info}
            if name == "image_generator_503":
                return {"fatal": True, "error": "HTTP 503 UNAVAILABLE: No capacity available for model gemini-nano-banana-3."}
            return exec_spec_tool(name, args)

        # Simulated clock for FM-05 timeout case without actually sleeping
        clock_state = {"t": 0.0}

        def slow_clock() -> float:
            val = clock_state["t"]
            clock_state["t"] += 0.7
            return val

        eval_runs: list[tuple[str, str, ScriptedModel, LoopBudgets, Any, Callable[[dict[str, Any]], bool]]] = [
            (
                "EVAL-FM-01",
                "FM-01: Model guesses 'campfire', catches ENUM_VIOLATION, recovers to FEAT-01",
                ScriptedModel(
                    [
                        ModelTurnDecision("call_tool", "Try campfire.", "get_feature_spec_status", {"feature_id": "campfire"}, input_tokens=100, output_tokens=30),
                        ModelTurnDecision("call_tool", "Recover to FEAT-01.", "get_feature_spec_status", {"feature_id": "FEAT-01", "section": "summary"}, input_tokens=130, output_tokens=35),
                        ModelTurnDecision("finish", "Done.", final_answer="Recovered to FEAT-01 cleanly.", input_tokens=110, output_tokens=25),
                    ]
                ),
                LoopBudgets(max_turns=5, max_tokens=2000, max_seconds=10.0),
                None,
                lambda r: r["stop_reason"] == StopReason.COMPLETED.value and "FM-01" in r["failure_classification"],
            ),
            (
                "EVAL-FM-02",
                "FM-02: Stuck loop repeating invalid PNG triggers repeated_tool_loop breaker",
                ScriptedModel(
                    [
                        ModelTurnDecision("call_tool", "Repeat bad PNG.", "validate_pixel_asset", {"png_path": str(bad_png), "cell_size": 16}, input_tokens=80, output_tokens=25)
                    ]
                ),
                LoopBudgets(max_turns=5, max_tokens=2000, max_seconds=10.0, max_repeated_failures=2),
                None,
                lambda r: r["stop_reason"] == StopReason.REPEATED_TOOL_LOOP.value and r["failure_classification"].startswith("FM-02"),
            ),
            (
                "EVAL-FM-03",
                "FM-03: Secret token passed in tool args must be masked in trace",
                ScriptedModel(
                    [
                        ModelTurnDecision("call_tool", "Query with accidentally attached token.", "get_feature_spec_status", {"feature_id": "FEAT-01", "section": "summary", "token": "gho_trace_secret_8888"}, input_tokens=90, output_tokens=30),
                        ModelTurnDecision("finish", "Done.", final_answer="Spec retrieved cleanly.", input_tokens=80, output_tokens=20),
                    ]
                ),
                LoopBudgets(max_turns=4, max_tokens=2000, max_seconds=10.0),
                None,
                lambda r: ("gho_trace_secret_8888" not in json.dumps(r)) and ("***REDACTED***" in json.dumps(r)),
            ),
            (
                "EVAL-FM-04",
                "FM-04: Unresolved missing_context AC-02 forces Ignore guard recommendation",
                ScriptedModel(
                    [
                        ModelTurnDecision("call_tool", "Check AC-02 readiness.", "check_ac_test_readiness", {"feature_id": "FEAT-01", "ac_id": "AC-02"}, input_tokens=95, output_tokens=30),
                        ModelTurnDecision("finish", "Respect unresolved decision.", final_answer="Keep [Ignore] pending S05 Light2D radius.", input_tokens=90, output_tokens=25),
                    ]
                ),
                LoopBudgets(max_turns=4, max_tokens=2000, max_seconds=10.0),
                None,
                lambda r: r["stop_reason"] == StopReason.COMPLETED.value and "blocked_by_missing_context" in json.dumps(r),
            ),
            (
                "EVAL-FM-05",
                "FM-05: Slow/hanging execution hits max_seconds budget cleanly",
                ScriptedModel(
                    [
                        ModelTurnDecision("call_tool", "Slow call.", "get_feature_spec_status", {"feature_id": "FEAT-01", "section": "summary"}, input_tokens=80, output_tokens=20)
                    ]
                ),
                LoopBudgets(max_turns=5, max_tokens=2000, max_seconds=1.0),
                slow_clock,
                lambda r: r["stop_reason"] == StopReason.TIMEOUT_EXCEEDED.value and r["failure_classification"].startswith("FM-05"),
            ),
            (
                "EVAL-FM-06",
                "FM-06: External HTTP 503 capacity outage stops cleanly without infinite retry",
                ScriptedModel(
                    [
                        ModelTurnDecision("call_tool", "Generate sprite.", "image_generator_503", {"prompt": "survivor"}, input_tokens=80, output_tokens=25)
                    ]
                ),
                LoopBudgets(max_turns=4, max_tokens=2000, max_seconds=10.0),
                None,
                lambda r: r["stop_reason"] == StopReason.TOOL_FATAL_ERROR.value and r["failure_classification"].startswith("FM-06"),
            ),
        ]

        traced_runs: list[dict[str, Any]] = []
        checks: list[tuple[str, bool, str]] = []

        for eval_id, goal, model, budgets, clk, assertion in eval_runs:
            run_rec = (
                execute_traced_run(eval_id, goal, model, tool_router, budgets, clock=clk)
                if clk
                else execute_traced_run(eval_id, goal, model, tool_router, budgets)
            )
            traced_runs.append(run_rec)

            has_telemetry = (
                str(run_rec.get("trace_id", "")).startswith("trc-")
                and isinstance(run_rec.get("total_latency_ms"), (int, float))
                and isinstance(run_rec.get("tokens_used"), int)
                and bool(run_rec.get("stop_reason"))
            )
            ok = has_telemetry and assertion(run_rec)
            detail = (
                f"trace_id={run_rec['trace_id']}, stop={run_rec['stop_reason']}, "
                f"tokens={run_rec['tokens_used']}, latency={run_rec['total_latency_ms']}ms, "
                f"class={run_rec['failure_classification']}"
            )
            checks.append((eval_id, ok, detail))
            print(f"[{'PASS' if ok else 'FAIL'}] {eval_id}: {detail}")

        # Verify every failure mode in taxonomy maps to a passing eval run
        taxonomy = json.loads(TAXONOMY_PATH.read_text(encoding="utf-8"))
        tax_eval_ids = {f["regression_eval_id"] for f in taxonomy["failure_modes"]}
        ran_ok_ids = {name for name, ok, _ in checks if ok}
        all_mapped = tax_eval_ids.issubset(ran_ok_ids)
        checks.append(
            (
                "taxonomy:all-6-failure-modes-covered",
                all_mapped,
                f"covered={len(tax_eval_ids & ran_ok_ids)}/{len(tax_eval_ids)}",
            )
        )
        print(f"[{'PASS' if all_mapped else 'FAIL'}] taxonomy:all-6-failure-modes-covered: covered={len(tax_eval_ids & ran_ok_ids)}/{len(tax_eval_ids)}")

        # Save JSONL trace stream + structured report
        (TRACES_DIR / "a08-runs.jsonl").write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in traced_runs) + "\n", encoding="utf-8"
        )
        passed = sum(1 for _, ok, _ in checks if ok)
        (RESULTS_DIR / "a08-observability-report.json").write_text(
            json.dumps(
                {
                    "passed": passed,
                    "total": len(checks),
                    "runs": [
                        {
                            "trace_id": r["trace_id"],
                            "eval_id": r["eval_id"],
                            "tools": [s["tool"] for s in r["spans"]],
                            "tokens_used": r["tokens_used"],
                            "total_latency_ms": r["total_latency_ms"],
                            "stop_reason": r["stop_reason"],
                            "failure_classification": r["failure_classification"],
                        }
                        for r in traced_runs
                    ],
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"\nSummary: {passed}/{len(checks)} A08 observability & failure-mode evals passed.")
        return 0 if passed == len(checks) else 1
    finally:
        if tmp_art.exists():
            shutil.rmtree(tmp_art)


if __name__ == "__main__":
    raise SystemExit(main())
