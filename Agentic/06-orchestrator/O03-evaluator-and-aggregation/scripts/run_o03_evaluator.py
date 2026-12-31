#!/usr/bin/env python3
"""
O03 Evaluator & Aggregation verification suite for A Dark World.

Tests:
  1. Ungrounded Hallucination Rejection (Before Fix): Aggregator injects external
     claims not in worker outputs ("radius = 4.5 units", "System.IO.File.WriteAllText")
     and drops worker-pixel -> RUBRIC-01 and RUBRIC-02 reject Round 1 cleanly.
  2. Feedback-Guided Revision (After Fix): Aggregator removes fabricated claims,
     cites exact worker claim IDs, preserves OPEN missing_context honesty, and covers
     all 3 workers -> Round 2 passes 100% groundedness.
  3. Bounded Revision Loop Cap: Incorrigible aggregator fails all rounds and stops
     strictly at HARD_MAX_REVISION_ROUNDS=2 with stop_reason='max_revision_rounds_exhausted'.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

O03_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = O03_DIR / "src"
RESULTS_DIR = O03_DIR / "results"

if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from evaluator_aggregator import (  # noqa: E402
    EvaluationResult,
    HARD_MAX_REVISION_ROUNDS,
    SynthesizedReport,
    SynthesizedStatement,
    WorkerClaim,
    WorkerOutput,
    run_aggregation_with_eval_loop,
)


def build_adarkworld_worker_outputs() -> list[WorkerOutput]:
    return [
        WorkerOutput(
            worker_id="worker-spec",
            domain="FEAT-01 Campfire Survival Spec",
            claims=(
                WorkerClaim(
                    claim_id="SPEC-AC01",
                    worker_id="worker-spec",
                    fact="Initial campfire starts at 10/100 fuel in Dying state; stoke adds +25 fuel capped at 100 (AC-01, AC-03).",
                    evidence_ref="Agentic/01-prompting/P01-instruction-context-design/outputs/FEAT-01.json",
                    allowed_numbers=("10", "100", "25"),
                    allowed_terms=("Dying", "Wood", "AC-01", "AC-03"),
                ),
                WorkerClaim(
                    claim_id="SPEC-OPEN01",
                    worker_id="worker-spec",
                    fact="URP 2D Light2D radius values per state remain OPEN in missing_context pending design confirmation.",
                    evidence_ref="Agentic/01-prompting/P01-instruction-context-design/outputs/FEAT-01.json#missing_context",
                    allowed_terms=("Light2D", "OPEN", "missing_context"),
                    is_open_uncertainty=True,
                ),
            ),
        ),
        WorkerOutput(
            worker_id="worker-arch",
            domain="Unity 6 WebGL Architecture",
            claims=(
                WorkerClaim(
                    claim_id="ARCH-CTX01",
                    worker_id="worker-arch",
                    fact="Must use Unity 6000.7.1f1, URP 2D, New Input System (com.unity.inputsystem), and uGUI (CTX-01).",
                    evidence_ref="Agentic/01-prompting/P01-instruction-context-design/outputs/FEAT-01.json#CTX-01",
                    allowed_numbers=("6000.7.1f1", "2D"),
                    allowed_terms=("Unity", "URP", "InputSystem", "uGUI", "CTX-01"),
                ),
                WorkerClaim(
                    claim_id="ARCH-CTX02",
                    worker_id="worker-arch",
                    fact="WebGL target forbids Thread.Sleep and direct disk System.IO writes; use PlayerPrefs/IndexedDB adapter (CTX-02).",
                    evidence_ref="Agentic/01-prompting/P01-instruction-context-design/outputs/FEAT-01.json#CTX-02",
                    allowed_terms=("WebGL", "PlayerPrefs", "IndexedDB", "CTX-02"),
                ),
            ),
        ),
        WorkerOutput(
            worker_id="worker-pixel",
            domain="Soul Knight Early-Era Pixel Assets",
            claims=(
                WorkerClaim(
                    claim_id="ART-SPR01",
                    worker_id="worker-pixel",
                    fact="Verified 4-frame sprite sheet campfire_4states_64x16.png (16x16 per cell, Point filter, decoupled via ScriptableObject).",
                    evidence_ref="Assets/Art/Placeholders/campfire_4states_64x16.png",
                    allowed_numbers=("4", "64x16", "16x16"),
                    allowed_terms=("campfire_4states_64x16.png", "Point", "ScriptableObject"),
                ),
            ),
        ),
    ]


def revising_aggregator(
    workers: list[WorkerOutput],
    feedback: EvaluationResult | None,
    round_num: int,
) -> SynthesizedReport:
    if round_num == 1:
        # Draft BEFORE revision: sneaks 2 ungrounded claims + drops worker-pixel!
        return SynthesizedReport(
            title="FEAT-01 Readiness Brief (Draft v1 — Ungrounded)",
            statements=(
                SynthesizedStatement(
                    statement_id="ST-01",
                    text="Initial campfire starts at 10/100 fuel and sets Light2D radius to 4.5 Unity units.",
                    source_claim_ids=("SPEC-AC01", "SPEC-OPEN01"),
                    asserted_numbers=("10", "100", "4.5"),
                    asserted_terms=("Light2D",),
                ),
                SynthesizedStatement(
                    statement_id="ST-02",
                    text="Persist campfire save file using System.IO.File.WriteAllText on WebGL.",
                    source_claim_ids=("ARCH-CTX02",),
                    asserted_terms=("System.IO.File.WriteAllText", "WebGL"),
                ),
            ),
        )

    # Revised Draft v2 AFTER evaluator feedback: strictly grounded + all 3 workers covered!
    return SynthesizedReport(
        title="FEAT-01 Readiness Brief (Revised v2 — Strictly Grounded)",
        statements=(
            SynthesizedStatement(
                statement_id="ST-01",
                text="Initial campfire starts at 10/100 fuel in Dying state and gains +25 fuel per Wood up to 100 (SPEC-AC01).",
                source_claim_ids=("SPEC-AC01",),
                asserted_numbers=("10", "100", "25"),
                asserted_terms=("Dying", "Wood"),
            ),
            SynthesizedStatement(
                statement_id="ST-02",
                text="URP 2D Light2D radius per state stays OPEN in missing_context until design sign-off (SPEC-OPEN01).",
                source_claim_ids=("SPEC-OPEN01",),
                asserted_terms=("Light2D", "OPEN", "missing_context"),
            ),
            SynthesizedStatement(
                statement_id="ST-03",
                text="Build on Unity 6000.7.1f1 with URP 2D, uGUI, InputSystem, and PlayerPrefs/IndexedDB WebGL persistence (ARCH-CTX01, ARCH-CTX02).",
                source_claim_ids=("ARCH-CTX01", "ARCH-CTX02"),
                asserted_numbers=("6000.7.1f1",),
                asserted_terms=("URP", "uGUI", "InputSystem", "PlayerPrefs", "IndexedDB", "WebGL"),
            ),
            SynthesizedStatement(
                statement_id="ST-04",
                text="Attach verified 16x16 pixel sheet campfire_4states_64x16.png using Point filter via ScriptableObject (ART-SPR01).",
                source_claim_ids=("ART-SPR01",),
                asserted_numbers=("16x16", "64x16"),
                asserted_terms=("campfire_4states_64x16.png", "Point", "ScriptableObject"),
            ),
        ),
    )


def incorrigible_aggregator(
    workers: list[WorkerOutput],
    feedback: EvaluationResult | None,
    round_num: int,
) -> SynthesizedReport:
    # Deliberately refuses to strip ungrounded claim to prove bounded loop cap
    return SynthesizedReport(
        title=f"Incorrigible Draft v{round_num}",
        statements=(
            SynthesizedStatement(
                statement_id="ST-BAD",
                text=f"Draft round {round_num} claims undocumented cooldown 9.9s outside worker outputs.",
                source_claim_ids=("SPEC-AC01",),
                asserted_numbers=("9.9",),
            ),
        ),
    )


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    workers = build_adarkworld_worker_outputs()
    checks: list[tuple[str, bool, str]] = []

    def rec(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    # Run 1: Before -> Evaluator catches ungrounded facts -> Revised -> Evaluator passes
    res_happy = run_aggregation_with_eval_loop(workers, revising_aggregator, max_revision_rounds=2)
    round1_eval = res_happy["history"][0]["evaluation"]
    round2_eval = res_happy["history"][1]["evaluation"]
    r1_codes = sorted({v["code"] for v in round1_eval["violations"]})

    rec(
        "eval:reject-ungrounded-before-fix",
        (not round1_eval["passed"])
        and "UNGROUNDED_NUMBER_OR_VALUE" in r1_codes
        and "UNGROUNDED_CONCEPT_OR_API" in r1_codes
        and "MISSING_WORKER_COVERAGE" in r1_codes,
        f"round1_passed={round1_eval['passed']}, violations={r1_codes}",
    )

    rec(
        "eval:grounded-after-revision",
        res_happy["status"] == "passed"
        and res_happy["rounds_executed"] == 2
        and round2_eval["passed"]
        and round2_eval["grounded_ratio"] == 1.0
        and len(round2_eval["missing_workers"]) == 0,
        f"status={res_happy['status']}, rounds={res_happy['rounds_executed']}, grounded_ratio={round2_eval['grounded_ratio']}",
    )

    # Run 2: Bounded revision cap stops incorrigible aggregator cleanly
    res_capped = run_aggregation_with_eval_loop(workers, incorrigible_aggregator, max_revision_rounds=2)
    rec(
        "safety:max-revision-rounds-capped",
        res_capped["status"] == "failed_max_revisions"
        and res_capped["stop_reason"] == "max_revision_rounds_exhausted"
        and res_capped["rounds_executed"] == HARD_MAX_REVISION_ROUNDS,
        f"rounds={res_capped['rounds_executed']}/{HARD_MAX_REVISION_ROUNDS}, stop_reason={res_capped['stop_reason']}",
    )

    # Run 3: Exceeding HARD_MAX_REVISION_ROUNDS raises ValueError
    cap_rejected = False
    try:
        run_aggregation_with_eval_loop(workers, revising_aggregator, max_revision_rounds=3)
    except ValueError:
        cap_rejected = True
    rec(
        "safety:reject-unbounded-cap-config",
        cap_rejected,
        f"rejected max_revision_rounds=3 (> HARD_MAX_REVISION_ROUNDS={HARD_MAX_REVISION_ROUNDS})",
    )

    log_payload: dict[str, Any] = {
        "passed": sum(1 for _, ok, _ in checks if ok),
        "total": len(checks),
        "hard_max_revision_rounds": HARD_MAX_REVISION_ROUNDS,
        "before_and_after_run": res_happy,
        "bounded_cap_exhaustion_run": res_capped,
    }
    log_path = RESULTS_DIR / "o03-eval-aggregation-log.json"
    log_path.write_text(json.dumps(log_payload, indent=2, ensure_ascii=False), encoding="utf-8")

    passed = log_payload["passed"]
    total = log_payload["total"]
    print(f"\nSummary: {passed}/{total} O03 evaluator & aggregation checks passed.")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
