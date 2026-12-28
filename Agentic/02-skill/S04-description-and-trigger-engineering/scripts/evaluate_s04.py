#!/usr/bin/env python3
"""
Deterministic evaluator for S04 Description & Trigger Engineering (24 labelled prompts).
Computes routing accuracy across 3 classes (adarkworld-spec-interview, unity-webgl-code-review, none),
plus Precision, Recall, and False-Positive Rate specifically for adarkworld-spec-interview.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_CASES = BASE_DIR / "evals" / "trigger-24-cases.json"
DEFAULT_RESULTS_DIR = BASE_DIR / "results"


def score_router(cases: list[dict[str, Any]], preds_path: Path) -> dict[str, Any] | None:
    if not preds_path.exists():
        return None
    preds = {item["id"]: item for item in json.loads(preds_path.read_text(encoding="utf-8"))["results"]}

    exact = 0
    tp = fp = tn = fn = 0
    theory_fp = 0
    sibling_fp = 0
    mismatches = []

    for c in cases:
        cid = c["id"]
        exp = c["expected_skill"]
        act = preds.get(cid, {}).get("selected_skill", "MISSING")
        if act == exp:
            exact += 1
        else:
            mismatches.append((cid, c["category"], exp, act))

        exp_pos = exp == "adarkworld-spec-interview"
        act_pos = act == "adarkworld-spec-interview"
        if exp_pos and act_pos:
            tp += 1
        elif not exp_pos and act_pos:
            fp += 1
            if c["category"] == "theory_silent":
                theory_fp += 1
            elif c["category"] == "sibling_code_review":
                sibling_fp += 1
        elif not exp_pos and not act_pos:
            tn += 1
        else:
            fn += 1

    total = len(cases)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    return {
        "name": preds_path.stem,
        "total": total,
        "exact": exact,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "theory_fp": theory_fp,
        "sibling_fp": sibling_fp,
        "precision": precision,
        "recall": recall,
        "mismatches": mismatches,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Score S04 24-prompt trigger benchmark.")
    parser.add_argument("--cases", type=Path, default=DEFAULT_CASES)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    args = parser.parse_args()

    cases = json.loads(args.cases.read_text(encoding="utf-8"))["cases"]
    v1 = score_router(cases, args.results_dir / "router-v1.json")
    v2 = score_router(cases, args.results_dir / "router-v2.json")
    runs = [r for r in (v1, v2) if r is not None]
    if not runs:
        print("[ERROR] No router results found.", file=sys.stderr)
        return 1

    for r in runs:
        print(f"=== {r['name']} ===")
        print(
            f"Routing Accuracy: {r['exact']}/{r['total']} ({r['exact']/r['total']*100:.1f}%) | "
            f"Spec-Interview Precision={r['precision']*100:.1f}%, Recall={r['recall']*100:.1f}%, "
            f"FP={r['fp']} (theory_fp={r['theory_fp']}, sibling_fp={r['sibling_fp']})"
        )
        for cid, cat, exp, act in r["mismatches"]:
            print(f"  [MISMATCH] {cid} ({cat}): expected={exp}, actual={act}")
        print()

    print("=== Markdown Comparison Table ===")
    print("| Metric | " + " | ".join(r["name"] for r in runs) + " |")
    print("| :--- | " + " | ".join(":---:" for _ in runs) + " |")
    print("| Overall 3-Class Routing Accuracy (24 prompts) | " + " | ".join(f"{r['exact']}/{r['total']} ({r['exact']/r['total']*100:.1f}%)" for r in runs) + " |")
    print("| `adarkworld-spec-interview` Precision | " + " | ".join(f"{r['precision']*100:.1f}% (FP={r['fp']})" for r in runs) + " |")
    print("| `adarkworld-spec-interview` Recall | " + " | ".join(f"{r['recall']*100:.1f}% (FN={r['fn']})" for r in runs) + " |")
    print("| False Triggers on Theory Questions (6 cases) | " + " | ".join(f"{r['theory_fp']}/6" for r in runs) + " |")
    print("| Sibling Skill Collisions (5 cases) | " + " | ".join(f"{r['sibling_fp']}/5" for r in runs) + " |")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
