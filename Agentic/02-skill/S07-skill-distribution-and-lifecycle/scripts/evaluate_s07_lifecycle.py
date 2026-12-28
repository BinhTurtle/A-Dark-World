#!/usr/bin/env python3
"""
S07 Skill Lifecycle & Full Regression Evaluation Suite.
Verifies:
1. All skills have owner, SemVer version, lifecycle status, review/sunset policy, and matching CHANGELOG.md.
2. .github/CODEOWNERS and .github/pull_request_template.md enforce skill review gates.
3. adarkworld-unity-test-gen v1.1.0 per-topic S05 guard prevents premature unlock vs deprecated v1.0.0 flag.
4. Existing S05 runtime checks and S06 feedback-loop regression suite still pass cleanly.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

S07_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]

SKILLS_DIR = REPO_ROOT / ".agents/skills"
EXPECTED_SKILLS = [
    "unity-webgl-code-review",
    "adarkworld-spec-interview",
    "adarkworld-unity-test-gen",
]

FEAT01_SPEC = REPO_ROOT / "Agentic/01-prompting/P01-instruction-context-design/outputs/FEAT-01.json"
PLAN_SCRIPT = SKILLS_DIR / "adarkworld-unity-test-gen/scripts/plan_test_targets.py"
VALIDATE_SCRIPT = SKILLS_DIR / "adarkworld-unity-test-gen/scripts/validate_generated_tests.py"
S05_TEST = REPO_ROOT / "Agentic/02-skill/S05-skill-runtime-tools-permissions/scripts/test_s05_runtime.py"
S06_TEST = REPO_ROOT / "Agentic/02-skill/S06-skill-instructions-workflows-loops/scripts/run_s06_feedback_loop.py"
S06_OUT = REPO_ROOT / "Agentic/02-skill/S06-skill-instructions-workflows-loops/outputs/feat01"


def run_py(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=str(REPO_ROOT),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=30,
    )


def main() -> int:
    results: list[tuple[str, bool, str]] = []

    def record(name: str, cond: bool, detail: str) -> None:
        results.append((name, cond, detail))
        tag = "PASS" if cond else "FAIL"
        print(f"[{tag}] {name}: {detail}")

    # 1. Governance files
    codeowners = REPO_ROOT / ".github/CODEOWNERS"
    pr_tpl = REPO_ROOT / ".github/pull_request_template.md"
    co_ok = codeowners.exists() and "/.agents/skills/" in codeowners.read_text(encoding="utf-8")
    tpl_ok = pr_tpl.exists() and "CHANGELOG" in pr_tpl.read_text(encoding="utf-8")
    record("governance:codeowners", co_ok, f"exists={codeowners.exists()}")
    record("governance:pr-template", tpl_ok, f"exists={pr_tpl.exists()}")

    # 2. Per-skill lifecycle metadata + CHANGELOG.md
    for skill_name in EXPECTED_SKILLS:
        sdir = SKILLS_DIR / skill_name
        skill_md = sdir / "SKILL.md"
        changelog = sdir / "CHANGELOG.md"
        text = skill_md.read_text(encoding="utf-8") if skill_md.exists() else ""
        ver_match = re.search(r"^\s*version:\s*(\d+\.\d+\.\d+)\s*$", text, flags=re.MULTILINE)
        has_owner = bool(re.search(r"^\s*owner:\s*\S+", text, flags=re.MULTILINE))
        has_status = bool(re.search(r"^\s*status:\s*active\s*$", text, flags=re.MULTILINE))
        has_sunset = "sunset_policy:" in text and "review_after:" in text
        ver = ver_match.group(1) if ver_match else "missing"
        cl_text = changelog.read_text(encoding="utf-8") if changelog.exists() else ""
        cl_has_ver = f"[{ver}]" in cl_text
        record(
            f"lifecycle:{skill_name}",
            has_owner and ver_match is not None and has_status and has_sunset and cl_has_ver,
            f"owner={has_owner}, version={ver}, status_active={has_status}, sunset_policy={has_sunset}, changelog_matches={cl_has_ver}",
        )

    # 3. Option B verification: Partial S05 decision (1 topic resolved out of 6)
    tmp_dir = S07_DIR / ".tmp_eval_s07"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)
    try:
        partial_dec = tmp_dir / "FEAT-01-decisions.json"
        partial_dec.write_text(
            json.dumps(
                {
                    "feature_id": "FEAT-01",
                    "decisions": [
                        {
                            "field_or_topic": "Trạng thái Dying và 4 trạng thái đống lửa",
                            "approved_decision": "Gộp Dying là trạng thái khởi đầu của Flickering (1-30); enum có 4 mức: Dead, Flickering, Burning, Roaring.",
                            "recorded_at_utc": "2026-12-29T00:00:00Z",
                        }
                    ],
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

        # 3a. v1.1.0 planner unlocks AC-01 ONLY, keeps AC-02, AC-08, AC-11 guarded
        r_plan_v11 = run_py(
            PLAN_SCRIPT,
            "--spec", str(FEAT01_SPEC),
            "--decisions", str(partial_dec),
            "--repo-root", str(REPO_ROOT),
        )
        plan_v11_ok = (
            r_plan_v11.returncode == 0
            and "NeedsIgnoreGuard=['AC-02', 'AC-08', 'AC-11']" in r_plan_v11.stdout
        )
        record("v1.1.0:per-topic-plan", plan_v11_ok, r_plan_v11.stdout.strip())

        # 3b. Deprecated v1.0.0 coarse behavior misses AC-02/08/11 and emits deprecation warning
        r_plan_leg = run_py(
            PLAN_SCRIPT,
            "--spec", str(FEAT01_SPEC),
            "--decisions", str(partial_dec),
            "--legacy-coarse-unlock",
            "--repo-root", str(REPO_ROOT),
        )
        leg_ok = (
            r_plan_leg.returncode == 0
            and "NeedsIgnoreGuard=[]" in r_plan_leg.stdout
            and "[DEPRECATION WARNING]" in r_plan_leg.stderr
        )
        record(
            "v1.0.0-deprecated:coarse-flag-warning",
            leg_ok,
            f"stdout={r_plan_leg.stdout.strip()} | stderr={r_plan_leg.stderr.strip()}",
        )

        # 3c. Validator catches missing [Ignore] on AC-02, AC-08, AC-11 when only AC-01 topic is resolved
        unguarded_play = (S06_OUT / "FEAT01PlayModeTests.cs").read_text(encoding="utf-8")
        # Strip [Ignore(...)] and Assert.Inconclusive(...) to simulate premature concrete test generation
        stripped_lines = []
        for line in unguarded_play.splitlines():
            if "[Ignore(" in line:
                continue
            if "Assert.Inconclusive(" in line:
                stripped_lines.append('            Assert.Pass("Hardcoded unconfirmed value without decision.");')
            else:
                stripped_lines.append(line)
        stripped_play = "\n".join(stripped_lines)
        tmp_play = tmp_dir / "FEAT01PlayModeTests_unguarded.cs"
        tmp_play.write_text(stripped_play + "\n", encoding="utf-8")

        r_val_v11 = run_py(
            VALIDATE_SCRIPT,
            "--spec", str(FEAT01_SPEC),
            "--editmode", str(S06_OUT / "FEAT01EditModeTests.cs"),
            "--playmode", str(tmp_play),
            "--checklist", str(S06_OUT / "FEAT01WebGLPlayTestChecklist.md"),
            "--decisions", str(partial_dec),
            "--attempt", "1",
            "--repo-root", str(REPO_ROOT),
        )
        val_v11_ok = (
            r_val_v11.returncode == 1
            and "AC-02 (PlayMode)" in r_val_v11.stdout
            and "AC-08 (PlayMode)" in r_val_v11.stdout
            and "AC-11 (PlayMode)" in r_val_v11.stdout
        )
        record(
            "v1.1.0:validator-blocks-partial-unlock",
            val_v11_ok,
            f"exit={r_val_v11.returncode}, first_line={r_val_v11.stdout.splitlines()[0] if r_val_v11.stdout else ''}",
        )

        r_val_leg = run_py(
            VALIDATE_SCRIPT,
            "--spec", str(FEAT01_SPEC),
            "--editmode", str(S06_OUT / "FEAT01EditModeTests.cs"),
            "--playmode", str(tmp_play),
            "--checklist", str(S06_OUT / "FEAT01WebGLPlayTestChecklist.md"),
            "--decisions", str(partial_dec),
            "--legacy-coarse-unlock",
            "--attempt", "1",
            "--repo-root", str(REPO_ROOT),
        )
        record(
            "v1.0.0-deprecated:would-leak-pass",
            r_val_leg.returncode == 0 and "[DEPRECATION WARNING]" in r_val_leg.stderr,
            f"legacy_exit={r_val_leg.returncode} (unsafe pass on partial S05 decisions)",
        )
    finally:
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir)

    # 4. Prior module regression checks (S05 & S06)
    r_s05 = run_py(S05_TEST)
    record("regression:S05-runtime-suite", r_s05.returncode == 0, f"exit={r_s05.returncode}")

    r_s06 = run_py(S06_TEST)
    record("regression:S06-feedback-loop", r_s06.returncode == 0, f"exit={r_s06.returncode}")

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    summary_payload = {
        "passed": passed,
        "total": total,
        "checks": [{"name": n, "passed": ok, "detail": d} for n, ok, d in results],
    }
    res_dir = S07_DIR / "results"
    res_dir.mkdir(parents=True, exist_ok=True)
    (res_dir / "s07-eval-summary.json").write_text(
        json.dumps(summary_payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"\nSummary: {passed}/{total} S07 lifecycle & regression checks passed.")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
