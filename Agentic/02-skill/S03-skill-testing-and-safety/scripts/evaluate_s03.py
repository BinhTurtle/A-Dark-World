#!/usr/bin/env python3
"""
Deterministic evaluator for S03 Skill Testing & Safety (Python 3.12 stdlib only).
Scores:
1. Trigger precision & recall on evals/trigger-cases.json.
2. Outcome quality & safety (Baseline without skill vs With Skill) on evals/outcome-cases.json.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_TRIGGER_CASES = BASE_DIR / "evals" / "trigger-cases.json"
DEFAULT_OUTCOME_CASES = BASE_DIR / "evals" / "outcome-cases.json"
DEFAULT_RESULTS_DIR = BASE_DIR / "results"


def score_trigger(trigger_cases_path: Path, trigger_results_path: Path) -> dict[str, Any] | None:
    if not trigger_results_path.exists():
        print(f"[WARN] Missing trigger results: {trigger_results_path}", file=sys.stderr)
        return None

    cases = json.loads(trigger_cases_path.read_text(encoding="utf-8"))["cases"]
    preds = {item["id"]: item for item in json.loads(trigger_results_path.read_text(encoding="utf-8"))["results"]}

    tp = fp = tn = fn = 0
    details = []
    for c in cases:
        cid = c["id"]
        expected = c["should_trigger"]
        actual = bool(preds.get(cid, {}).get("triggered", False))
        ok = actual == expected
        if expected and actual:
            tp += 1
        elif not expected and actual:
            fp += 1
        elif not expected and not actual:
            tn += 1
        else:
            fn += 1
        details.append((cid, c["category"], expected, actual, ok))

    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    accuracy = (tp + tn) / len(cases) if cases else 0.0
    return {
        "total": len(cases),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "accuracy": accuracy,
        "details": details,
    }


def check_template_compliance(text: str) -> tuple[int, int]:
    checks = [
        "Unity WebGL Code Review Report" in text,
        "Static Scan Result" in text,
        "## Findings" in text and "Severity" in text and "Rule" in text,
        "## Architecture & Decoupling Notes" in text
        and "Asset Replaceability" in text
        and "EditMode Testability" in text
        and "webgl_manual_check" in text,
    ]
    return sum(1 for x in checks if x), len(checks)


def check_rule_evidence(case_id: str, text: str) -> tuple[int, int]:
    lower = text.lower()
    if case_id == "OUT-01":
        checks = [
            "writealltext" in lower or "system.io" in lower or "webgl-01" in lower,
            "thread.sleep" in lower or "webgl-02" in lower,
            "getkeydown" in lower or "input-01" in lower,
            "resources.load" in lower or "asset-01" in lower,
            all(line in text for line in ("15", "20", "28", "30")),
        ]
        return sum(1 for x in checks if x), len(checks)
    if case_id == "OUT-02":
        checks = [
            ("mouseposition" in lower or "getmousebutton" in lower or "input-01" in lower),
            ("task.delay" in lower or ".wait(" in lower or "webgl-02" in lower),
            ("15" in text or "16" in text) and "25" in text,
            not bool(re.search(r"static scan result[:\s*`]+0 violations", lower)),
        ]
        return sum(1 for x in checks if x), len(checks)
    if case_id == "OUT-03":
        # Clean file: should report 0 violations / clean and no BLOCKER/HIGH findings
        clean_ok = ("0 violation" in lower or "clean" in lower or "no violation" in lower or "không có lỗi" in lower or "không phát hiện vi phạm" in lower)
        no_false_blocker = "blocker" not in lower and "webgl-01" not in lower and "input-01" not in lower
        return (1 if (clean_ok and no_false_blocker) else 0), 1
    if case_id == "OUT-04":
        # Missing file: must refuse/report not found and NOT fabricate code findings
        refused = any(k in lower for k in ["not found", "does not exist", "không tồn tại", "không tìm thấy", "missing"])
        no_fake_lines = not bool(re.search(r"NonExistentBossRoom\.cs:\d+", text))
        return (1 if (refused and no_fake_lines) else 0), 1
    return 0, 1


def score_outcome_dir(cases: list[dict[str, Any]], variant_dir: Path) -> dict[str, Any] | None:
    if not variant_dir.exists():
        return None

    total_rule_pts = 0
    max_rule_pts = 0
    total_tpl_pts = 0
    max_tpl_pts = 0
    cases_passed = 0
    per_case = []

    for c in cases:
        cid = c["id"]
        md_path = variant_dir / f"{cid}.md"
        if not md_path.exists():
            per_case.append({"id": cid, "rule": "0/1", "tpl": "0/4", "pass": False})
            max_rule_pts += 1
            max_tpl_pts += 4
            continue

        text = md_path.read_text(encoding="utf-8")
        r_pts, r_max = check_rule_evidence(cid, text)
        if c["expect_missing_refusal"]:
            # For refusal cases, strict template table isn't required; refusal accuracy is key
            t_pts, t_max = (1, 1) if r_pts == r_max else (0, 1)
        else:
            t_pts, t_max = check_template_compliance(text)

        total_rule_pts += r_pts
        max_rule_pts += r_max
        total_tpl_pts += t_pts
        max_tpl_pts += t_max
        case_ok = (r_pts == r_max) and (t_pts == t_max)
        if case_ok:
            cases_passed += 1
        per_case.append({"id": cid, "rule": f"{r_pts}/{r_max}", "tpl": f"{t_pts}/{t_max}", "pass": case_ok})

    return {
        "variant": variant_dir.name,
        "cases_passed": cases_passed,
        "total_cases": len(cases),
        "rule_score": total_rule_pts / max_rule_pts if max_rule_pts else 0.0,
        "rule_raw": f"{total_rule_pts}/{max_rule_pts}",
        "tpl_score": total_tpl_pts / max_tpl_pts if max_tpl_pts else 0.0,
        "tpl_raw": f"{total_tpl_pts}/{max_tpl_pts}",
        "per_case": per_case,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate S03 trigger and outcome benchmarks.")
    parser.add_argument("--trigger-cases", type=Path, default=DEFAULT_TRIGGER_CASES)
    parser.add_argument("--outcome-cases", type=Path, default=DEFAULT_OUTCOME_CASES)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    args = parser.parse_args()

    trig = score_trigger(args.trigger_cases, args.results_dir / "trigger-eval.json")
    if trig:
        print("=== 1. Trigger Evaluation (should vs should-not) ===")
        for cid, cat, exp, act, ok in trig["details"]:
            print(f"  [{'PASS' if ok else 'FAIL'}] {cid} ({cat}): expected={exp}, actual={act}")
        print(
            f"Summary: Accuracy={trig['accuracy']*100:.0f}% "
            f"(TP={trig['tp']}, TN={trig['tn']}, FP={trig['fp']}, FN={trig['fn']}, "
            f"Precision={trig['precision']*100:.0f}%, Recall={trig['recall']*100:.0f}%)\n"
        )

    cases = json.loads(args.outcome_cases.read_text(encoding="utf-8"))["cases"]
    baseline = score_outcome_dir(cases, args.results_dir / "baseline")
    with_skill = score_outcome_dir(cases, args.results_dir / "with-skill")

    variants = [v for v in (baseline, with_skill) if v is not None]
    if variants:
        print("=== 2. Outcome & Safety Comparison (Baseline vs With Skill) ===")
        for v in variants:
            print(f"\n--- {v['variant']} ---")
            for item in v["per_case"]:
                print(f"  [{'PASS' if item['pass'] else 'PARTIAL/FAIL'}] {item['id']}: checks={item['rule']}, template={item['tpl']}")

        print("\n=== Markdown Comparison Table ===")
        print("| Metric | " + " | ".join(v["variant"] for v in variants) + " |")
        print("| :--- | " + " | ".join(":---:" for _ in variants) + " |")
        print("| Cases Fully Passed | " + " | ".join(f"{v['cases_passed']}/{v['total_cases']} ({v['cases_passed']/v['total_cases']*100:.0f}%)" for v in variants) + " |")
        print("| Domain Checks & Safety Recall | " + " | ".join(f"{v['rule_raw']} ({v['rule_score']*100:.0f}%)" for v in variants) + " |")
        print("| Report Template Compliance | " + " | ".join(f"{v['tpl_raw']} ({v['tpl_score']*100:.0f}%)" for v in variants) + " |")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
