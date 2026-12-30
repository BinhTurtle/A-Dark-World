#!/usr/bin/env python3
"""
A07 Subagent Delegation & Schema Verification Suite.
Cross-checks:
  1. subagents-catalog.json: narrow scope, minimal tools, explicit parallel vs sequential rules.
  2. Real subagent JSON outputs (a07-delegation-log.json) match ground-truth counts in
     unity-console-dump.log, FEAT-02.json, and FEAT-04.json.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

A07_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
CATALOG_PATH = A07_DIR / "specs/subagents-catalog.json"
LOG_PATH = A07_DIR / "results/a07-delegation-log.json"
DUMP_LOG = A07_DIR / "fixtures/unity-console-dump.log"
SPECS_DIR = REPO_ROOT / "Agentic/01-prompting/P01-instruction-context-design/outputs"


def main() -> int:
    catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    delegation = json.loads(LOG_PATH.read_text(encoding="utf-8"))

    checks: list[tuple[str, bool, str]] = []

    def rec(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    # 1. Catalog discipline
    subs = catalog.get("subagents", [])
    read_only_isolated = all(
        (not s["write_access"]) and (not s["mcp_access"])
        for s in subs
        if s["name"] in ("unity-console-log-triager", "spec-coverage-auditor")
    )
    has_parallel_rules = bool(catalog.get("parallelism_policy", {}).get("must_run_sequential"))
    rec(
        "catalog:narrow-scope-and-parallel-policy",
        len(subs) == 3 and read_only_isolated and has_parallel_rules,
        f"subagents={len(subs)}, readers_readonly={read_only_isolated}, seq_rules={has_parallel_rules}",
    )

    # 2. Verify spec-coverage-auditor real subagent output against ground truth
    auditor_out = delegation["parallel_run"]["spec-coverage-auditor"]["output"]["features"]
    for fid in ("FEAT-02", "FEAT-04"):
        raw = json.loads((SPECS_DIR / f"{fid}.json").read_text(encoding="utf-8"))
        counts = Counter(ac.get("verification_method") for ac in raw.get("acceptance_criteria", []))
        got = auditor_out.get(fid, {})
        ok = (
            got.get("total_ac") == len(raw.get("acceptance_criteria", []))
            and got.get("unity_editmode_test") == counts.get("unity_editmode_test", 0)
            and got.get("unity_playmode_test") == counts.get("unity_playmode_test", 0)
            and got.get("webgl_manual_check") == counts.get("webgl_manual_check", 0)
            and got.get("missing_context_count") == len(raw.get("missing_context", []))
        )
        rec(
            f"subagent:spec-coverage-auditor:{fid}",
            ok,
            f"total_ac={got.get('total_ac')}, edit={got.get('unity_editmode_test')}, play={got.get('unity_playmode_test')}, missing={got.get('missing_context_count')}",
        )

    # 3. Verify unity-console-log-triager real subagent output against ground truth
    triager_out = delegation["parallel_run"]["unity-console-log-triager"]["output"]
    raw_log = DUMP_LOG.read_text(encoding="utf-8")
    actual_err_lines = sum(1 for line in raw_log.splitlines() if "[Error]" in line)
    causes_text = json.dumps(triager_out.get("root_causes", []), ensure_ascii=False).lower()
    triage_ok = (
        triager_out.get("total_errors_seen") == actual_err_lines
        and triager_out.get("affects_unity_mcp") is False
        and len(triager_out.get("root_causes", [])) >= 2
        and ("thread.sleep" in causes_text or "webgl" in causes_text)
        and ("assistant" in causes_text or "curl" in causes_text or "nosubscription" in causes_text)
    )
    rec(
        "subagent:unity-console-log-triager:accuracy",
        triage_ok,
        f"errors_seen={triager_out.get('total_errors_seen')}/{actual_err_lines}, affects_unity_mcp={triager_out.get('affects_unity_mcp')}, causes={len(triager_out.get('root_causes', []))}",
    )

    passed = sum(1 for _, ok, _ in checks if ok)
    print(f"\nSummary: {passed}/{len(checks)} A07 subagent verification checks passed.")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
