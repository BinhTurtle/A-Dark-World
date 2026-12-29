#!/usr/bin/env python3
"""
Host-side JSON Schema validator for T01 Tool Schemas.
Validates model-proposed tool calls BEFORE dispatching handlers and returns
structured MCP isError=True payloads with actionable fix_hint for self-correction.
"""

from __future__ import annotations

import json
import re
from typing import Any


def make_error(
    error_code: str,
    message: str,
    *,
    invalid_field: str | None = None,
    expected: Any = None,
    fix_hint: str = "",
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "error_code": error_code,
        "message": message,
    }
    if invalid_field is not None:
        payload["invalid_field"] = invalid_field
    if expected is not None:
        payload["expected"] = expected
    if fix_hint:
        payload["fix_hint"] = fix_hint
    return {
        "isError": True,
        "content": [
            {
                "type": "text",
                "text": json.dumps(payload, ensure_ascii=False, indent=2),
            }
        ],
        "structuredError": payload,
    }


def make_success(data: dict[str, Any]) -> dict[str, Any]:
    return {
        "isError": False,
        "content": [
            {
                "type": "text",
                "text": json.dumps(data, ensure_ascii=False, indent=2),
            }
        ],
        "structuredContent": data,
    }


def validate_tool_arguments(
    tool_def: dict[str, Any],
    raw_arguments: Any,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    """
    Validates raw_arguments against tool_def['inputSchema'].
    Returns (validated_args_with_defaults, None) on success,
    or (None, mcp_is_error_response) on validation failure.
    """
    schema = tool_def.get("inputSchema", {})
    if not isinstance(raw_arguments, dict):
        return None, make_error(
            "INVALID_ARGUMENT_TYPE",
            "Tool arguments must be a JSON object.",
            expected="object",
            fix_hint=f"Pass a JSON object matching required keys: {schema.get('required', [])}.",
        )

    props: dict[str, dict[str, Any]] = schema.get("properties", {})
    required: list[str] = schema.get("required", [])
    additional_allowed: bool = schema.get("additionalProperties", True)

    if not additional_allowed:
        unknown_keys = sorted(k for k in raw_arguments if k not in props)
        if unknown_keys:
            return None, make_error(
                "UNKNOWN_PROPERTIES",
                f"Unexpected parameter(s): {unknown_keys}.",
                invalid_field=unknown_keys[0],
                expected=sorted(props.keys()),
                fix_hint=f"Remove unknown key(s) {unknown_keys} and only use allowed parameters: {sorted(props.keys())}.",
            )

    missing_keys = [k for k in required if k not in raw_arguments or raw_arguments[k] is None]
    if missing_keys:
        return None, make_error(
            "MISSING_REQUIRED_FIELD",
            f"Missing required parameter(s): {missing_keys}.",
            invalid_field=missing_keys[0],
            expected={k: props.get(k, {}).get("enum") or props.get(k, {}).get("pattern") or props.get(k, {}).get("type") for k in missing_keys},
            fix_hint=f"Include required parameter '{missing_keys[0]}' in your next tool call.",
        )

    normalized: dict[str, Any] = {}
    for key, spec in props.items():
        if key not in raw_arguments:
            if "default" in spec:
                normalized[key] = spec["default"]
            continue
        val = raw_arguments[key]
        expected_type = spec.get("type")
        if expected_type == "string" and not isinstance(val, str):
            return None, make_error(
                "INVALID_FIELD_TYPE",
                f"Parameter '{key}' must be a string, got {type(val).__name__}.",
                invalid_field=key,
                expected="string",
                fix_hint=f"Provide '{key}' as a string value.",
            )
        if "enum" in spec and val not in spec["enum"]:
            return None, make_error(
                "ENUM_VIOLATION",
                f"Parameter '{key}' has invalid value '{val}'.",
                invalid_field=key,
                expected=spec["enum"],
                fix_hint=f"Retry with '{key}' set to one of: {spec['enum']}.",
            )
        if "pattern" in spec and isinstance(val, str):
            if not re.match(spec["pattern"], val):
                return None, make_error(
                    "PATTERN_MISMATCH",
                    f"Parameter '{key}' value '{val}' does not match pattern '{spec['pattern']}'.",
                    invalid_field=key,
                    expected=spec["pattern"],
                    fix_hint=f"Format '{key}' to match '{spec['pattern']}' (e.g. 'AC-01').",
                )
        normalized[key] = val

    return normalized, None
