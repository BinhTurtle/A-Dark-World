#!/usr/bin/env python3
"""
Deterministic test target planner (Step 1 of adarkworld-unity-test-gen).
Reads P01 FEAT-*.json (and optional S05 decisions JSON), routes each AC-*
by verification_method, and detects unresolved missing_context dependencies.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from topic_mapper import ac_needs_ignore_guard, extract_resolved_topics


def check_boundary(path: Path, repo_root: Path | None, label: str) -> int:
    if repo_root is None:
        return 0
    resolved_target = path.resolve()
    resolved_root = repo_root.resolve()
    if not resolved_target.is_relative_to(resolved_root):
        print(f"[DENIED] {label} '{resolved_target}' escapes repo root '{resolved_root}'.", file=sys.stderr)
        return 3
    return 0


def build_plan(
    spec_data: dict,
    decisions_data: dict | None,
    legacy_coarse_unlock: bool = False,
) -> dict:
    resolved_topics = extract_resolved_topics(decisions_data)
    missing_items = spec_data.get("missing_context", [])
    routed: dict[str, list[dict]] = {
        "unity_editmode_test": [],
        "unity_playmode_test": [],
        "webgl_manual_check": [],
    }
    unknown_methods: list[str] = []

    for ac in spec_data.get("acceptance_criteria", []):
        if not isinstance(ac, dict):
            continue
        method = str(ac.get("verification_method", "")).strip()
        then_text = str(ac.get("then", ""))
        needs_ignore_guard, unresolved_topics = ac_needs_ignore_guard(
            ac,
            missing_items,
            resolved_topics,
            legacy_coarse_unlock=legacy_coarse_unlock,
        )

        entry = {
            "ac_id": ac.get("ac_id", ""),
            "verification_method": method,
            "needs_ignore_guard": needs_ignore_guard,
            "unresolved_topics": unresolved_topics,
            "source_quote": ac.get("source_quote", ""),
            "given": ac.get("given", ""),
            "when": ac.get("when", ""),
            "then": then_text,
        }
        if method in routed:
            routed[method].append(entry)
        else:
            unknown_methods.append(f"{entry['ac_id']}:{method}")

    return {
        "feature_id": spec_data.get("feature_id", ""),
        "feature_name": spec_data.get("feature_name", ""),
        "total_ac": sum(len(v) for v in routed.values()),
        "resolved_decisions_count": len(resolved_topics),
        "resolved_topics": sorted(resolved_topics),
        "unknown_methods": unknown_methods,
        "routed": routed,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Plan Unity EditMode/PlayMode/WebGL tests from P01 FEAT-*.json.")
    parser.add_argument("--spec", type=Path, required=True, help="Path to FEAT-*.json spec file")
    parser.add_argument("--decisions", type=Path, default=None, help="Optional S05 <FEAT-XX>-decisions.json file")
    parser.add_argument("--repo-root", type=Path, default=None, help="Repository root security boundary")
    parser.add_argument("--json-out", type=Path, default=None, help="Optional path to save structured plan JSON")
    parser.add_argument(
        "--legacy-coarse-unlock",
        action="store_true",
        help="[DEPRECATED, sunset 2027-02-01] Unlock all ACs if any decision exists.",
    )
    args = parser.parse_args()

    if args.legacy_coarse_unlock:
        print(
            "[DEPRECATION WARNING] --legacy-coarse-unlock is deprecated in v1.1.0 "
            "and will be removed on 2027-02-01. Use per-topic S05 decision mapping.",
            file=sys.stderr,
        )

    for path, lbl in [
        (args.spec, "Spec path"),
        (args.decisions, "Decisions path"),
        (args.json_out, "JSON output path"),
    ]:
        if path is not None:
            rc = check_boundary(path, args.repo_root, lbl)
            if rc != 0:
                return rc

    if not args.spec.exists():
        print(f"[ERROR] Spec file not found: {args.spec}", file=sys.stderr)
        return 2

    try:
        spec_data = json.loads(args.spec.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[ERROR] Invalid spec JSON: {exc}", file=sys.stderr)
        return 2

    decisions_data = None
    if args.decisions is not None and args.decisions.exists():
        try:
            decisions_data = json.loads(args.decisions.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[ERROR] Invalid decisions JSON: {exc}", file=sys.stderr)
            return 2

    plan = build_plan(spec_data, decisions_data, legacy_coarse_unlock=args.legacy_coarse_unlock)
    if plan["unknown_methods"]:
        print(f"[ERROR] Unknown verification_method values: {plan['unknown_methods']}", file=sys.stderr)
        return 2

    if args.json_out is not None:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    r = plan["routed"]
    ignore_ids = [
        item["ac_id"]
        for bucket in r.values()
        for item in bucket
        if item["needs_ignore_guard"]
    ]
    print(
        f"[PLAN] {plan['feature_id']} ({plan['total_ac']} ACs): "
        f"EditMode={len(r['unity_editmode_test'])}, "
        f"PlayMode={len(r['unity_playmode_test'])}, "
        f"WebGLChecklist={len(r['webgl_manual_check'])}, "
        f"NeedsIgnoreGuard={ignore_ids}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
