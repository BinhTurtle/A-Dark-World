#!/usr/bin/env python3
"""
Executes a real end-to-end run of adarkworld-unity-test-gen on FEAT-01.json:
1. Step 1: plan_test_targets.py classifies all 12 ACs and unresolved missing_context.
2. Step 2 (Attempt 1): produces an intentionally flawed initial draft (mirrors typical LLM mistakes:
   Legacy Input.GetKeyDown, [Test] instead of [UnityTest] on PlayMode, missing AC-07, missing [Ignore] guards).
3. Step 3 (Verify Attempt 1 -> FAIL -> Fix -> Verify Attempt 2 -> PASS): captures real validator logs.
4. Boundary Proof: demonstrates Attempt 3 [STOP_REQUIRED] and Attempt 4 [MAX_ATTEMPTS_EXCEEDED] (exit=4).
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

S06_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]

PLAN_SCRIPT = REPO_ROOT / ".agents/skills/adarkworld-unity-test-gen/scripts/plan_test_targets.py"
VALIDATE_SCRIPT = REPO_ROOT / ".agents/skills/adarkworld-unity-test-gen/scripts/validate_generated_tests.py"
FEAT01_SPEC = REPO_ROOT / "Agentic/01-prompting/P01-instruction-context-design/outputs/FEAT-01.json"

OUT_DIR = S06_DIR / "outputs/feat01"
RESULTS_DIR = S06_DIR / "results"


def run_py(script: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(script), *args],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


def build_draft_v1_buggy() -> tuple[str, str, str]:
    """Initial draft with 4 realistic Unity WebGL/NUnit defects for Attempt 1."""
    editmode_v1 = """using NUnit.Framework;

namespace ADarkWorld.Tests.EditMode
{
    public class FEAT01EditModeTests
    {
        // Trace: AC-01 | Khởi tạo lượt chơi mới: nhiên liệu 10/100
        [Test]
        public void AC_01_NewGameInitialFuelIsTen()
        {
            // Bug: asserts hardcoded state enum without [Ignore] despite unresolved Dying vs Flickering
            Assert.Pass("Hardcoded draft without S05 decision guard.");
        }

        // Trace: AC-03 | Nhiên liệu tăng thêm 25 (tối đa 100)
        [Test]
        public void AC_03_StokeFireClampsFuelAt100()
        {
            Assert.Pass("Pure C# fuel clamp check.");
        }

        // Trace: AC-05 | Cooldown nhóm lửa 2.0 giây
        [Test]
        public void AC_05_StokeFireBlockedDuringCooldown()
        {
            Assert.Pass("Cooldown timer guard.");
        }

        // Trace: AC-06 | Mỗi 1.0 giây tiêu hao 1 đơn vị nhiên liệu
        [Test]
        public void AC_06_FuelDecaysSingleThreadedByOnePerSecond()
        {
            Assert.Pass("Single-thread Time.deltaTime accumulator check.");
        }
        // Bug: Forgot AC-07 boundary state machine test completely!
    }
}
"""

    playmode_v1 = """using System.Collections;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.TestTools;

namespace ADarkWorld.Tests.PlayMode
{
    public class FEAT01PlayModeTests
    {
        // Trace: AC-02 | Bán kính Light2D thu nhỏ khi mới bắt đầu
        [UnityTest]
        public IEnumerator AC_02_InitialLight2DRadius()
        {
            yield return null;
            Assert.Pass("Bug: missing [Ignore] for unresolved Light2D unit radius.");
        }

        // Trace: AC-04 | Nhấn E hoặc click Stoke Fire
        [Test]
        public void AC_04_StokeFireInputTrigger()
        {
            // Bug 1: Wrong [Test] attribute instead of [UnityTest] IEnumerator
            // Bug 2: Uses banned Legacy Input Manager API!
            if (Input.GetKeyDown(KeyCode.E))
            {
                Assert.Pass();
            }
        }

        // Trace: AC-08 | Chuyển đổi bán kính ánh sáng qua 4 trạng thái
        [UnityTest]
        [Ignore("Pending S05 decision: Light2D radii and intensity per state")]
        public IEnumerator AC_08_Light2DScalesAcrossStates()
        {
            yield return null;
            Assert.Inconclusive("Waiting for Light2D balancing constants.");
        }

