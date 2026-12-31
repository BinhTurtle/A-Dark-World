#!/usr/bin/env python3
"""
M02 Delegation Contract Verification Suite.
Verifies:
  1. Contract JSON/Markdown contains all 6 required sections (goal, scope, inputs, tools, output, stop_conditions).
  2. Real subagent JSON result conforms to output schema, reports exact FEAT-03 AC counts,
     matches exact missing_context topics, and includes >= 3 verbatim quotes verified against source files.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

M02_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
CONTRACT_JSON = M02_DIR / "contracts/DELEGATE-M02-FEAT03.json"
CONTRACT_MD = M02_DIR / "contracts/DELEGATE-M02-FEAT03.md"
RESULT_JSON = M02_DIR / "results/m02-worker-result.json"

FEAT03_PATH = REPO_ROOT / "Agentic/01-prompting/P01-instruction-context-design/outputs/FEAT-03.json"
PIXEL_SPEC_PATH = REPO_ROOT / ".agents/skills/adarkworld-pixel-asset-gen/references/soul-knight-pixel-spec.md"


def main() -> int:
    contract = json.loads(CONTRACT_JSON.read_text(encoding="utf-8"))
    contract_md = CONTRACT_MD.read_text(encoding="utf-8")
    wrapper = json.loads(RESULT_JSON.read_text(encoding="utf-8"))
    worker_out = wrapper["worker_output"]

    feat03_raw = FEAT03_PATH.read_text(encoding="utf-8")
    feat03_data = json.loads(feat03_raw)
    pixel_raw = PIXEL_SPEC_PATH.read_text(encoding="utf-8")

    checks: list[tuple[str, bool, str]] = []

    def rec(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    # 1. Contract completeness (all 6 fields)
    req_sections = ("goal", "scope", "inputs", "tools", "output", "stop_conditions")
    has_all_6 = all(k in contract and contract[k] for k in req_sections) and "6. Stop Conditions" in contract_md
    rec("contract:has-all-6-sections", has_all_6, f"sections={list(req_sections)}")

    # 2. Output schema + accurate AC counts
    expected_counts = Counter(ac.get("verification_method") for ac in feat03_data.get("acceptance_criteria", []))
    got_summary = worker_out.get("ac_summary", {})
    got_methods = got_summary.get("by_method", {})
    counts_ok = (
        worker_out.get("contract_id") == "DELEGATE-M02-FEAT03"
        and worker_out.get("feature_id") == "FEAT-03"
        and worker_out.get("stop_reason") == "completed"
        and got_summary.get("total") == len(feat03_data.get("acceptance_criteria", []))
        and got_methods.get("unity_editmode_test") == expected_counts.get("unity_editmode_test", 0)
        and got_methods.get("unity_playmode_test") == expected_counts.get("unity_playmode_test", 0)
        and got_methods.get("webgl_manual_check") == expected_counts.get("webgl_manual_check", 0)
    )
    rec(
        "worker:exact-ac-counts",
        counts_ok,
        f"total={got_summary.get('total')}/{len(feat03_data.get('acceptance_criteria', []))}, by_method={got_methods}",
    )

    # 3. Missing context topics exact match
    expected_topics = [m.get("field_or_topic") for m in feat03_data.get("missing_context", [])]
    got_topics = worker_out.get("missing_context_topics", [])
    topics_ok = set(expected_topics) == set(got_topics) and len(got_topics) == len(expected_topics)
    rec("worker:exact-missing-context-topics", topics_ok, f"topics={len(got_topics)}/{len(expected_topics)}")

    # 4. Verbatim evidence verification (zero hallucinated quotes)
    evidences = worker_out.get("evidence", [])
    verified_quotes = 0
    for ev in evidences:
        q = str(ev.get("source_quote", ""))
        src = str(ev.get("source_file", ""))
        if not q:
            continue
        if "FEAT-03.json" in src and q in feat03_raw:
            verified_quotes += 1
        elif "soul-knight-pixel-spec.md" in src and q in pixel_raw:
            verified_quotes += 1
        elif q in feat03_raw or q in pixel_raw:
            verified_quotes += 1

    ev_ok = len(evidences) >= 3 and verified_quotes == len(evidences)
    rec(
        "worker:verbatim-evidence-verified",
        ev_ok,
        f"verified={verified_quotes}/{len(evidences)} verbatim quotes",
    )

    passed = sum(1 for _, ok, _ in checks if ok)
    print(f"\nSummary: {passed}/{len(checks)} M02 delegation contract checks passed.")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
