#!/usr/bin/env python3
"""
O02 Retries, Backoff, Idempotency & Budget Orchestrator for A Dark World.
Features:
  1. Classifies failures strictly into TRANSIENT (retryable) vs PERMANENT (immediate stop).
  2. Enforces bounded retries with exponential backoff (base * 2^attempt).
  3. Uses IdempotencyLedger so retrying after a transient failure NEVER repeats side effects.
  4. Tracks token/step budgets and degrades gracefully on exhaustion by returning
     best_so_far results + explicit status="partial_budget_exhausted".
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any, Callable


class ErrorKind(str, Enum):
    TRANSIENT = "transient"
    PERMANENT = "permanent"


class ToolCallError(RuntimeError):
    def __init__(self, kind: ErrorKind, code: str, message: str) -> None:
        super().__init__(message)
        self.kind = kind
        self.code = code
        self.message = message


@dataclass(frozen=True)
class RetryBudgetPolicy:
    max_retries: int = 3
    base_backoff_seconds: float = 0.2
    backoff_multiplier: float = 2.0
    max_tokens_budget: int = 1000
    max_cost_units: float = 10.0


@dataclass
class StepSpec:
    step_id: str
    tool_name: str
    payload: dict[str, Any]
    estimated_tokens: int
    estimated_cost: float
    is_mutating: bool = False


class IdempotencyLedger:
    """Prevents duplicate side effects when retrying mutating calls."""

    def __init__(self) -> None:
        self._committed: dict[str, dict[str, Any]] = {}
        self.side_effect_counts: dict[str, int] = {}

    @staticmethod
    def make_key(step_id: str, tool_name: str, payload: dict[str, Any]) -> str:
        raw = json.dumps({"step": step_id, "tool": tool_name, "payload": payload}, sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def has_committed(self, key: str) -> bool:
        return key in self._committed

    def get_committed(self, key: str) -> dict[str, Any]:
        return self._committed[key]

    def record_commit(self, key: str, result: dict[str, Any]) -> None:
        self._committed[key] = result
        self.side_effect_counts[key] = self.side_effect_counts.get(key, 0) + 1


def execute_step_with_retry(
    step: StepSpec,
    handler: Callable[[StepSpec, str], dict[str, Any]],
    policy: RetryBudgetPolicy,
    ledger: IdempotencyLedger,
    *,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    idem_key = IdempotencyLedger.make_key(step.step_id, step.tool_name, step.payload)
    attempts_log: list[dict[str, Any]] = []
    backoffs_recorded: list[float] = []

    for attempt in range(policy.max_retries + 1):
        # Idempotency check BEFORE invoking tool again on retry
        if step.is_mutating and ledger.has_committed(idem_key):
            cached = ledger.get_committed(idem_key)
            attempts_log.append(
                {
                    "attempt": attempt + 1,
                    "status": "idempotent_short_circuit",
                    "idempotency_key": idem_key,
                }
            )
            return {
                "ok": True,
                "step_id": step.step_id,
                "attempts": attempts_log,
                "backoffs_seconds": backoffs_recorded,
                "idempotency_key": idem_key,
                "result": cached,
            }

        try:
            res = handler(step, idem_key)
            if step.is_mutating:
                ledger.record_commit(idem_key, res)
            attempts_log.append({"attempt": attempt + 1, "status": "ok"})
            return {
                "ok": True,
                "step_id": step.step_id,
                "attempts": attempts_log,
                "backoffs_seconds": backoffs_recorded,
                "idempotency_key": idem_key,
                "result": res,
            }
        except ToolCallError as exc:
            attempts_log.append(
                {
                    "attempt": attempt + 1,
                    "status": "error",
                    "error_kind": exc.kind.value,
                    "error_code": exc.code,
                    "message": exc.message,
                }
            )
            if exc.kind == ErrorKind.PERMANENT:
                return {
                    "ok": False,
                    "step_id": step.step_id,
                    "stop_reason": "permanent_error_no_retry",
                    "attempts": attempts_log,
                    "backoffs_seconds": backoffs_recorded,
                    "error": {"kind": exc.kind.value, "code": exc.code, "message": exc.message},
                }

            if attempt >= policy.max_retries:
                return {
                    "ok": False,
                    "step_id": step.step_id,
                    "stop_reason": "max_retries_exhausted",
                    "attempts": attempts_log,
                    "backoffs_seconds": backoffs_recorded,
                    "error": {"kind": exc.kind.value, "code": exc.code, "message": exc.message},
                }

            delay = round(policy.base_backoff_seconds * (policy.backoff_multiplier ** attempt), 4)
            backoffs_recorded.append(delay)
            sleep_fn(delay)

    raise AssertionError("Unreachable")


def run_budgeted_pipeline(
    steps: list[StepSpec],
    handler: Callable[[StepSpec, str], dict[str, Any]],
    policy: RetryBudgetPolicy,
    ledger: IdempotencyLedger,
    *,
    sleep_fn: Callable[[float], None] = time.sleep,
) -> dict[str, Any]:
    tokens_used = 0
    cost_used = 0.0
    completed_outputs: list[dict[str, Any]] = []
    failed_step: dict[str, Any] | None = None
    pending_steps: list[str] = []

    for idx, step in enumerate(steps):
        if (tokens_used + step.estimated_tokens > policy.max_tokens_budget) or (
            cost_used + step.estimated_cost > policy.max_cost_units
        ):
            pending_steps = [s.step_id for s in steps[idx:]]
            return {
                "status": "partial_budget_exhausted",
                "budget_usage": {
                    "tokens_used": tokens_used,
                    "max_tokens_budget": policy.max_tokens_budget,
                    "cost_used": round(cost_used, 3),
                    "max_cost_units": policy.max_cost_units,
                },
                "completed_count": len(completed_outputs),
                "total_steps": len(steps),
                "best_so_far": completed_outputs,
                "pending_steps": pending_steps,
                "note": "Returned all verified partial outputs safely instead of crashing or losing work.",
            }

        step_outcome = execute_step_with_retry(step, handler, policy, ledger, sleep_fn=sleep_fn)
        tokens_used += step.estimated_tokens * len(step_outcome["attempts"])
        cost_used += step.estimated_cost * len(step_outcome["attempts"])

        if not step_outcome["ok"]:
            failed_step = step_outcome
            pending_steps = [s.step_id for s in steps[idx + 1 :]]
            return {
                "status": f"partial_stopped_on_{step_outcome['stop_reason']}",
                "budget_usage": {
                    "tokens_used": tokens_used,
                    "max_tokens_budget": policy.max_tokens_budget,
                    "cost_used": round(cost_used, 3),
                    "max_cost_units": policy.max_cost_units,
                },
                "completed_count": len(completed_outputs),
                "total_steps": len(steps),
                "best_so_far": completed_outputs,
                "failed_step": failed_step,
                "pending_steps": pending_steps,
            }

        completed_outputs.append(step_outcome)

    return {
        "status": "completed",
        "budget_usage": {
            "tokens_used": tokens_used,
            "max_tokens_budget": policy.max_tokens_budget,
            "cost_used": round(cost_used, 3),
            "max_cost_units": policy.max_cost_units,
        },
        "completed_count": len(completed_outputs),
        "total_steps": len(steps),
        "best_so_far": completed_outputs,
        "pending_steps": [],
    }