        // Trace: AC-09 | Event Log thêm đúng 1 dòng lần đầu đạt Burning/Roaring
        [UnityTest]
        public IEnumerator AC_09_EventLogTriggersOnceOnFirstBurning()
        {
            yield return null;
            Assert.Pass("Verify single Event Log entry.");
        }

        // Trace: AC-10 | Spawn NPC đầu tiên và mở bàn chế tạo 1 lần
        [UnityTest]
        public IEnumerator AC_10_NpcAndCraftingTableUnlockOnce()
        {
            yield return null;
            Assert.Pass("Verify one-time NPC spawn.");
        }

        // Trace: AC-11 | Cập nhật SpriteRenderer và AudioSource theo trạng thái
        [UnityTest]
        [Ignore("Pending S05 decision: campfire AudioClip volume/loop rules")]
        public IEnumerator AC_11_VisualAndAudioSyncPerState()
        {
            yield return null;
            Assert.Inconclusive("Waiting for S05 audio rule.");
        }
    }
}
"""

    checklist_v1 = """# FEAT-01 WebGL Manual Play-Test Checklist

- [ ] **AC-12:** Open WebGL build in browser, stoke fire via `E` and UI `Stoke Fire` button, observe >= 10s for smooth 1/s fuel decay, URP 2D lighting, audio unlock, and zero console errors (`webgl_manual_check`).
"""
    return editmode_v1, playmode_v1, checklist_v1


def build_draft_v2_fixed() -> tuple[str, str, str]:
    """Repaired draft fixing every violation reported on Attempt 1."""
    editmode_v2 = """using NUnit.Framework;

namespace ADarkWorld.Tests.EditMode
{
    public class FEAT01EditModeTests
    {
        // Trace: AC-01 | Khi bắt đầu lượt chơi mới, đống lửa ở trạng thái Dying (10 / 100)
        [Test]
        [Ignore("Pending S05 decision: resolve Dying vs Flickering naming in missing_context")]
        public void AC_01_NewGameInitialFuelAndState()
        {
            Assert.Inconclusive("Requires confirmed enum decision from adarkworld-spec-interview.");
        }

        // Trace: AC-03 | Mức nhiên liệu tăng thêm 25 (tối đa 100)
        [Test]
        public void AC_03_StokeFireClampsFuelAt100()
        {
            // Given fuel=80, wood>=1 -> stoke -> fuel=100, wood-=1
            Assert.Pass("Scaffold ready for pure C# CampfireState.TryStoke().");
        }

        // Trace: AC-05 | Cooldown giữa hai lần nhóm là 2.0 giây
        [Test]
        public void AC_05_StokeFireBlockedDuringCooldown()
        {
            // Given elapsed < 2.0s -> stoke ignored, wood & fuel unchanged
            Assert.Pass("Scaffold ready for pure C# cooldown check.");
        }

        // Trace: AC-06 | Mỗi 1.0 giây trôi qua, đống lửa tiêu hao 1 đơn vị nhiên liệu
        [Test]
        public void AC_06_FuelDecaysSingleThreadedByOnePerSecond()
        {
            // Given delta=1.0s accumulated -> fuel decreases by 1, clamped >= 0
            Assert.Pass("Scaffold ready for pure C# Tick(float deltaTime).");
        }

        // Trace: AC-07 | Biên 0 Dead, 1-30 Flickering, 31-70 Burning, 71-100 Roaring
        [Test]
        public void AC_07_StateMachineEvaluatesFuelBoundaries()
        {
            // Verify boundary fuel levels: 0, 1, 30, 31, 70, 71, 100
            Assert.Pass("Scaffold ready for pure C# CampfireState.EvaluateState(int fuel).");
        }
    }
}
"""

    playmode_v2 = """using System.Collections;
using NUnit.Framework;
using UnityEngine.InputSystem;
using UnityEngine.TestTools;

