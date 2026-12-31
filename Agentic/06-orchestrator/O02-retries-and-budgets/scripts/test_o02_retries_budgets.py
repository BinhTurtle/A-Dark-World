#!/usr/bin/env python3
"""
O02 Retries & Budgets verification suite.
Tests 4 critical guarantees:
  1. Transient error (HTTP 503) retries with exponential backoff (0.2s -> 0.4s) and recovers cleanly.
  2. Permanent error (ENUM_VIOLATION / 403) stops immediately on attempt 1 with ZERO retries.
  3. IdempotencyLedger prevents duplicate side effects when retry follows a committed write whose ACK timed out.
  4. Budget exhaustion gracefully returns best_so_far + status='partial_budget_exhausted'.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

O02_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = O02_DIR / "src"
RESULTS_DIR = O02_DIR / "results"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from retry_budget_executor import (  # noqa: E402
    ErrorKind,
    IdempotencyLedger,
    RetryBudgetPolicy,
    StepSpec,
    ToolCallError,
    execute_step_with_retry,
    run_budgeted_pipeline,
)


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    checks: list[tuple[str, bool, str]] = []
    recorded_sleep_delays: list[float] = []
    logs: dict[str, Any] = {}

    def fake_sleep(sec: float) -> None:
        recorded_sleep_delays.append(sec)

    def rec(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    policy = RetryBudgetPolicy(max_retries=3, base_backoff_seconds=0.2, backoff_multiplier=2.0, max_tokens_budget=900, max_cost_units=6.0)

    # 1. Transient HTTP 503 -> exponential backoff (0.2s, 0.4s) -> succeeds on attempt 3
    attempts_503 = {"n": 0}

    def transient_handler(step: StepSpec, idem_key: str) -> dict[str, Any]:
        attempts_503["n"] += 1
        if attempts_503["n"] <= 2:
            raise ToolCallError(ErrorKind.TRANSIENT, "HTTP_503", "image-generator capacity temporarily unavailable")
        return {"sprite": "campfire_4states_64x16.png"}

    ledger1 = IdempotencyLedger()
    r_trans = execute_step_with_retry(
        StepSpec("step-gen-sprite", "image-generator", {"asset": "campfire"}, 200, 1.5),
        transient_handler,
        policy,
        ledger1,
        sleep_fn=fake_sleep,
    )
    logs["transient_recovery"] = r_trans
    rec(
        "retry:transient-exponential-backoff",
        r_trans["ok"] and len(r_trans["attempts"]) == 3 and r_trans["backoffs_seconds"] == [0.2, 0.4],
        f"attempts={len(r_trans['attempts'])}, backoffs={r_trans['backoffs_seconds']}",
    )

    # 2. Permanent ENUM_VIOLATION -> stops on attempt 1 with 0 retries
    perm_calls = {"n": 0}

    def permanent_handler(step: StepSpec, idem_key: str) -> dict[str, Any]:
        perm_calls["n"] += 1
        raise ToolCallError(ErrorKind.PERMANENT, "ENUM_VIOLATION", "Invalid feature_id 'campfire'")

    r_perm = execute_step_with_retry(
        StepSpec("step-bad-enum", "get_feature_spec_status", {"feature_id": "campfire"}, 100, 0.5),
        permanent_handler,
        policy,
        IdempotencyLedger(),
        sleep_fn=fake_sleep,
    )
    logs["permanent_no_retry"] = r_perm
    rec(
        "retry:permanent-error-no-retry",
        (not r_perm["ok"]) and perm_calls["n"] == 1 and r_perm["stop_reason"] == "permanent_error_no_retry",
        f"calls={perm_calls['n']}, stop_reason={r_perm['stop_reason']}",
    )

    # 3. Mutating side effect committed before ACK timeout -> idempotency prevents double execution!
    mut_ledger = IdempotencyLedger()
    side_effect_writes = {"count": 0}
    idem_calls = {"n": 0}

    def flaky_ack_writer(step: StepSpec, idem_key: str) -> dict[str, Any]:
        idem_calls["n"] += 1
        if idem_calls["n"] == 1:
            # Side effect lands on disk/DB, then network ACK drops!
            side_effect_writes["count"] += 1
            mut_ledger.record_commit(idem_key, {"written_file": "FEAT-01-decisions.json"})
            raise ToolCallError(ErrorKind.TRANSIENT, "ACK_TIMEOUT", "Write succeeded but response ACK timed out")
        # Should never reach here on retry because ledger short-circuits!
        side_effect_writes["count"] += 1
        return {"written_file": "DUPLICATE"}

    r_idem = execute_step_with_retry(
        StepSpec("step-save-decision", "record_decision", {"topic": "DyingVsFlickering"}, 150, 1.0, is_mutating=True),
        flaky_ack_writer,
        policy,
        mut_ledger,
        sleep_fn=fake_sleep,
    )
    logs["idempotent_retry"] = r_idem
    rec(
        "retry:no-duplicate-side-effects",
        r_idem["ok"]
        and side_effect_writes["count"] == 1
        and r_idem["attempts"][1]["status"] == "idempotent_short_circuit",
        f"actual_side_effects={side_effect_writes['count']}, attempts={len(r_idem['attempts'])}",
    )

    # 4. Budget exhaustion -> returns best_so_far cleanly with status='partial_budget_exhausted'
    steps = [
        StepSpec("s1-feat01", "spec_tool", {"id": "FEAT-01"}, estimated_tokens=300, estimated_cost=1.5),
        StepSpec("s2-feat02", "spec_tool", {"id": "FEAT-02"}, estimated_tokens=350, estimated_cost=1.8),
        StepSpec("s3-feat03", "spec_tool", {"id": "FEAT-03"}, estimated_tokens=400, estimated_cost=2.0),  # 300+350+400 = 1050 > 900!
        StepSpec("s4-feat04", "spec_tool", {"id": "FEAT-04"}, estimated_tokens=200, estimated_cost=1.0),
    ]
    r_budget = run_budgeted_pipeline(
        steps,
        lambda st, k: {"checked": st.payload["id"]},
        policy,
        IdempotencyLedger(),
        sleep_fn=fake_sleep,
    )
    logs["budget_exhausted_best_effort"] = r_budget
    rec(
        "budget:graceful-best-so-far-on-exhaustion",
        r_budget["status"] == "partial_budget_exhausted"
        and r_budget["completed_count"] == 2
        and r_budget["pending_steps"] == ["s3-feat03", "s4-feat04"],
        f"status={r_budget['status']}, completed={r_budget['completed_count']}/4, tokens={r_budget['budget_usage']['tokens_used']}/900",
    )

    passed = sum(1 for _, ok, _ in checks if ok)
    (RESULTS_DIR / "o02-retry-budget-log.json").write_text(
        json.dumps({"passed": passed, "total": len(checks), "logs": logs}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"\nSummary: {passed}/{len(checks)} O02 retry & budget checks passed.")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
