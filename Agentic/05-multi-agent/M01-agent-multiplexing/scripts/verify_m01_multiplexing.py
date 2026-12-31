#!/usr/bin/env python3
"""
M01 Agent Multiplexing verification suite.
Verifies:
  1. Each of the 3 branches (m01/combat-tests, m01/combat-docs, m01/combat-review)
     modified strictly disjoint files relative to base commit 26e3487 (0 overlap).
  2. All 6 merged artifacts are present inside work/ on main.
  3. Merged FEAT-02 test skeletons pass both check_static_bans.py and validate_generated_tests.py.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

M01_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
BASE_COMMIT = "26e3487"
BRANCHES = ["m01/combat-tests", "m01/combat-docs", "m01/combat-review"]

CHECK_STATIC = REPO_ROOT / ".agents/skills/unity-webgl-code-review/scripts/check_static_bans.py"
VALIDATE_TESTS = REPO_ROOT / ".agents/skills/adarkworld-unity-test-gen/scripts/validate_generated_tests.py"
FEAT02_JSON = REPO_ROOT / "Agentic/01-prompting/P01-instruction-context-design/outputs/FEAT-02.json"
TESTS_DIR = M01_DIR / "work/tests"
RESULTS_DIR = M01_DIR / "results"


def git_changed_files(branch: str) -> set[str]:
    proc = subprocess.run(
        ["git", "-C", str(REPO_ROOT), "diff", "--name-only", f"{BASE_COMMIT}..{branch}"],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"git diff failed for {branch}: {proc.stderr.strip()}")
    return {line.strip() for line in proc.stdout.splitlines() if line.strip()}


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    checks: list[tuple[str, bool, str]] = []
    branch_files: dict[str, list[str]] = {}

    def rec(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    sets: dict[str, set[str]] = {}
    for br in BRANCHES:
        files = git_changed_files(br)
        sets[br] = files
        branch_files[br] = sorted(files)

    all_non_empty = all(len(s) > 0 for s in sets.values())
    overlap_12 = sets[BRANCHES[0]] & sets[BRANCHES[1]]
    overlap_13 = sets[BRANCHES[0]] & sets[BRANCHES[2]]
    overlap_23 = sets[BRANCHES[1]] & sets[BRANCHES[2]]
    total_overlap = len(overlap_12) + len(overlap_13) + len(overlap_23)
    rec(
        "multiplex:disjoint-branch-files",
        all_non_empty and total_overlap == 0,
        f"counts={{tests:{len(sets[BRANCHES[0]])}, docs:{len(sets[BRANCHES[1]])}, review:{len(sets[BRANCHES[2]])}}}, overlap={total_overlap}",
    )

    merged_files = [f for flist in branch_files.values() for f in flist]
    all_exist = all((REPO_ROOT / f).exists() for f in merged_files)
    rec(
        "merge:all-6-files-present-on-main",
        all_exist and len(merged_files) == 6,
        f"present={sum(1 for f in merged_files if (REPO_ROOT / f).exists())}/6",
    )

    r_ban = subprocess.run(
        [sys.executable, str(CHECK_STATIC), str(TESTS_DIR), "--repo-root", str(REPO_ROOT)],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
    )
    rec("verify:merged-tests-static-ban-clean", r_ban.returncode == 0, r_ban.stdout.strip())

    r_val = subprocess.run(
        [
            sys.executable,
            str(VALIDATE_TESTS),
            "--spec", str(FEAT02_JSON),
            "--editmode", str(TESTS_DIR / "FEAT02EditModeTests.cs"),
            "--playmode", str(TESTS_DIR / "FEAT02PlayModeTests.cs"),
            "--checklist", str(TESTS_DIR / "FEAT02WebGLPlayTestChecklist.md"),
            "--attempt", "1",
            "--repo-root", str(REPO_ROOT),
        ],
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=10,
    )
    rec("verify:merged-tests-ac-coverage", r_val.returncode == 0, r_val.stdout.strip())

    passed = sum(1 for _, ok, _ in checks if ok)
    (RESULTS_DIR / "m01-reconciliation.json").write_text(
        json.dumps(
            {
                "base_commit": BASE_COMMIT,
                "branch_files": branch_files,
                "pairwise_overlap_count": total_overlap,
                "passed": passed,
                "total": len(checks),
            },
            ensure_ascii=False,
            indent=2,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"\nSummary: {passed}/{len(checks)} M01 multiplexing & merge checks passed.")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    raise SystemExit(main())