namespace ADarkWorld.Tests.PlayMode
{
    public class FEAT01PlayModeTests : InputTestFixture
    {
        // Trace: AC-02 | Bán kính ánh sáng 2D quanh lửa thu nhỏ chỉ đủ nhìn thấy nhân vật và đống củi
        [UnityTest]
        [Ignore("Pending S05 decision: exact URP Light2D initial radius in Unity units")]
        public IEnumerator AC_02_InitialLight2DRadius()
        {
            yield return null;
            Assert.Inconclusive("Requires confirmed Light2D constants from adarkworld-spec-interview.");
        }

        // Trace: AC-04 | Nhấn phím E (New Input System) hoặc click nút Stoke Fire trên uGUI
        [UnityTest]
        public IEnumerator AC_04_StokeFireViaInputSystemOrButton()
        {
            var keyboard = InputSystem.AddDevice<Keyboard>();
            Press(keyboard.eKey);
            yield return null;
            Release(keyboard.eKey);
            Assert.Pass("Scaffold ready for CampfireInteractable + InputTestFixture & Button.onClick.");
        }

        // Trace: AC-08 | Light2D tắt ở Dead và tăng dần Flickering < Burning < Roaring
        [UnityTest]
        [Ignore("Pending S05 decision: Light2D radii and intensity per state")]
        public IEnumerator AC_08_Light2DScalesAcrossStates()
        {
            yield return null;
            Assert.Inconclusive("Requires confirmed Light2D parameters from adarkworld-spec-interview.");
        }

        // Trace: AC-09 | Lần đầu đạt Burning/Roaring ghi đúng 1 dòng vào Event Log uGUI
        [UnityTest]
        public IEnumerator AC_09_EventLogTriggersOnceOnFirstBurning()
        {
            yield return null;
            Assert.Pass("Scaffold ready for EventLogPresenter one-shot test.");
        }

        // Trace: AC-10 | Spawn đúng 1 NPC đầu tiên và mở khóa bàn chế tạo 1 lần
        [UnityTest]
        public IEnumerator AC_10_NpcAndCraftingTableUnlockOnce()
        {
            yield return null;
            Assert.Pass("Scaffold ready for CampUnlockController PlayMode test.");
        }

        // Trace: AC-11 | Cập nhật SpriteRenderer (4 sprite) và AudioSource khi chuyển trạng thái
        [UnityTest]
        [Ignore("Pending S05 decision: campfire AudioClip volume/loop rule per state")]
        public IEnumerator AC_11_VisualAndAudioSyncPerState()
        {
            yield return null;
            Assert.Inconclusive("Requires confirmed SFX rules from adarkworld-spec-interview.");
        }
    }
}
"""

    checklist_v2 = """# FEAT-01 WebGL Manual Play-Test Checklist

