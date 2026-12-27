#!/usr/bin/env python3
"""
Deterministic evaluator for P02 holdout comparison (v1 zero-shot vs v2 few-shot).
Uses Python 3.12 stdlib only:
1. Validates every JSON file against schema/bug-triage.schema.json.
2. Computes per-field exact-match accuracy and full-ticket accuracy against holdout/holdout-cases.json.
3. Prints a Markdown comparison table for the P02 submission report.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SCHEMA = BASE_DIR / "schema" / "bug-triage.schema.json"
DEFAULT_HOLDOUT = BASE_DIR / "holdout" / "holdout-cases.json"
DEFAULT_RESULTS_DIR = BASE_DIR / "results"
SCORED_FIELDS = ["module", "bug_type", "severity", "fix_owner", "needs_triage_info"]


def validate_node(value: Any, schema: dict[str, Any], path: str, errors: list[str]) -> None:
    expected_type = schema.get("type")
    if expected_type == "object":
        if not isinstance(value, dict):
            errors.append(f"{path}: expected object, got {type(value).__name__}")
            return
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{path}: missing required field '{key}'")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in sorted(set(value.keys()) - set(props.keys())):
                errors.append(f"{path}: unexpected field '{key}'")
        for key, subschema in props.items():
            if key in value:
                validate_node(value[key], subschema, f"{path}.{key}", errors)
    elif expected_type == "string":
        if not isinstance(value, str):
            errors.append(f"{path}: expected string, got {type(value).__name__}")
            return
        if "enum" in schema and value not in schema["enum"]:
            errors.append(f"{path}: '{value}' not in enum {schema['enum']}")
        min_len = schema.get("minLength")
        if min_len is not None and len(value.strip()) < min_len:
            errors.append(f"{path}: length {len(value.strip())} < minLength {min_len}")
        pattern = schema.get("pattern")
        if pattern and not re.match(pattern, value):
            errors.append(f"{path}: '{value}' does not match '{pattern}'")
    elif expected_type == "boolean":
        if not isinstance(value, bool):
            errors.append(f"{path}: expected boolean, got {type(value).__name__}")


def evaluate_version(version_dir: Path, holdout_cases: list[dict[str, Any]], schema: dict[str, Any]) -> dict[str, Any]:
    total = len(holdout_cases)
    schema_valid = 0
    exact_all_fields = 0
    field_hits = {field: 0 for field in SCORED_FIELDS}
    per_case: list[dict[str, Any]] = []

    for case in holdout_cases:
        bug_id = case["bug_id"]
        expected = case["expected"]
        out_path = version_dir / f"{bug_id}.json"
        case_result = {
            "bug_id": bug_id,
            "schema_ok": False,
            "all_match": False,
            "mismatches": [],
            "errors": [],
        }

        if not out_path.exists():
            case_result["errors"].append(f"Missing output file {out_path.name}")
            per_case.append(case_result)
            continue

        try:
            data = json.loads(out_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            case_result["errors"].append(f"Invalid JSON: {exc}")
            per_case.append(case_result)
            continue

        errors: list[str] = []
        validate_node(data, schema, "$", errors)
        if data.get("bug_id") != bug_id:
            errors.append(f"$.bug_id mismatch: expected {bug_id}, got {data.get('bug_id')}")

        if not errors:
            schema_valid += 1
            case_result["schema_ok"] = True
        else:
            case_result["errors"] = errors

        all_ok = True
        for field in SCORED_FIELDS:
            actual_val = data.get(field) if isinstance(data, dict) else None
            if actual_val == expected[field]:
                field_hits[field] += 1
            else:
                all_ok = False
                case_result["mismatches"].append(
                    f"{field}: expected={expected[field]!r}, got={actual_val!r}"
                )

        if not errors and all_ok:
            exact_all_fields += 1
            case_result["all_match"] = True

        per_case.append(case_result)

    return {
        "version": version_dir.name,
        "total": total,
        "schema_valid": schema_valid,
        "exact_all_fields": exact_all_fields,
        "field_hits": field_hits,
        "per_case": per_case,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluate P02 v1 vs v2 on fixed holdout set.")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA)
    parser.add_argument("--holdout", type=Path, default=DEFAULT_HOLDOUT)
    parser.add_argument("--results-dir", type=Path, default=DEFAULT_RESULTS_DIR)
    parser.add_argument("--versions", nargs="+", default=["v1", "v2"])
    args = parser.parse_args()

    schema = json.loads(args.schema.read_text(encoding="utf-8"))
    holdout_cases = json.loads(args.holdout.read_text(encoding="utf-8"))["cases"]

    summaries = []
    for ver in args.versions:
        ver_dir = args.results_dir / ver
        if not ver_dir.exists():
            print(f"[WARN] Missing results directory: {ver_dir}", file=sys.stderr)
            continue
        summaries.append(evaluate_version(ver_dir, holdout_cases, schema))

    if not summaries:
        print("[ERROR] No version result directories found.", file=sys.stderr)
        return 1

    print("=== Detailed Case Report ===")
    for s in summaries:
        print(f"\n--- Version: {s['version']} ---")
        for c in s["per_case"]:
            status = "PASS" if c["all_match"] else ("SCHEMA_FAIL" if not c["schema_ok"] else "MISMATCH")
            print(f"  [{status}] {c['bug_id']}")
            for err in c["errors"]:
                print(f"      ERROR: {err}")
            for mis in c["mismatches"]:
                print(f"      DIFF : {mis}")

    print("\n=== Markdown Comparison Table ===")
    header = "| Metric | " + " | ".join(s["version"] for s in summaries) + " |"
    sep = "| :--- | " + " | ".join(":---:" for _ in summaries) + " |"
    print(header)
    print(sep)

    def row(label: str, fn) -> None:
        vals = " | ".join(fn(s) for s in summaries)
        print(f"| {label} | {vals} |")

    row("Schema Valid", lambda s: f"{s['schema_valid']}/{s['total']} ({s['schema_valid']/s['total']*100:.0f}%)")
    row("Exact All 5 Labels", lambda s: f"{s['exact_all_fields']}/{s['total']} ({s['exact_all_fields']/s['total']*100:.0f}%)")
    for field in SCORED_FIELDS:
        row(f"`{field}` Accuracy", lambda s, f=field: f"{s['field_hits'][f]}/{s['total']} ({s['field_hits'][f]/s['total']*100:.0f}%)")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
