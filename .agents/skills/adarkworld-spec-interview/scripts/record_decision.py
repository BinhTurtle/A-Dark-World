#!/usr/bin/env python3
"""
Low-freedom deterministic script for recording approved design decisions from
P01 FEAT-*.json missing_context interviews.
- Validates repo-root boundary (blocks path traversal).
- Verifies that --topic exists in the spec's missing_context (blocks hallucinated topics).
- Writes idempotently to decisions/<FEAT-XX>-decisions.json + .md without mutating P01 outputs.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path


def render_markdown(feature_id: str, feature_name: str, decisions: list[dict[str, str]]) -> str:
    lines = [
        f"# Design Decisions — {feature_id}: {feature_name}",
        "",
        "| Topic | Approved Decision | Recorded At (UTC) |",
        "| :--- | :--- | :--- |",
    ]
    for item in decisions:
        topic = item["field_or_topic"].replace("|", "\\|")
        dec = item["approved_decision"].replace("|", "\\|").replace("\n", " ")
        ts = item["recorded_at_utc"]
        lines.append(f"| `{topic}` | {dec} | `{ts}` |")
    lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Safely record a confirmed design decision for a FEAT-*.json spec.")
    parser.add_argument("--spec", type=Path, required=True, help="Path to FEAT-*.json spec file")
    parser.add_argument("--topic", type=str, required=True, help="Exact field_or_topic from missing_context")
    parser.add_argument("--decision", type=str, required=True, help="Human-approved design decision")
    parser.add_argument("--decisions-dir", type=Path, required=True, help="Directory to store decision logs")
    parser.add_argument("--repo-root", type=Path, default=None, help="Repository root security boundary")
    parser.add_argument("--dry-run", action="store_true", help="Validate inputs and preview without writing files")
    args = parser.parse_args()

    resolved_spec = args.spec.resolve()
    resolved_out_dir = args.decisions_dir.resolve()
    if args.repo_root is not None:
        resolved_root = args.repo_root.resolve()
        if not resolved_spec.is_relative_to(resolved_root):
            print(f"[DENIED] Spec path '{resolved_spec}' escapes repo root '{resolved_root}'.", file=sys.stderr)
            return 3
        if not resolved_out_dir.is_relative_to(resolved_root):
            print(f"[DENIED] Decisions dir '{resolved_out_dir}' escapes repo root '{resolved_root}'.", file=sys.stderr)
            return 3

    if not args.spec.exists():
        print(f"[ERROR] Spec file not found: {args.spec}", file=sys.stderr)
        return 2

    decision_text = args.decision.strip()
    if len(decision_text) < 2:
        print("[ERROR] Decision must be non-empty (at least 2 characters).", file=sys.stderr)
        return 2

    try:
        spec_data = json.loads(args.spec.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[ERROR] Invalid spec JSON: {exc}", file=sys.stderr)
        return 2

    missing = spec_data.get("missing_context", [])
    valid_topics = {item.get("field_or_topic") for item in missing if isinstance(item, dict)}
    if args.topic not in valid_topics:
        print(
            f"[ERROR] Topic '{args.topic}' not found in {args.spec.name} missing_context. "
            f"Valid topics: {sorted(t for t in valid_topics if t)}",
            file=sys.stderr,
        )
        return 2

    feature_id = spec_data.get("feature_id", args.spec.stem)
    feature_name = spec_data.get("feature_name", "")
    json_out = resolved_out_dir / f"{feature_id}-decisions.json"
    md_out = resolved_out_dir / f"{feature_id}-decisions.md"

    existing: dict[str, object] = {
        "feature_id": feature_id,
        "feature_name": feature_name,
        "decisions": [],
    }
    if json_out.exists():
        existing = json.loads(json_out.read_text(encoding="utf-8"))

    decisions_list: list[dict[str, str]] = list(existing.get("decisions", []))  # type: ignore[arg-type]
    now_utc = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    updated = False
    for entry in decisions_list:
        if entry.get("field_or_topic") == args.topic:
            entry["approved_decision"] = decision_text
            entry["recorded_at_utc"] = now_utc
            updated = True
            break
    if not updated:
        decisions_list.append(
            {
                "field_or_topic": args.topic,
                "approved_decision": decision_text,
                "recorded_at_utc": now_utc,
            }
        )

    if args.dry_run:
        print(f"[DRY-RUN] Validated topic '{args.topic}' for {feature_id}. Would write to {json_out.name} & {md_out.name}.")
        return 0

    resolved_out_dir.mkdir(parents=True, exist_ok=True)
    payload = {
        "feature_id": feature_id,
        "feature_name": feature_name,
        "decisions": decisions_list,
    }
    json_out.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    md_out.write_text(render_markdown(feature_id, feature_name, decisions_list), encoding="utf-8")
    print(f"[SAVED] Recorded '{args.topic}' for {feature_id} -> {json_out.name} ({len(decisions_list)} total).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