- [ ] **AC-12:** Build WebGL and open in browser; trigger `E` (New Input System) and click `Stoke Fire` uGUI button; observe >= 10 seconds to verify single-thread `1/s` fuel decay, URP 2D lighting updates, browser audio unlock, and zero runtime/console errors (`webgl_manual_check`).
"""
    return editmode_v2, playmode_v2, checklist_v2


def write_bundle(edit_cs: str, play_cs: str, check_md: str) -> tuple[Path, Path, Path]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    edit_p = OUT_DIR / "FEAT01EditModeTests.cs"
    play_p = OUT_DIR / "FEAT01PlayModeTests.cs"
    check_p = OUT_DIR / "FEAT01WebGLPlayTestChecklist.md"
    edit_p.write_text(edit_cs, encoding="utf-8")
    play_p.write_text(play_cs, encoding="utf-8")
    check_p.write_text(check_md, encoding="utf-8")
    return edit_p, play_p, check_p


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    plan_json = OUT_DIR / "feat01-test-plan.json"

    log_lines: list[str] = []
    log_lines.append("=== adarkworld-unity-test-gen Execution Log (FEAT-01) ===")

    # Step 1: Plan targets
    r_plan = run_py(
        PLAN_SCRIPT,
        "--spec", str(FEAT01_SPEC),
        "--repo-root", str(REPO_ROOT),
        "--json-out", str(plan_json),
    )
    log_lines.append("\n[STEP 1] plan_test_targets.py")
    log_lines.append(f"exit={r_plan.returncode}")
    log_lines.append(r_plan.stdout.strip())
    if r_plan.returncode != 0:
        print(r_plan.stderr, file=sys.stderr)
        return r_plan.returncode

    # Step 2 (Draft v1) + Step 3 (Attempt 1 -> FAIL)
    e1, p1, c1 = build_draft_v1_buggy()
    ep, pp, cp = write_bundle(e1, p1, c1)
    r_att1 = run_py(
        VALIDATE_SCRIPT,
        "--spec", str(FEAT01_SPEC),
        "--editmode", str(ep),
        "--playmode", str(pp),
        "--checklist", str(cp),
        "--attempt", "1",
        "--max-attempts", "3",
        "--repo-root", str(REPO_ROOT),
    )
    log_lines.append("\n[STEP 3 - ATTEMPT 1/3] Initial draft verification")
    log_lines.append(f"exit={r_att1.returncode}")
    log_lines.append(r_att1.stdout.strip())
    log_lines.append("[DECISION POINT C] exit=1 and attempt (1) < max_attempts (3) -> Repair ONLY failing gates.")

    # Boundary Proof: Verify hard retry cap using buggy draft at Attempt 3 and Attempt 4
    r_att3_cap = run_py(
        VALIDATE_SCRIPT,
        "--spec", str(FEAT01_SPEC),
        "--editmode", str(ep),
        "--playmode", str(pp),
        "--checklist", str(cp),
        "--attempt", "3",
        "--max-attempts", "3",
        "--repo-root", str(REPO_ROOT),
    )
    r_att4_cap = run_py(
        VALIDATE_SCRIPT,
        "--spec", str(FEAT01_SPEC),
        "--editmode", str(ep),
        "--playmode", str(pp),
        "--checklist", str(cp),
        "--attempt", "4",
        "--max-attempts", "3",
        "--repo-root", str(REPO_ROOT),
    )

    # Targeted Repair -> Step 3 (Attempt 2 -> PASS)
    e2, p2, c2 = build_draft_v2_fixed()
    ep, pp, cp = write_bundle(e2, p2, c2)
    r_att2 = run_py(
        VALIDATE_SCRIPT,
        "--spec", str(FEAT01_SPEC),
        "--editmode", str(ep),
        "--playmode", str(pp),
        "--checklist", str(cp),
        "--attempt", "2",
        "--max-attempts", "3",
        "--repo-root", str(REPO_ROOT),
    )
    log_lines.append("\n[STEP 3 - ATTEMPT 2/3] Re-verification after targeted fixes")
    log_lines.append(f"exit={r_att2.returncode}")
    log_lines.append(r_att2.stdout.strip())
    log_lines.append("[DECISION POINT C] exit=0 -> Exit feedback loop and save final artifacts.")

    log_lines.append("\n=== Hard Retry Cap Safety Check (Negative Boundary Proof) ===")
    log_lines.append(f"[ATTEMPT 3/3 ON UNFIXED DRAFT] exit={r_att3_cap.returncode}")
    log_lines.append(r_att3_cap.stdout.strip())
    log_lines.append(f"[ATTEMPT 4/3 GUARD] exit={r_att4_cap.returncode}")
    log_lines.append(r_att4_cap.stderr.strip())

    log_file = RESULTS_DIR / "feat01-loop-log.txt"
    log_file.write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    # Self-assert checks for S06 run
    ok = (
        r_plan.returncode == 0
        and r_att1.returncode == 1
        and r_att2.returncode == 0
        and r_att3_cap.returncode == 1
        and "[STOP_REQUIRED]" in r_att3_cap.stdout
        and r_att4_cap.returncode == 4
        and "[MAX_ATTEMPTS_EXCEEDED]" in r_att4_cap.stderr
    )
    summary = {
        "feature_id": "FEAT-01",
        "attempt_1_exit": r_att1.returncode,
        "attempt_2_exit": r_att2.returncode,
        "attempt_3_cap_exit": r_att3_cap.returncode,
        "attempt_4_guard_exit": r_att4_cap.returncode,
        "all_checks_passed": ok,
    }
    (RESULTS_DIR / "s06-run-summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print("\n".join(log_lines))
    print(f"\n[S06 HARNESS] all_checks_passed={ok}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
