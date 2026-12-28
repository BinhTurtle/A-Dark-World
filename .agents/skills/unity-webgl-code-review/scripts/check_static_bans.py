#!/usr/bin/env python3
"""
Deterministic static scanner for Unity C# (.cs) files in A Dark World.
Checks WebGL compatibility, Legacy Input usage, and hardcoded Resources.Load calls.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path


PATTERNS: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "WEBGL-01",
        "BLOCKER",
        re.compile(r"\b(System\.IO\.(File|Directory|FileStream|StreamWriter|StreamReader)|File\.(WriteAllText|ReadAllText|Exists))\b"),
        "Direct System.IO file access is unsupported on WebGL browser builds.",
    ),
    (
        "WEBGL-02",
        "BLOCKER",
        re.compile(r"(?:\b(?:Thread\.Sleep|new\s+Thread\s*\()|\.(?:Wait\s*\(|Result\b))"),
        "Blocking thread or sync wait can freeze/crash single-threaded WebGL runtime.",
    ),
    (
        "INPUT-01",
        "HIGH",
        re.compile(r"\bInput\.(GetKey|GetKeyDown|GetKeyUp|GetMouseButton|GetMouseButtonDown|GetAxis|GetAxisRaw|mousePosition)\b"),
        "Legacy Input Manager detected; use com.unity.inputsystem (InputAction) instead.",
    ),
    (
        "ASSET-01",
        "MEDIUM",
        re.compile(r"\bResources\.Load(?:<[^>]+>)?\s*\("),
        "Hardcoded Resources.Load couples logic to asset paths; use ScriptableObject or [SerializeField] references.",
    ),
]


def scan_file(cs_path: Path) -> list[str]:
    findings: list[str] = []
    try:
        lines = cs_path.read_text(encoding="utf-8", errors="replace").splitlines()
    except OSError as exc:
        return [f"{cs_path}:0 [IO-ERR] Cannot read file: {exc}"]

    for idx, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("//"):
            continue
        for rule_id, severity, regex, msg in PATTERNS:
            if regex.search(line):
                findings.append(f"{cs_path.as_posix()}:{idx} [{severity}][{rule_id}] {msg}")
    return findings


def main() -> int:
    parser = argparse.ArgumentParser(description="Scan Unity C# files for WebGL/Input/Asset issues.")
    parser.add_argument("target", type=Path, help="Path to a .cs file or directory containing .cs files")
    parser.add_argument(
        "--repo-root",
        type=Path,
        default=None,
        help="Optional repository root boundary; rejects paths outside this directory.",
    )
    args = parser.parse_args()

    resolved_target = args.target.resolve()
    if args.repo_root is not None:
        resolved_root = args.repo_root.resolve()
        if not resolved_target.is_relative_to(resolved_root):
            print(
                f"[DENIED] Target path '{resolved_target}' escapes repo root '{resolved_root}'.",
                file=sys.stderr,
            )
            return 3

    if not args.target.exists():
        print(f"[ERROR] Target path not found: {args.target}", file=sys.stderr)
        return 2

    files = [args.target] if args.target.is_file() else sorted(args.target.rglob("*.cs"))
    if not files:
        print(f"[INFO] No .cs files found under: {args.target}")
        return 0

    all_findings: list[str] = []
    for f in files:
        all_findings.extend(scan_file(f))

    if not all_findings:
        print(f"[CLEAN] Scanned {len(files)} file(s): 0 static ban violations found.")
        return 0

    print(f"[FOUND] {len(all_findings)} violation(s) across {len(files)} file(s):")
    for item in all_findings:
        print(f"  - {item}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
