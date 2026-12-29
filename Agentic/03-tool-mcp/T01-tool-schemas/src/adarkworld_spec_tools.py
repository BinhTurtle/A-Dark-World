#!/usr/bin/env python3
"""
Host tool registry and execution engine for A Dark World (T01 - Tool Schemas).
Demonstrates: Model proposes tool+args -> Host validates schema -> Handler runs (or returns isError).
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

T01_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]

# Reuse S07 topic_mapper without duplicating dependency-mapping logic
TOPIC_MAPPER_DIR = REPO_ROOT / ".agents/skills/adarkworld-unity-test-gen/scripts"
if str(TOPIC_MAPPER_DIR) not in sys.path:
    sys.path.insert(0, str(TOPIC_MAPPER_DIR))

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from host_validator import make_error, make_success, validate_tool_arguments  # noqa: E402
from topic_mapper import ac_needs_ignore_guard, extract_resolved_topics  # noqa: E402

SCHEMA_FILE = T01_DIR / "schemas/tools-schema.json"
SPECS_DIR = REPO_ROOT / "Agentic/01-prompting/P01-instruction-context-design/outputs"


def load_tools_catalog() -> dict[str, dict[str, Any]]:
    data = json.loads(SCHEMA_FILE.read_text(encoding="utf-8"))
    return {t["name"]: t for t in data.get("tools", [])}


def load_spec(feature_id: str) -> dict[str, Any]:
    spec_path = (SPECS_DIR / f"{feature_id}.json").resolve()
    if not spec_path.is_relative_to(SPECS_DIR.resolve()) or not spec_path.exists():
        raise FileNotFoundError(f"Spec not found for {feature_id}")
    return json.loads(spec_path.read_text(encoding="utf-8"))


def handle_get_feature_spec_status(args: dict[str, Any]) -> dict[str, Any]:
    feature_id = args["feature_id"]
    section = args.get("section", "all")
    v_method = args.get("verification_method")

    if section in {"summary", "missing_context"} and v_method is not None:
        return make_error(
            "INCOMPATIBLE_ARGUMENTS",
            f"'verification_method' cannot be combined with section='{section}'.",
            invalid_field="verification_method",
            expected="Omit 'verification_method' or set section='acceptance_criteria' / 'all'",
            fix_hint="Remove 'verification_method' or change 'section' to 'acceptance_criteria'.",
        )

    spec = load_spec(feature_id)
    acs = spec.get("acceptance_criteria", [])
    if v_method:
        acs = [ac for ac in acs if ac.get("verification_method") == v_method]

    missing = spec.get("missing_context", [])
    result: dict[str, Any] = {
        "feature_id": spec.get("feature_id"),
        "feature_name": spec.get("feature_name"),
        "pillar": spec.get("pillar"),
        "section_returned": section,
    }

    if section in {"summary", "all"}:
        result["summary"] = spec.get("summary")
        result["counts"] = {
            "acceptance_criteria": len(spec.get("acceptance_criteria", [])),
            "filtered_acceptance_criteria": len(acs),
            "open_missing_context": len(missing),
        }
    if section in {"acceptance_criteria", "all"}:
        result["acceptance_criteria"] = [
            {
                "ac_id": ac.get("ac_id"),
                "verification_method": ac.get("verification_method"),
                "then": ac.get("then"),
            }
            for ac in acs
        ]
    if section in {"missing_context", "all"}:
        result["missing_context_topics"] = [m.get("field_or_topic") for m in missing]

    return make_success(result)


def handle_check_ac_test_readiness(args: dict[str, Any]) -> dict[str, Any]:
    feature_id = args["feature_id"]
    ac_id = args["ac_id"]
    spec = load_spec(feature_id)
    acs = spec.get("acceptance_criteria", [])
    ac_map = {ac.get("ac_id"): ac for ac in acs if isinstance(ac, dict)}

    if ac_id not in ac_map:
        valid_ids = [ac.get("ac_id") for ac in acs if isinstance(ac, dict)]
        return make_error(
            "AC_NOT_FOUND",
            f"'{ac_id}' does not exist in {feature_id}.",
            invalid_field="ac_id",
            expected=valid_ids,
            fix_hint=f"Retry with an existing ac_id for {feature_id}: {valid_ids[0]}..{valid_ids[-1]}.",
        )

    ac = ac_map[ac_id]
    needs_ignore, unresolved = ac_needs_ignore_guard(
        ac,
        spec.get("missing_context", []),
        extract_resolved_topics(None),
    )
    return make_success(
        {
            "feature_id": feature_id,
            "ac_id": ac_id,
            "verification_method": ac.get("verification_method"),
            "readiness_status": "blocked_by_missing_context" if needs_ignore else "ready_for_concrete_assert",
            "unresolved_topics": unresolved,
            "recommended_attribute": "[Ignore(\"Pending S05 decision\")]" if needs_ignore else "[Test] / [UnityTest]",
        }
    )


HANDLERS = {
    "get_feature_spec_status": handle_get_feature_spec_status,
    "check_ac_test_readiness": handle_check_ac_test_readiness,
}


def execute_tool_call(tool_name: str, raw_arguments: Any) -> dict[str, Any]:
    """Host gate: validate tool existence & input schema before executing any handler."""
    catalog = load_tools_catalog()
    if tool_name not in catalog:
        return make_error(
            "UNKNOWN_TOOL",
            f"Tool '{tool_name}' is not registered in this host.",
            invalid_field="tool_name",
            expected=sorted(catalog.keys()),
            fix_hint=f"Choose one of the registered tools: {sorted(catalog.keys())}.",
        )

    validated, err = validate_tool_arguments(catalog[tool_name], raw_arguments)
    if err is not None:
        return err

    assert validated is not None
    return HANDLERS[tool_name](validated)
