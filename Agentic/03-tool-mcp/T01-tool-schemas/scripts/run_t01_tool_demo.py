#!/usr/bin/env python3
"""
T01 verification suite and Model->Host->Tool execution trace generator.
Run without args to verify all 8 schema/handler cases and write results/t01-trace-log.txt.
Run with --call '<json>' to evaluate a single {"tool": "...", "arguments": {...}} proposal.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

T01_DIR = Path(__file__).resolve().parents[1]
SRC_DIR = T01_DIR / "src"
RESULTS_DIR = T01_DIR / "results"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from adarkworld_spec_tools import execute_tool_call  # noqa: E402


def run_single_call(raw_json: str) -> int:
    payload = json.loads(raw_json)
    res = execute_tool_call(payload.get("tool", ""), payload.get("arguments"))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 1 if res.get("isError") else 0


def run_suite() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    cases: list[tuple[str, str, Any, bool, str]] = [
        (
            "VALID-01:get_feature_spec_status(FEAT-01,EditMode)",
            "get_feature_spec_status",
            {
                "feature_id": "FEAT-01",
                "section": "acceptance_criteria",
                "verification_method": "unity_editmode_test",
            },
            False,
            "",
        ),
        (
            "VALID-02:check_ac_test_readiness(FEAT-01,AC-02)",
            "check_ac_test_readiness",
            {"feature_id": "FEAT-01", "ac_id": "AC-02"},
            False,
            "",
        ),
        (
            "VALID-03:check_ac_test_readiness(FEAT-01,AC-03)",
            "check_ac_test_readiness",
            {"feature_id": "FEAT-01", "ac_id": "AC-03"},
            False,
            "",
        ),
        (
            "ERROR-01:unknown_property(priority)",
            "get_feature_spec_status",
            {"feature_id": "FEAT-01", "priority": "P0"},
            True,
            "UNKNOWN_PROPERTIES",
        ),
        (
            "ERROR-02:enum_violation(campfire)",
            "get_feature_spec_status",
            {"feature_id": "campfire"},
            True,
            "ENUM_VIOLATION",
        ),
        (
            "ERROR-03:missing_required(feature_id)",
            "get_feature_spec_status",
            {"section": "summary"},
            True,
            "MISSING_REQUIRED_FIELD",
        ),
        (
            "ERROR-04:pattern_mismatch(AC-1)",
            "check_ac_test_readiness",
            {"feature_id": "FEAT-01", "ac_id": "AC-1"},
            True,
            "PATTERN_MISMATCH",
        ),
        (
            "ERROR-05:ac_not_found(AC-99)",
            "check_ac_test_readiness",
            {"feature_id": "FEAT-01", "ac_id": "AC-99"},
            True,
            "AC_NOT_FOUND",
        ),
    ]

    passed = 0
    trace_lines: list[str] = ["=== T01 Host Schema Validation & Execution Log ==="]
    structured_results: list[dict[str, Any]] = []

    for label, tool, args, expect_err, expect_code in cases:
        res = execute_tool_call(tool, args)
        is_err = bool(res.get("isError"))
        actual_code = res.get("structuredError", {}).get("error_code", "")
        ok = (is_err == expect_err) and (not expect_err or actual_code == expect_code)
        if ok:
            passed += 1
        status = "PASS" if ok else "FAIL"
        line = f"[{status}] {label} -> isError={is_err}" + (f", error_code={actual_code}" if is_err else "")
        print(line)
        trace_lines.append(f"\n--- {label} ---")
        trace_lines.append(f"Request : {json.dumps({'tool': tool, 'arguments': args}, ensure_ascii=False)}")
        trace_lines.append(f"Response: {res['content'][0]['text']}")
        structured_results.append({"case": label, "passed": ok, "request": {"tool": tool, "arguments": args}, "response": res})

    (RESULTS_DIR / "t01-host-tests.json").write_text(
        json.dumps({"passed": passed, "total": len(cases), "cases": structured_results}, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (RESULTS_DIR / "t01-host-log.txt").write_text("\n".join(trace_lines) + "\n", encoding="utf-8")
    print(f"\nSummary: {passed}/{len(cases)} T01 host schema & execution checks passed.")
    return 0 if passed == len(cases) else 1


def main() -> int:
    parser = argparse.ArgumentParser(description="T01 Tool Schema test suite & dispatcher")
    parser.add_argument("--call", type=str, default=None, help="JSON string {'tool': ..., 'arguments': ...}")
    args = parser.parse_args()
    if args.call is not None:
        return run_single_call(args.call)
    return run_suite()


if __name__ == "__main__":
    raise SystemExit(main())
