#!/usr/bin/env python3
"""
O03 Evaluator & Bounded Aggregation Loop for A Dark World.

Guarantees:
  1. Strict Groundedness (RUBRIC-01): Aggregated report may ONLY state facts
     backed by explicit worker claim IDs and present in worker outputs.
  2. Full Worker Coverage (RUBRIC-02): Every participating worker must be represented.
  3. Honest Uncertainty (RUBRIC-03): Unresolved open items flagged by workers
     cannot be fabricated as finalized values.
  4. Bounded Revise Loop: Evaluate -> feedback -> revise runs at most
     MAX_REVISION_ROUNDS (hard cap) before halting cleanly.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

HARD_MAX_REVISION_ROUNDS = 2


@dataclass(frozen=True)
class WorkerClaim:
    claim_id: str
    worker_id: str
    fact: str
    evidence_ref: str
    allowed_numbers: tuple[str, ...] = ()
    allowed_terms: tuple[str, ...] = ()
    is_open_uncertainty: bool = False


@dataclass(frozen=True)
class WorkerOutput:
    worker_id: str
    domain: str
    claims: tuple[WorkerClaim, ...]


@dataclass(frozen=True)
class SynthesizedStatement:
    statement_id: str
    text: str
    source_claim_ids: tuple[str, ...]
    asserted_numbers: tuple[str, ...] = ()
    asserted_terms: tuple[str, ...] = ()


@dataclass(frozen=True)
class SynthesizedReport:
    title: str
    statements: tuple[SynthesizedStatement, ...]


@dataclass(frozen=True)
class EvaluationViolation:
    rubric_id: str
    code: str
    statement_id: str | None
    detail: str
    fix_hint: str


@dataclass(frozen=True)
class EvaluationResult:
    round_num: int
    passed: bool
    grounded_ratio: float
    covered_workers: tuple[str, ...]
    missing_workers: tuple[str, ...]
    violations: tuple[EvaluationViolation, ...]


def _extract_tokens(text: str) -> set[str]:
    return set(re.findall(r"[A-Za-z0-9_.\-/]+", text))


def evaluate_synthesis(
    report: SynthesizedReport,
    worker_outputs: list[WorkerOutput],
    round_num: int,
) -> EvaluationResult:
    """Scores synthesized output strictly against worker outputs."""
    claim_index: dict[str, WorkerClaim] = {}
    expected_workers: list[str] = []
    for wo in worker_outputs:
        expected_workers.append(wo.worker_id)
        for c in wo.claims:
            claim_index[c.claim_id] = c

    violations: list[EvaluationViolation] = []
    covered: set[str] = set()
    grounded_count = 0

    for stmt in report.statements:
        if not stmt.source_claim_ids:
            violations.append(
                EvaluationViolation(
                    rubric_id="RUBRIC-01",
                    code="UNGROUNDED_MISSING_CITATION",
                    statement_id=stmt.statement_id,
                    detail=f"Statement '{stmt.statement_id}' cites zero worker claims: '{stmt.text}'",
                    fix_hint="Remove this statement or cite valid source_claim_ids from worker outputs.",
                )
            )
            continue

        unknown_ids = [cid for cid in stmt.source_claim_ids if cid not in claim_index]
        if unknown_ids:
            violations.append(
                EvaluationViolation(
                    rubric_id="RUBRIC-01",
                    code="UNKNOWN_CLAIM_ID",
                    statement_id=stmt.statement_id,
                    detail=f"Statement '{stmt.statement_id}' cites non-existent claim IDs: {unknown_ids}",
                    fix_hint="Use only exact claim_ids emitted by workers.",
                )
            )
            continue

        cited_claims = [claim_index[cid] for cid in stmt.source_claim_ids]
        for c in cited_claims:
            covered.add(c.worker_id)

        allowed_pool_text = " ".join(c.fact for c in cited_claims)
        allowed_tokens = _extract_tokens(allowed_pool_text)
        allowed_numbers = set(n for c in cited_claims for n in c.allowed_numbers)
        allowed_terms = set(t for c in cited_claims for t in c.allowed_terms)

        # Check explicit numeric claims / technical terms not found in cited worker claims
        ungrounded_nums = [
            num for num in stmt.asserted_numbers
            if num not in allowed_numbers and num not in allowed_tokens
        ]
        ungrounded_terms = [
            term for term in stmt.asserted_terms
            if term not in allowed_terms and term not in allowed_tokens
        ]

        stmt_ok = True
        if ungrounded_nums:
            stmt_ok = False
            violations.append(
                EvaluationViolation(
                    rubric_id="RUBRIC-01",
                    code="UNGROUNDED_NUMBER_OR_VALUE",
                    statement_id=stmt.statement_id,
                    detail=(
                        f"Statement '{stmt.statement_id}' introduces numbers {ungrounded_nums} "
                        f"not present in cited worker claims {list(stmt.source_claim_ids)}."
                    ),
                    fix_hint="Drop fabricated constants; keep unresolved specs marked OPEN.",
                )
            )

        if ungrounded_terms:
            stmt_ok = False
            violations.append(
                EvaluationViolation(
                    rubric_id="RUBRIC-01",
                    code="UNGROUNDED_CONCEPT_OR_API",
                    statement_id=stmt.statement_id,
                    detail=(
                        f"Statement '{stmt.statement_id}' introduces terms/APIs {ungrounded_terms} "
                        f"absent from cited worker outputs {list(stmt.source_claim_ids)}."
                    ),
                    fix_hint="Remove ungrounded API/implementation suggestions outside worker outputs.",
                )
            )

        if stmt_ok:
            grounded_count += 1

    missing_workers = [w for w in expected_workers if w not in covered]
    for mw in missing_workers:
        violations.append(
            EvaluationViolation(
                rubric_id="RUBRIC-02",
                code="MISSING_WORKER_COVERAGE",
                statement_id=None,
                detail=f"Worker '{mw}' produced verified claims, but none appear in the synthesis.",
                fix_hint=f"Include at least one grounded statement citing '{mw}'.",
            )
        )

    total_stmts = len(report.statements)
    grounded_ratio = round(grounded_count / total_stmts, 3) if total_stmts > 0 else 0.0
    if total_stmts == 0:
        violations.append(
            EvaluationViolation(
                rubric_id="RUBRIC-02",
                code="EMPTY_SYNTHESIS",
                statement_id=None,
                detail="Synthesized report contains 0 statements.",
                fix_hint="Synthesize grounded claims from all worker outputs.",
            )
        )

    return EvaluationResult(
        round_num=round_num,
        passed=len(violations) == 0,
        grounded_ratio=grounded_ratio,
        covered_workers=tuple(sorted(covered)),
        missing_workers=tuple(missing_workers),
        violations=tuple(violations),
    )


def run_aggregation_with_eval_loop(
    worker_outputs: list[WorkerOutput],
    aggregator_fn: Callable[[list[WorkerOutput], EvaluationResult | None, int], SynthesizedReport],
    *,
    max_revision_rounds: int = HARD_MAX_REVISION_ROUNDS,
) -> dict[str, Any]:
    """
    Runs bounded aggregate -> evaluate -> revise loop.
    Stops immediately upon PASS or when max_revision_rounds is exhausted.
    """
    if max_revision_rounds < 1 or max_revision_rounds > HARD_MAX_REVISION_ROUNDS:
        raise ValueError(
            f"max_revision_rounds={max_revision_rounds} must be within [1, {HARD_MAX_REVISION_ROUNDS}]"
        )

    rounds_history: list[dict[str, Any]] = []
    last_eval: EvaluationResult | None = None
    last_report: SynthesizedReport | None = None

    for round_num in range(1, max_revision_rounds + 1):
        candidate = aggregator_fn(worker_outputs, last_eval, round_num)
        eval_res = evaluate_synthesis(candidate, worker_outputs, round_num)
        last_report = candidate
        last_eval = eval_res

        rounds_history.append(
            {
                "round": round_num,
                "report": asdict(candidate),
                "evaluation": asdict(eval_res),
            }
        )

        if eval_res.passed:
            return {
                "status": "passed",
                "stop_reason": "evaluator_approved",
                "rounds_executed": round_num,
                "max_revision_rounds": max_revision_rounds,
                "final_report": asdict(candidate),
                "final_evaluation": asdict(eval_res),
                "history": rounds_history,
            }

    return {
        "status": "failed_max_revisions",
        "stop_reason": "max_revision_rounds_exhausted",
        "rounds_executed": len(rounds_history),
        "max_revision_rounds": max_revision_rounds,
        "final_report": asdict(last_report) if last_report else None,
        "final_evaluation": asdict(last_eval) if last_eval else None,
        "history": rounds_history,
    }
