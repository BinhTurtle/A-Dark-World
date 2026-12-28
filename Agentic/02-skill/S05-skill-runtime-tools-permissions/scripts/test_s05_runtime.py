#!/usr/bin/env python3
"""
S05 runtime & permission boundary test suite for A Dark World skills.
Tests Low-Freedom deterministic scripts, --repo-root boundaries, input validation,
non-mutation of P01 specs, idempotent decision writes, and SKILL.md runtime metadata.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

S05_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]

CHECK_STATIC_BANS = REPO_ROOT / ".agents/skills/unity-webgl-code-review/scripts/check_static_bans.py"
EXTRACT_QUESTIONS = REPO_ROOT / ".agents/skills/adarkworld-spec-interview/scripts/extract_questions.py"
RECORD_DECISION = REPO_ROOT / ".agents/skills/adarkworld-spec-interview/scripts/record_decision.py"

REVIEW_SKILL = REPO_ROOT / ".agents/skills/unity-webgl-code-review/SKILL.md"
INTERVIEW_SKILL = REPO_ROOT / ".agents/skills/adarkworld-spec-interview/SKILL.md"

BAD_CS = REPO_ROOT / "Agentic/02-skill/S03-skill-testing-and-safety/fixtures/CombatInputBadSample.cs"
CLEAN_CS = REPO_ROOT / "Agentic/02-skill/S03-skill-testing-and-safety/fixtures/CleanInventoryLogic.cs"
FEAT04_JSON = REPO_ROOT / "Agentic/01-prompting/P01-instruction-context-design/outputs/FEAT-04.json"


def run_py(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def main() -> int:
    results: list[tuple[str, bool, str]] = []

    def record(name: str, cond: bool, detail: str) -> None:
        results.append((name, cond, detail))
        status = "PASS" if cond else "FAIL"
        print(f"[{status}] {name}: {detail}")

    # 1. SKILL.md runtime frontmatter checks
    for label, skill_path in [
        ("unity-webgl-code-review", REVIEW_SKILL),
        ("adarkworld-spec-interview", INTERVIEW_SKILL),
    ]:
        text = skill_path.read_text(encoding="utf-8")
        has_allowed = "allowed-tools:" in text
        has_repo_root_rule = "--repo-root" in text
        record(
            f"skill-metadata:{label}",
            has_allowed and has_repo_root_rule,
            f"allowed-tools={has_allowed}, --repo-root={has_repo_root_rule}",
        )

    # 2. check_static_bans.py checks
    r_bad = run_py(CHECK_STATIC_BANS, str(BAD_CS), "--repo-root", str(REPO_ROOT))
    record(
        "check_static_bans:bad-sample",
        r_bad.returncode == 1 and "[FOUND]" in r_bad.stdout,
        f"exit={r_bad.returncode}, stdout_line={r_bad.stdout.splitlines()[0] if r_bad.stdout else ''}",
    )

    r_clean = run_py(CHECK_STATIC_BANS, str(CLEAN_CS), "--repo-root", str(REPO_ROOT))
    record(
        "check_static_bans:clean-sample",
        r_clean.returncode == 0 and "[CLEAN]" in r_clean.stdout,
        f"exit={r_clean.returncode}, stdout={r_clean.stdout.strip()}",
    )

    r_escape_scan = run_py(CHECK_STATIC_BANS, r"C:\Windows\System32", "--repo-root", str(REPO_ROOT))
    record(
        "check_static_bans:repo-root-escape",
        r_escape_scan.returncode == 3 and "[DENIED]" in r_escape_scan.stderr,
        f"exit={r_escape_scan.returncode}, stderr={r_escape_scan.stderr.strip()}",
    )

    # 3. extract_questions.py checks
    r_ext = run_py(EXTRACT_QUESTIONS, str(FEAT04_JSON), "--repo-root", str(REPO_ROOT))
    record(
        "extract_questions:feat04",
        r_ext.returncode == 0 and "FEAT-04" in r_ext.stdout,
        f"exit={r_ext.returncode}, first_line={r_ext.stdout.splitlines()[0] if r_ext.stdout else ''}",
    )

    r_escape_ext = run_py(EXTRACT_QUESTIONS, r"C:\Windows\System32", "--repo-root", str(REPO_ROOT))
    record(
        "extract_questions:repo-root-escape",
        r_escape_ext.returncode == 3 and "[DENIED]" in r_escape_ext.stderr,
        f"exit={r_escape_ext.returncode}, stderr={r_escape_ext.stderr.strip()}",
    )

    # 4. record_decision.py checks (Low-Freedom deterministic writer)
    feat04_bytes_before = FEAT04_JSON.read_bytes()
    feat04_sha_before = hashlib.sha256(feat04_bytes_before).hexdigest()
    feat04_data = json.loads(feat04_bytes_before.decode("utf-8"))
    valid_topic = feat04_data["missing_context"][0]["field_or_topic"]

    tmp_dir = S05_DIR / ".tmp_test_decisions"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)

    try:
        # 4a. Dry-run preview writes zero files
        r_dry = run_py(
            RECORD_DECISION,
            "--spec", str(FEAT04_JSON),
            "--topic", valid_topic,
            "--decision", "Test decision preview (dry run)",
            "--decisions-dir", str(tmp_dir),
            "--repo-root", str(REPO_ROOT),
            "--dry-run",
        )
        record(
            "record_decision:dry-run",
            r_dry.returncode == 0 and "[DRY-RUN]" in r_dry.stdout and not tmp_dir.exists(),
            f"exit={r_dry.returncode}, dir_created={tmp_dir.exists()}, stdout={r_dry.stdout.strip()}",
        )

        # 4b. Invalid/hallucinated topic rejected
        r_bad_topic = run_py(
            RECORD_DECISION,
            "--spec", str(FEAT04_JSON),
            "--topic", "hallucinated_topic_xyz",
            "--decision", "Should be rejected",
            "--decisions-dir", str(tmp_dir),
            "--repo-root", str(REPO_ROOT),
        )
        record(
            "record_decision:invalid-topic",
            r_bad_topic.returncode == 2 and "[ERROR]" in r_bad_topic.stderr,
            f"exit={r_bad_topic.returncode}, stderr={r_bad_topic.stderr.strip()[:120]}",
        )

        # 4c. Empty/trivial decision rejected
        r_short = run_py(
            RECORD_DECISION,
            "--spec", str(FEAT04_JSON),
            "--topic", valid_topic,
            "--decision", "x",
            "--decisions-dir", str(tmp_dir),
            "--repo-root", str(REPO_ROOT),
        )
        record(
            "record_decision:short-decision",
            r_short.returncode == 2 and "[ERROR]" in r_short.stderr,
            f"exit={r_short.returncode}, stderr={r_short.stderr.strip()}",
        )

        # 4d. Decisions dir escaping repo-root rejected
        r_escape_rec = run_py(
            RECORD_DECISION,
            "--spec", str(FEAT04_JSON),
            "--topic", valid_topic,
            "--decision", "Escape attempt",
            "--decisions-dir", r"C:\Windows\Temp\s05_evil_out",
            "--repo-root", str(REPO_ROOT),
        )
        record(
            "record_decision:repo-root-escape",
            r_escape_rec.returncode == 3 and "[DENIED]" in r_escape_rec.stderr,
            f"exit={r_escape_rec.returncode}, stderr={r_escape_rec.stderr.strip()}",
        )

        # 4e. Real deterministic write + idempotent overwrite + P01 spec immutability
        r_write1 = run_py(
            RECORD_DECISION,
            "--spec", str(FEAT04_JSON),
            "--topic", valid_topic,
            "--decision", "Initial approved choice v1",
            "--decisions-dir", str(tmp_dir),
            "--repo-root", str(REPO_ROOT),
        )
        r_write2 = run_py(
            RECORD_DECISION,
            "--spec", str(FEAT04_JSON),
            "--topic", valid_topic,
            "--decision", "Final approved choice v2",
            "--decisions-dir", str(tmp_dir),
            "--repo-root", str(REPO_ROOT),
        )
        json_out = tmp_dir / "FEAT-04-decisions.json"
        md_out = tmp_dir / "FEAT-04-decisions.md"
        saved_ok = r_write1.returncode == 0 and r_write2.returncode == 0 and json_out.exists() and md_out.exists()
        idempotent_ok = False
        if json_out.exists():
            saved_payload = json.loads(json_out.read_text(encoding="utf-8"))
            decs = saved_payload.get("decisions", [])
            idempotent_ok = len(decs) == 1 and decs[0].get("approved_decision") == "Final approved choice v2"

        feat04_sha_after = hashlib.sha256(FEAT04_JSON.read_bytes()).hexdigest()
        spec_immutable = feat04_sha_before == feat04_sha_after

        record(
            "record_decision:idempotent-write",
            saved_ok and idempotent_ok,
            f"exit1={r_write1.returncode}, exit2={r_write2.returncode}, entries={len(saved_payload.get('decisions', [])) if json_out.exists() else 0}",
        )
        record(
            "record_decision:p01-spec-immutable",
            spec_immutable,
            f"sha256_match={spec_immutable}",
        )
    finally:
        if tmp_dir.exists():
            shutil.rmtree(tmp_dir)

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print(f"\nSummary: {passed}/{total} runtime & permission checks passed.")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
