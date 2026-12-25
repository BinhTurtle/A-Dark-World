#!/usr/bin/env python3
"""
Deterministic JSON Schema validator for P01 outputs (Python 3.12 stdlib only).
Validates outputs/*.json against schema/acceptance-criteria.schema.json and
reports Evaluation Gateway metrics (>= 90% schema-valid).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any


BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_SCHEMA_PATH = BASE_DIR / "schema" / "acceptance-criteria.schema.json"
DEFAULT_OUTPUTS_DIR = BASE_DIR / "outputs"


def validate_node(value: Any, schema: dict[str, Any], path: str, errors: list[str]) -> None:
    expected_type = schema.get("type")
    if expected_type == "object":
        if not isinstance(value, dict):
            errors.append(f"{path}: expected object, got {type(value).__name__}")
            return
        required = schema.get("required", [])
        for key in required:
            if key not in value:
                errors.append(f"{path}: missing required field '{key}'")
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = set(value.keys()) - set(props.keys())
            for key in sorted(extra):
                errors.append(f"{path}: unexpected field '{key}' (additionalProperties=false)")
        for key, subschema in props.items():
            if key in value:
                validate_node(value[key], subschema, f"{path}.{key}", errors)

    elif expected_type == "array":
        if not isinstance(value, list):
            errors.append(f"{path}: expected array, got {type(value).__name__}")
            return
        min_items = schema.get("minItems")
        if min_items is not None and len(value) < min_items:
            errors.append(f"{path}: expected at least {min_items} item(s), got {len(value)}")
        item_schema = schema.get("items")
        if item_schema:
            for idx, item in enumerate(value):
                validate_node(item, item_schema, f"{path}[{idx}]", errors)

    elif expected_type == "string":
        if not isinstance(value, str):
            errors.append(f"{path}: expected string, got {type(value).__name__}")
            return
        if "const" in schema and value != schema["const"]:
            errors.append(f"{path}: expected constant '{schema['const']}', got '{value}'")
        if "enum" in schema and value not in schema["enum"]:
            errors.append(f"{path}: '{value}' not in allowed enum {schema['enum']}")
        min_len = schema.get("minLength")
        if min_len is not None and len(value.strip()) < min_len:
            errors.append(f"{path}: length {len(value.strip())} < minLength {min_len}")
        pattern = schema.get("pattern")
        if pattern and not re.match(pattern, value):
            errors.append(f"{path}: '{value}' does not match pattern '{pattern}'")

    elif expected_type == "boolean":
        if not isinstance(value, bool):
            errors.append(f"{path}: expected boolean, got {type(value).__name__}")


def check_semantic_rules(data: dict[str, Any], errors: list[str]) -> list[str]:
    warnings: list[str] = []
    ac_list = data.get("acceptance_criteria", [])
    ac_ids = [item.get("ac_id") for item in ac_list if isinstance(item, dict)]
    if len(ac_ids) != len(set(ac_ids)):
        errors.append("$.acceptance_criteria: duplicate ac_id detected")

    # Check if 'unknown' is used anywhere without missing_context explanation
    raw_text = json.dumps(data, ensure_ascii=False)
    has_unknown = '"unknown"' in raw_text
    missing = data.get("missing_context", [])
    if has_unknown and len(missing) == 0:
        warnings.append(
            "Output contains 'unknown' values but 'missing_context' is empty; "
            "consider documenting questions for the human reviewer."
        )
    return warnings


def validate_file(file_path: Path, schema: dict[str, Any]) -> tuple[bool, list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        content = file_path.read_text(encoding="utf-8")
        data = json.loads(content)
    except json.JSONDecodeError as exc:
        return False, [f"Invalid JSON syntax: {exc}"], warnings
    except OSError as exc:
        return False, [f"Cannot read file: {exc}"], warnings

    validate_node(data, schema, "$", errors)
    if isinstance(data, dict) and not errors:
        warnings = check_semantic_rules(data, errors)
    return len(errors) == 0, errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate P01 JSON outputs against schema.")
    parser.add_argument("--schema", type=Path, default=DEFAULT_SCHEMA_PATH, help="Path to JSON schema")
    parser.add_argument("--outputs-dir", type=Path, default=DEFAULT_OUTPUTS_DIR, help="Directory with output .json files")
    parser.add_argument("--file", type=Path, default=None, help="Validate a single JSON file")
    args = parser.parse_args()

    if not args.schema.exists():
        print(f"[ERROR] Schema not found: {args.schema}", file=sys.stderr)
        return 2

    schema = json.loads(args.schema.read_text(encoding="utf-8"))
    targets = [args.file] if args.file else sorted(args.outputs_dir.glob("*.json"))

    if not targets:
        print(f"[INFO] No .json files found in {args.outputs_dir}")
        return 1

    passed = 0
    for target in targets:
        ok, errors, warnings = validate_file(target, schema)
        status = "PASS" if ok else "FAIL"
        print(f"[{status}] {target.name}")
        for err in errors:
            print(f"  - ERROR: {err}")
        for warn in warnings:
            print(f"  - WARN : {warn}")
        if ok:
            passed += 1

    total = len(targets)
    rate = (passed / total) * 100.0
    print(f"\nSummary: {passed}/{total} valid ({rate:.1f}%) — Gateway threshold: >= 90.0%")
    return 0 if (passed == total or rate >= 90.0) and passed > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
