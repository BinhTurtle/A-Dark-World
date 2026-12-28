#!/usr/bin/env python3
"""
Extracts unresolved missing_context items from P01 FEAT-*.json spec files
into a human-friendly summary for interactive design interviews.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser(description="List missing_context items from P01 FEAT-*.json files.")
    parser.add_argument("target", type=Path, help="Path to a FEAT-*.json file or outputs/ directory")
    parser.add_argument("--repo-root", type=Path, default=None, help="Repository root security boundary")
    args = parser.parse_args()

    resolved_target = args.target.resolve()
    if args.repo_root is not None:
        resolved_root = args.repo_root.resolve()
        if not resolved_target.is_relative_to(resolved_root):
            print(f"[DENIED] Target path '{resolved_target}' escapes repo root '{resolved_root}'.", file=sys.stderr)
            return 3

    if not args.target.exists():
        print(f"[ERROR] Target path not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else sorted(args.target.glob("FEAT-*.json"))
    if not files:
        print(f"[INFO] No FEAT-*.json files found in {args.target}")
        return 0

    total_q = 0
    for f in files:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            print(f"[ERROR] Failed to read {f.name}: {exc}", file=sys.stderr)
            continue

        missing = data.get("missing_context", [])
        print(f"=== {data.get('feature_id', f.stem)}: {data.get('feature_name', '')} ({len(missing)} open items) ===")
        for idx, item in enumerate(missing, start=1):
            total_q += 1
            print(f"  {idx}. [{item.get('field_or_topic', 'unknown')}]")
            print(f"     Question : {item.get('question_for_human', '')}")
            print(f"     Why Agent: {item.get('why_needed_for_agent', '')}")
        print()

    print(f"Total unresolved questions: {total_q}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
