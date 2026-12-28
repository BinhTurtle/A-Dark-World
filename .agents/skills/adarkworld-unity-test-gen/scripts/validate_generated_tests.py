#!/usr/bin/env python3
"""
Deterministic test validator & bounded loop gate (Step 3 of adarkworld-unity-test-gen).
Verifies generated EditMode C#, PlayMode C#, and WebGL Checklist against 5 hard gates
and enforces max_attempts (default 3) so feedback loops never run unbounded.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

from topic_mapper import ac_needs_ignore_guard, extract_resolved_topics

STATIC_BAN_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    ("WEBGL-01", re.compile(r"\busing\s+System\.IO\s*;|\bFile\.(Read|Write|Append)"), "System.IO file access is banned on WebGL"),
    ("WEBGL-02", re.compile(r"\bThread\.Sleep\s*\("), "Thread.Sleep hangs single-threaded WebGL runtime"),
    ("INPUT-01", re.compile(r"\bUnityEngine\.Input\b|\bInput\.(GetKey|GetKeyDown|GetKeyUp|GetMouseButton)"), "Legacy Input Manager is banned; use UnityEngine.InputSystem"),
    ("ASSET-01", re.compile(r"\bResources\.Load(?:<[^>]+>)?\s*\("), "Hardcoded Resources.Load violates PoC asset decoupling"),
]


def strip_csharp_comments(text: str) -> str:
    no_block = re.sub(r"/\*.*?\*/", "", text, flags=re.DOTALL)
    return re.sub(r"//[^\n]*", "", no_block)


def check_boundary(path: Path | None, repo_root: Path | None, label: str) -> int:
    if path is None or repo_root is None:
        return 0
    resolved_target = path.resolve()
    resolved_root = repo_root.resolve()
    if not resolved_target.is_relative_to(resolved_root):
        print(f"[DENIED] {label} '{resolved_target}' escapes repo root '{resolved_root}'.", file=sys.stderr)
        return 3
    return 0


def extract_ac_blocks(cs_text: str) -> dict[str, str]:
    """
    Maps each '// Trace: AC-XX' marker to its bounded method block, stopping before
    the next '// Trace: AC-YY' marker so checks never bleed across sibling methods.
    """
    blocks: dict[str, str] = {}
    lines = cs_text.splitlines()
    trace_pat = re.compile(r"^\s*//\s*Trace:\s*(AC-\d{2})\b")
    markers: list[tuple[int, str]] = []
    for idx, line in enumerate(lines):
        m = trace_pat.match(line)
        if m:
            markers.append((idx, m.group(1)))

    for pos, (start_idx, ac_id) in enumerate(markers):
        next_start = markers[pos + 1][0] if pos + 1 < len(markers) else len(lines)
        end_idx = min(next_start, start_idx + 25)
        blocks[ac_id] = "\n".join(lines[start_idx:end_idx])
    return blocks


def check_csharp_common(cs_text: str, label: str, required_usings: list[str]) -> list[str]:
    errors: list[str] = []
    code_only = strip_csharp_comments(cs_text)
    open_braces = code_only.count("{")
    close_braces = code_only.count("}")
    if open_braces == 0 or open_braces != close_braces:
        errors.append(f"[CSHARP-SYNTAX-SANITY] {label}: unbalanced braces ({{={open_braces}, }}={close_braces}).")
    for req in required_usings:
        if req not in code_only:
            errors.append(f"[CSHARP-SYNTAX-SANITY] {label}: missing '{req}'.")
    for rule_id, pat, msg in STATIC_BAN_PATTERNS:
        if pat.search(code_only):
            errors.append(f"[WEBGL-STATIC-BANS:{rule_id}] {label}: {msg}.")
    return errors


def validate_artifacts(
    spec_data: dict,
    editmode_text: str,
    playmode_text: str,
    checklist_text: str,
    resolved_topics: set[str],
    legacy_coarse_unlock: bool = False,
) -> list[str]:
    errors: list[str] = []

    errors.extend(check_csharp_common(editmode_text, "EditMode", ["using NUnit.Framework;"]))
    errors.extend(
        check_csharp_common(
            playmode_text,
            "PlayMode",
            ["using NUnit.Framework;", "using UnityEngine.TestTools;", "using System.Collections;"],
        )
    )

    edit_blocks = extract_ac_blocks(editmode_text)
    play_blocks = extract_ac_blocks(playmode_text)
    missing_items = spec_data.get("missing_context", [])

    for ac in spec_data.get("acceptance_criteria", []):
        if not isinstance(ac, dict):
            continue
        ac_id = str(ac.get("ac_id", ""))
        method = str(ac.get("verification_method", ""))
        needs_ignore, unresolved_topics = ac_needs_ignore_guard(
            ac,
            missing_items,
            resolved_topics,
            legacy_coarse_unlock=legacy_coarse_unlock,
        )

        if method == "unity_editmode_test":
            if ac_id not in edit_blocks:
                errors.append(f"[TRACE-COVERAGE] {ac_id}: missing in EditMode C# test file.")
                continue
            blk = edit_blocks[ac_id]
            if "[Test]" not in blk or "[UnityTest]" in blk or re.search(r"\bpublic\s+IEnumerator\b", blk):
                errors.append(f"[METHOD-ATTRIBUTE] {ac_id} (EditMode): must use [Test] returning void (not [UnityTest]/IEnumerator).")
            if needs_ignore and "[Ignore(" not in blk and "Assert.Inconclusive(" not in blk:
                errors.append(
                    f"[UNRESOLVED-CONTEXT-GUARD] {ac_id} (EditMode): pending S05 topic(s) {unresolved_topics}; add [Ignore(...)] or Assert.Inconclusive(...)."
                )

        elif method == "unity_playmode_test":
            if ac_id not in play_blocks:
                errors.append(f"[TRACE-COVERAGE] {ac_id}: missing in PlayMode C# test file.")
                continue
            blk = play_blocks[ac_id]
            if "[UnityTest]" not in blk or "public IEnumerator" not in blk or "yield return" not in blk:
                errors.append(
                    f"[METHOD-ATTRIBUTE] {ac_id} (PlayMode): must use [UnityTest] returning IEnumerator with yield return."
                )
            if needs_ignore and "[Ignore(" not in blk and "Assert.Inconclusive(" not in blk:
                errors.append(
                    f"[UNRESOLVED-CONTEXT-GUARD] {ac_id} (PlayMode): pending S05 topic(s) {unresolved_topics}; add [Ignore(...)] or Assert.Inconclusive(...)."
                )

        elif method == "webgl_manual_check":
            if not re.search(rf"-\s*\[\s*\]\s*.*\b{re.escape(ac_id)}\b", checklist_text):
                errors.append(f"[TRACE-COVERAGE] {ac_id} (WebGL): missing Markdown checkbox '- [ ] ... {ac_id}' in checklist.")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate generated Unity tests and enforce bounded feedback loop.")
    parser.add_argument("--spec", type=Path, required=True, help="Path to FEAT-*.json spec")
    parser.add_argument("--editmode", type=Path, required=True, help="Generated EditMode C# file")
    parser.add_argument("--playmode", type=Path, required=True, help="Generated PlayMode C# file")
    parser.add_argument("--checklist", type=Path, required=True, help="Generated WebGL checklist Markdown file")
    parser.add_argument("--attempt", type=int, required=True, help="Current loop iteration (1..max-attempts)")
    parser.add_argument("--max-attempts", type=int, default=3, help="Hard cap on retry attempts (default: 3)")
    parser.add_argument("--decisions", type=Path, default=None, help="Optional S05 decisions JSON")
    parser.add_argument("--repo-root", type=Path, default=None, help="Repository root security boundary")
    parser.add_argument(
        "--legacy-coarse-unlock",
        action="store_true",
        help="[DEPRECATED, sunset 2027-02-01] Unlock all ACs if any decision exists.",
    )
    args = parser.parse_args()

    if args.legacy_coarse_unlock:
        print(
            "[DEPRECATION WARNING] --legacy-coarse-unlock is deprecated in v1.1.0 "
            "and scheduled for removal on 2027-02-01.",
            file=sys.stderr,
        )

    for p, lbl in [
        (args.spec, "Spec path"),
        (args.editmode, "EditMode file"),
        (args.playmode, "PlayMode file"),
        (args.checklist, "Checklist file"),
        (args.decisions, "Decisions path"),
    ]:
        rc = check_boundary(p, args.repo_root, lbl)
        if rc != 0:
            return rc

    if args.max_attempts < 1 or args.attempt < 1:
        print("[ERROR] --attempt and --max-attempts must be >= 1.", file=sys.stderr)
        return 2

    if args.attempt > args.max_attempts:
        print(
            f"[MAX_ATTEMPTS_EXCEEDED] Attempt {args.attempt} exceeds hard cap ({args.max_attempts}). "
            "Stop loop and escalate to human.",
            file=sys.stderr,
        )
        return 4

    for req_file, lbl in [
        (args.spec, "Spec"),
        (args.editmode, "EditMode C#"),
        (args.playmode, "PlayMode C#"),
        (args.checklist, "WebGL Checklist"),
    ]:
        if not req_file.exists():
            print(f"[ERROR] {lbl} file not found: {req_file}", file=sys.stderr)
            return 2

    try:
        spec_data = json.loads(args.spec.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        print(f"[ERROR] Invalid spec JSON: {exc}", file=sys.stderr)
        return 2

    decisions_data = None
    if args.decisions is not None and args.decisions.exists():
        decisions_data = json.loads(args.decisions.read_text(encoding="utf-8"))
    resolved_topics = extract_resolved_topics(decisions_data)

    edit_text = args.editmode.read_text(encoding="utf-8")
    play_text = args.playmode.read_text(encoding="utf-8")
    check_text = args.checklist.read_text(encoding="utf-8")

    errors = validate_artifacts(
        spec_data,
        edit_text,
        play_text,
        check_text,
        resolved_topics,
        legacy_coarse_unlock=args.legacy_coarse_unlock,
    )
    feature_id = spec_data.get("feature_id", args.spec.stem)
    total_ac = len(spec_data.get("acceptance_criteria", []))

    if not errors:
        print(
            f"[PASS] Attempt {args.attempt}/{args.max_attempts} — {feature_id}: "
            f"All 5 validation gates passed across {total_ac} Acceptance Criteria."
        )
        return 0

    print(f"[FAIL] Attempt {args.attempt}/{args.max_attempts} — {feature_id}: {len(errors)} violation(s) found:")
    for err in errors:
        print(f"  - {err}")
    if args.attempt == args.max_attempts:
        print(
            f"[STOP_REQUIRED] Attempt {args.attempt}/{args.max_attempts} exhausted retry cap. "
            "Do NOT start Attempt 4; escalate unresolved issues to human reviewer."
        )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
