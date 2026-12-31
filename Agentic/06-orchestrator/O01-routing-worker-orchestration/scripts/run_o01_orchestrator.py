#!/usr/bin/env python3
"""
O01 verification & comparison suite:
  1. Tests SimpleIncidentRouter on single-system incidents (succeeds cleanly without orchestrator).
  2. Shows SimpleIncidentRouter misses 2/3 subsystems on a multi-system incident.
  3. Runs BoundedOrchestrator (MAX_WORKERS=3) across 3 real subsystems -> 3/3 coverage.
  4. Verifies hard worker limit blocks attempts to dispatch >3 workers.
"""

from __future__ import annotations

import json
import shutil
import sys
from pathlib import Path

O01_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = O01_DIR / "src"
RESULTS_DIR = O01_DIR / "results"
A01_SCRIPTS = REPO_ROOT / "Agentic/04-agent/A01-agent-loop/scripts"
BAD_CS = REPO_ROOT / "Agentic/02-skill/S03-skill-testing-and-safety/fixtures/CombatInputBadSample.cs"

for p in (SRC_DIR, A01_SCRIPTS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from orchestrator import (  # noqa: E402
    HARD_MAX_WORKERS,
    BoundedOrchestrator,
    WorkerLimitExceededError,
    run_worker,
    simple_route_incident,
)
from test_a01_loop import make_minimal_png  # noqa: E402


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    tmp_dir = O01_DIR / ".tmp_sprites"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    checks: list[tuple[str, bool, str]] = []

    def rec(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    try:
        bad_png = tmp_dir / "bad_30x30.png"
        make_minimal_png(bad_png, 30, 30, with_alpha=False)

        # 1. Stage 1: Simple Router tried FIRST on 3 single-system tickets
        single_cases = [
            ("Bug in Player.cs using Input.GetKeyDown", "unity_code_worker"),
            ("Campfire PNG sprite missing alpha channel", "pixel_asset_worker"),
            ("Check FEAT-05 IndexedDB constraint", "spec_constraint_worker"),
        ]
        simple_ok = all(simple_route_incident(txt) == exp for txt, exp in single_cases)
        rec("stage1:simple-router-single-system-tickets", simple_ok, "3/3 single-system tickets routed without orchestrator")

        # 2. Multi-system incident where Simple Router falls short (only picks 1 worker)
        complex_incident = (
            "Multi-system blocker: CombatInputBadSample.cs uses Input.GetMouseButton, "
            "bad_30x30.png sprite lacks alpha & 16px grid, and FEAT-05 save needs CTX-02 IndexedDB compliance."
        )
        payloads = {
            "unity_code_worker": {"cs_path": str(BAD_CS)},
            "pixel_asset_worker": {"png_path": str(bad_png), "cell_size": 16},
            "spec_constraint_worker": {"feature_id": "FEAT-05"},
        }

        simple_choice = simple_route_incident(complex_incident)
        simple_only_res = run_worker(simple_choice, payloads[simple_choice])
        rec(
            "stage1:simple-router-insufficient-on-multi-system",
            simple_choice == "unity_code_worker",
            f"picked only 1/3 workers ({simple_choice}), missed pixel_assets & feature_spec",
        )

        # 3. Stage 2: BoundedOrchestrator dispatches 3 workers (<= HARD_MAX_WORKERS=3)
        orch = BoundedOrchestrator(max_workers=HARD_MAX_WORKERS)
        orch_out = orch.orchestrate(complex_incident, payloads)
        rec(
            "stage2:orchestrator-multi-worker-fanout",
            orch_out["worker_count"] == 3 and set(orch_out["subsystems_covered"]) == {"unity_csharp", "pixel_assets", "feature_spec"},
            orch_out["synthesized_summary"],
        )

        # 4. Hard worker limit enforced (rejects >3 workers)
        cap_blocked = False
        cap_msg = ""
        try:
            orch.orchestrate(
                complex_incident,
                payloads,
                override_workers=["unity_code_worker", "pixel_asset_worker", "spec_constraint_worker", "extra_worker_4"],
            )
        except WorkerLimitExceededError as exc:
            cap_blocked = True
            cap_msg = str(exc)
        rec("safety:hard-worker-cap-enforced", cap_blocked, cap_msg)

        passed = sum(1 for _, ok, _ in checks if ok)
        (RESULTS_DIR / "o01-orchestration-log.json").write_text(
            json.dumps(
                {
                    "simple_router_single_system_ok": simple_ok,
                    "simple_router_on_complex": {
                        "selected_worker": simple_choice,
                        "subsystems_covered": [simple_only_res.subsystem],
                        "findings": simple_only_res.findings,
                    },
                    "orchestrator_run": orch_out,
                    "hard_cap_test": {"max_workers": HARD_MAX_WORKERS, "blocked": cap_blocked, "error": cap_msg},
                    "passed": passed,
                    "total": len(checks),
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        print(f"\nSummary: {passed}/{len(checks)} O01 routing & orchestration checks passed.")
        return 0 if passed == len(checks) else 1
    finally:
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir)


if __name__ == "__main__":
    raise SystemExit(main())
