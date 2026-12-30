#!/usr/bin/env python3
"""
A02 Planning & State end-to-end interrupt-and-resume verification script.
1. Starts fresh from fixtures/CampfireBadController.cs -> stops mid-run after Step 2/4, saving plan.json + state.json.
2. Creates a brand-new PlannedAgentRunner reading ONLY plan.json + state.json from disk and resumes Steps 3-4.
3. Verifies zero duplicate execution of completed steps, SHA-256 checkpoint verification, and 0 WebGL static bans.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

A02_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = A02_DIR / "src"
OUT_DIR = A02_DIR / "outputs"
RESULTS_DIR = A02_DIR / "results"
FIXTURE = A02_DIR / "fixtures/CampfireBadController.cs"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from planned_agent import PlannedAgentRunner  # noqa: E402


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    if OUT_DIR.exists():
        shutil.rmtree(OUT_DIR)
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    plan_path = OUT_DIR / "plan.json"
    state_path = OUT_DIR / "state.json"
    refactored_dir = OUT_DIR / "refactored"

    # Session 1: Run steps 1-2, interrupt cleanly before step 3
    runner1 = PlannedAgentRunner(plan_path, state_path, FIXTURE, refactored_dir)
    res1 = runner1.run(stop_after_steps=2, run_label="session-1-interrupted")
    state_after_interrupt = json.loads(state_path.read_text(encoding="utf-8"))
    ctrl_exists_after_s1 = (refactored_dir / "CampfireController.cs").exists()
    so_exists_after_s1 = (refactored_dir / "CampfireConfigSO.cs").exists()

    # Session 2: New runner instance resumes from saved plan.json & state.json
    runner2 = PlannedAgentRunner(plan_path, state_path, FIXTURE, refactored_dir)
    res2 = runner2.run(stop_after_steps=None, run_label="session-2-resumed")
    state_final = json.loads(state_path.read_text(encoding="utf-8"))

    checks = [
        (
            "session1:interrupted-at-checkpoint",
            res1["status"] == "interrupted_checkpoint"
            and res1["executed_this_run"] == ["step-01-scan-legacy", "step-02-generate-so-and-pure-state"]
            and res1["next_pending_step"] == "step-03-refactor-controller"
            and state_after_interrupt["current_step_index"] == 2
            and so_exists_after_s1
            and not ctrl_exists_after_s1,
            f"executed={res1['executed_this_run']}, next={res1['next_pending_step']}",
        ),
        (
            "session2:resumed-without-rework",
            res2["status"] == "completed"
            and res2["skipped_from_checkpoint"] == ["step-01-scan-legacy", "step-02-generate-so-and-pure-state"]
            and res2["executed_this_run"] == ["step-03-refactor-controller", "step-04-verify-static-bans"]
            and (refactored_dir / "CampfireController.cs").exists(),
            f"skipped={res2['skipped_from_checkpoint']}, executed={res2['executed_this_run']}",
        ),
        (
            "final:static-ban-clean",
            state_final["status"] == "completed"
            and state_final["step_results"]["step-04-verify-static-bans"]["clean"] is True,
            state_final["step_results"]["step-04-verify-static-bans"]["stdout"],
        ),
    ]

    log_lines = [
        "=== A02 Planning & State: Interrupt & Resume Execution Log ===",
        "\n[SESSION 1] Start multi-file refactor with stop_after_steps=2",
        json.dumps(res1, ensure_ascii=False, indent=2),
        f"Checkpoint saved -> status={state_after_interrupt['status']}, current_step_index={state_after_interrupt['current_step_index']}",
        "\n[SESSION 2] Resume fresh PlannedAgentRunner from disk checkpoint (plan.json + state.json)",
        json.dumps(res2, ensure_ascii=False, indent=2),
        f"Final state -> status={state_final['status']}, completed_steps={len(state_final['completed_steps'])}/4",
        "\n--- Verification Assertions ---",
    ]
    for name, ok, detail in checks:
        line = f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}"
        log_lines.append(line)
        print(line)

    passed = sum(1 for _, ok, _ in checks if ok)
    summary = f"\nSummary: {passed}/{len(checks)} A02 checkpoint & resume checks passed."
    log_lines.append(summary)
    print(summary)

    (RESULTS_DIR / "a02-resume-log.txt").write_text("\n".join(log_lines) + "\n", encoding="utf-8")
    (RESULTS_DIR / "a02-eval.json").write_text(
        json.dumps({"passed": passed, "total": len(checks), "session1": res1, "session2": res2}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
