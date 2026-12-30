#!/usr/bin/env python3
"""
Bounded Agent Loop Runtime (A01 - Agent Loop) for A Dark World.
Implements explicit Observe -> Call Tool -> Evaluate -> Stop with:
  - Hard budgets: max_turns, max_tokens, max_seconds
  - Anti-loop guard: detects identical consecutive failed tool calls
  - Exhaustive StopReason handling (no silent errors swallowed)
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Callable, Protocol


class StopReason(str, Enum):
    COMPLETED = "completed"
    MAX_TURNS_REACHED = "max_turns_reached"
    MAX_TOKENS_EXCEEDED = "max_tokens_exceeded"
    TIMEOUT_EXCEEDED = "timeout_exceeded"
    REPEATED_TOOL_LOOP = "repeated_tool_loop"
    TOOL_FATAL_ERROR = "tool_fatal_error"
    MODEL_MALFORMED_OUTPUT = "model_malformed_output"


@dataclass(frozen=True)
class LoopBudgets:
    max_turns: int = 6
    max_tokens: int = 4000
    max_seconds: float = 10.0
    max_repeated_failures: int = 2


@dataclass
class ModelTurnDecision:
    """Single step returned by a model driver."""
    action: str  # "call_tool" | "finish"
    thought: str
    tool_name: str = ""
    arguments: dict[str, Any] = field(default_factory=dict)
    final_answer: str = ""
    input_tokens: int = 0
    output_tokens: int = 0


class ModelDriver(Protocol):
    def next_step(self, observation_history: list[dict[str, Any]], goal: str) -> ModelTurnDecision:
        ...


ToolExecutor = Callable[[str, dict[str, Any]], dict[str, Any]]


@dataclass
class AgentRunResult:
    goal: str
    stop_reason: StopReason
    success: bool
    turns_used: int
    tokens_used: int
    elapsed_seconds: float
    final_answer: str
    error_detail: str | None
    trace: list[dict[str, Any]]

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["stop_reason"] = self.stop_reason.value
        return d


def _call_signature(tool_name: str, arguments: dict[str, Any]) -> str:
    raw = json.dumps({"tool": tool_name, "arguments": arguments}, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


def run_agent_loop(
    goal: str,
    model: ModelDriver,
    execute_tool: ToolExecutor,
    budgets: LoopBudgets,
    *,
    clock: Callable[[], float] = time.monotonic,
    arg_sanitizer: Callable[[dict[str, Any]], dict[str, Any]] | None = None,
) -> AgentRunResult:
    start_t = clock()
    history: list[dict[str, Any]] = []
    tokens_used = 0
    turns_used = 0
    last_failed_sig: str | None = None
    consecutive_same_fail = 0

    while True:
        elapsed = clock() - start_t
        if elapsed >= budgets.max_seconds:
            return AgentRunResult(
                goal=goal,
                stop_reason=StopReason.TIMEOUT_EXCEEDED,
                success=False,
                turns_used=turns_used,
                tokens_used=tokens_used,
                elapsed_seconds=round(elapsed, 4),
                final_answer="",
                error_detail=f"Elapsed {elapsed:.3f}s reached max_seconds={budgets.max_seconds}s.",
                trace=history,
            )

        if turns_used >= budgets.max_turns:
            return AgentRunResult(
                goal=goal,
                stop_reason=StopReason.MAX_TURNS_REACHED,
                success=False,
                turns_used=turns_used,
                tokens_used=tokens_used,
                elapsed_seconds=round(elapsed, 4),
                final_answer="",
                error_detail=f"Exhausted max_turns={budgets.max_turns} without task completion.",
                trace=history,
            )

        if tokens_used >= budgets.max_tokens:
            return AgentRunResult(
                goal=goal,
                stop_reason=StopReason.MAX_TOKENS_EXCEEDED,
                success=False,
                turns_used=turns_used,
                tokens_used=tokens_used,
                elapsed_seconds=round(elapsed, 4),
                final_answer="",
                error_detail=f"Cumulative tokens={tokens_used} reached max_tokens={budgets.max_tokens}.",
                trace=history,
            )

        # Observe + Model proposal
        turns_used += 1
        try:
            decision = model.next_step(history, goal)
        except Exception as exc:  # noqa: BLE001 - explicit surface, never silent
            return AgentRunResult(
                goal=goal,
                stop_reason=StopReason.MODEL_MALFORMED_OUTPUT,
                success=False,
                turns_used=turns_used,
                tokens_used=tokens_used,
                elapsed_seconds=round(clock() - start_t, 4),
                final_answer="",
                error_detail=f"Model decision failure on turn {turns_used}: {type(exc).__name__}: {exc}",
                trace=history,
            )

        turn_tokens = max(0, decision.input_tokens) + max(0, decision.output_tokens)
        tokens_used += turn_tokens

        # Check token limit immediately after model output BEFORE expensive/risky execution
        if tokens_used > budgets.max_tokens:
            history.append(
                {
                    "turn": turns_used,
                    "action": decision.action,
                    "thought": decision.thought,
                    "turn_tokens": turn_tokens,
                    "cumulative_tokens": tokens_used,
                    "evaluation": "Stopped before tool execution: token budget exceeded.",
                }
            )
            return AgentRunResult(
                goal=goal,
                stop_reason=StopReason.MAX_TOKENS_EXCEEDED,
                success=False,
                turns_used=turns_used,
                tokens_used=tokens_used,
                elapsed_seconds=round(clock() - start_t, 4),
                final_answer="",
                error_detail=f"Tokens {tokens_used} exceeded max_tokens={budgets.max_tokens} on turn {turns_used}.",
                trace=history,
            )

        if decision.action == "finish":
            history.append(
                {
                    "turn": turns_used,
                    "action": "finish",
                    "thought": decision.thought,
                    "turn_tokens": turn_tokens,
                    "cumulative_tokens": tokens_used,
                    "evaluation": "Goal verified and completed.",
                }
            )
            return AgentRunResult(
                goal=goal,
                stop_reason=StopReason.COMPLETED,
                success=True,
                turns_used=turns_used,
                tokens_used=tokens_used,
                elapsed_seconds=round(clock() - start_t, 4),
                final_answer=decision.final_answer,
                error_detail=None,
                trace=history,
            )

        if decision.action != "call_tool" or not decision.tool_name:
            return AgentRunResult(
                goal=goal,
                stop_reason=StopReason.MODEL_MALFORMED_OUTPUT,
                success=False,
                turns_used=turns_used,
                tokens_used=tokens_used,
                elapsed_seconds=round(clock() - start_t, 4),
                final_answer="",
                error_detail=f"Invalid model action '{decision.action}' or empty tool_name on turn {turns_used}.",
                trace=history,
            )

        # Wall-clock check before dispatching tool
        elapsed_before_tool = clock() - start_t
        if elapsed_before_tool >= budgets.max_seconds:
            return AgentRunResult(
                goal=goal,
                stop_reason=StopReason.TIMEOUT_EXCEEDED,
                success=False,
                turns_used=turns_used,
                tokens_used=tokens_used,
                elapsed_seconds=round(elapsed_before_tool, 4),
                final_answer="",
                error_detail=f"Timed out at {elapsed_before_tool:.3f}s before executing '{decision.tool_name}'.",
                trace=history,
            )

        recorded_args = arg_sanitizer(decision.arguments) if arg_sanitizer is not None else decision.arguments

        # Execute tool with strict exception capturing
        try:
            tool_res = execute_tool(decision.tool_name, decision.arguments)
        except Exception as exc:  # noqa: BLE001 - zero silent failures
            err_msg = f"Unhandled tool exception in '{decision.tool_name}': {type(exc).__name__}: {exc}"
            history.append(
                {
                    "turn": turns_used,
                    "action": "call_tool",
                    "tool": decision.tool_name,
                    "arguments": recorded_args,
                    "turn_tokens": turn_tokens,
                    "cumulative_tokens": tokens_used,
                    "fatal_exception": err_msg,
                }
            )
            return AgentRunResult(
                goal=goal,
                stop_reason=StopReason.TOOL_FATAL_ERROR,
                success=False,
                turns_used=turns_used,
                tokens_used=tokens_used,
                elapsed_seconds=round(clock() - start_t, 4),
                final_answer="",
                error_detail=err_msg,
                trace=history,
            )

        if bool(tool_res.get("fatal")):
            err_msg = f"Fatal error reported by '{decision.tool_name}': {tool_res.get('error', 'unknown fatal error')}"
            history.append(
                {
                    "turn": turns_used,
                    "action": "call_tool",
                    "tool": decision.tool_name,
                    "arguments": recorded_args,
                    "tool_result": tool_res,
                    "turn_tokens": turn_tokens,
                    "cumulative_tokens": tokens_used,
                    "evaluation": "Fatal tool error halted loop.",
                }
            )
            return AgentRunResult(
                goal=goal,
                stop_reason=StopReason.TOOL_FATAL_ERROR,
                success=False,
                turns_used=turns_used,
                tokens_used=tokens_used,
                elapsed_seconds=round(clock() - start_t, 4),
                final_answer="",
                error_detail=err_msg,
                trace=history,
            )

        is_err = bool(tool_res.get("isError"))
        sig = _call_signature(decision.tool_name, decision.arguments)
        if is_err:
            if sig == last_failed_sig:
                consecutive_same_fail += 1
            else:
                last_failed_sig = sig
                consecutive_same_fail = 1
        else:
            last_failed_sig = None
            consecutive_same_fail = 0

        history.append(
            {
                "turn": turns_used,
                "action": "call_tool",
                "thought": decision.thought,
                "tool": decision.tool_name,
                "arguments": recorded_args,
                "isError": is_err,
                "tool_result": tool_res,
                "turn_tokens": turn_tokens,
                "cumulative_tokens": tokens_used,
                "evaluation": "Tool returned recoverable error; feeding back to model." if is_err else "Tool succeeded.",
            }
        )

        if consecutive_same_fail >= budgets.max_repeated_failures:
            return AgentRunResult(
                goal=goal,
                stop_reason=StopReason.REPEATED_TOOL_LOOP,
                success=False,
                turns_used=turns_used,
                tokens_used=tokens_used,
                elapsed_seconds=round(clock() - start_t, 4),
                final_answer="",
                error_detail=(
                    f"Tool '{decision.tool_name}' failed {consecutive_same_fail} consecutive times "
                    "with identical arguments; halting loop."
                ),
                trace=history,
            )
