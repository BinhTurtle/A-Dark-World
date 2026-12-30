#!/usr/bin/env python3
"""
Persistent Plan & Checkpoint State Engine (A02 - Planning & State).
Persists plan.json and state.json on every step transition so an agent
interrupted mid-task can resume cleanly from the exact next pending step.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

A02_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
CHECK_STATIC_BANS = REPO_ROOT / ".agents/skills/unity-webgl-code-review/scripts/check_static_bans.py"


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build_default_plan(fixture_path: Path, refactored_dir: Path) -> dict[str, Any]:
    return {
        "plan_id": "A02-REFACTOR-CAMPFIRE-01",
        "goal": (
            "Refactor CampfireBadController.cs into decoupled Unity 6 WebGL-safe files "
            "(ScriptableObject config + Pure C# state + InputSystem MonoBehaviour) and verify 0 static bans."
        ),
        "created_at_utc": utc_now(),
        "source_fixture": str(fixture_path.relative_to(A02_DIR)).replace("\\", "/"),
        "target_dir": str(refactored_dir.relative_to(A02_DIR)).replace("\\", "/"),
        "steps": [
            {
                "step_id": "step-01-scan-legacy",
                "title": "Scan legacy script for hardcoded constants & banned APIs",
                "outputs": [],
            },
            {
                "step_id": "step-02-generate-so-and-pure-state",
                "title": "Extract CampfireConfigSO.cs (ScriptableObject) and CampfireFuelState.cs (Pure C#)",
                "outputs": ["CampfireConfigSO.cs", "CampfireFuelState.cs"],
            },
            {
                "step_id": "step-03-refactor-controller",
                "title": "Create decoupled CampfireController.cs using InputSystem & injected config",
                "outputs": ["CampfireController.cs"],
            },
            {
                "step_id": "step-04-verify-static-bans",
                "title": "Run check_static_bans.py on all refactored C# files",
                "outputs": [],
            },
        ],
    }


class PlannedAgentRunner:
    """Executes a multi-step plan with durable JSON checkpoints and idempotent resume."""

    def __init__(
        self,
        plan_path: Path,
        state_path: Path,
        fixture_path: Path,
        refactored_dir: Path,
    ) -> None:
        self.plan_path = plan_path
        self.state_path = state_path
        self.fixture_path = fixture_path
        self.refactored_dir = refactored_dir

    def initialize_if_needed(self) -> tuple[dict[str, Any], dict[str, Any]]:
        if not self.plan_path.exists():
            self.plan_path.parent.mkdir(parents=True, exist_ok=True)
            plan = build_default_plan(self.fixture_path, self.refactored_dir)
            self.plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        else:
            plan = json.loads(self.plan_path.read_text(encoding="utf-8"))

        if not self.state_path.exists():
            self.state_path.parent.mkdir(parents=True, exist_ok=True)
            state: dict[str, Any] = {
                "plan_id": plan["plan_id"],
                "status": "pending",
                "current_step_index": 0,
                "completed_steps": [],
                "artifact_hashes": {},
                "step_results": {},
                "run_history": [],
                "last_checkpoint_utc": utc_now(),
            }
            self.save_state(state)
        else:
            state = json.loads(self.state_path.read_text(encoding="utf-8"))
        return plan, state

    def save_state(self, state: dict[str, Any]) -> None:
        state["last_checkpoint_utc"] = utc_now()
        self.state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    def _verify_step_artifacts(self, step: dict[str, Any], state: dict[str, Any]) -> bool:
        """Verifies previously recorded artifacts still exist and match recorded SHA-256."""
        hashes = state.get("artifact_hashes", {})
        for fname in step.get("outputs", []):
            fpath = self.refactored_dir / fname
            if not fpath.exists() or sha256_file(fpath) != hashes.get(fname):
                return False
        return True

    def _execute_step(self, step_id: str, state: dict[str, Any]) -> dict[str, Any]:
        self.refactored_dir.mkdir(parents=True, exist_ok=True)

        if step_id == "step-01-scan-legacy":
            text = self.fixture_path.read_text(encoding="utf-8")
            fuel_m = re.search(r"fuel\s*=\s*(\d+)", text)
            max_m = re.search(r"maxFuel\s*=\s*(\d+)", text)
            res_m = re.search(r'Resources\.Load<Sprite>\("([^"]+)"\)', text)
            has_legacy_input = "Input.GetKeyDown" in text
            return {
                "initial_fuel": int(fuel_m.group(1)) if fuel_m else 10,
                "max_fuel": int(max_m.group(1)) if max_m else 100,
                "hardcoded_sprite_path": res_m.group(1) if res_m else "",
                "has_legacy_input": has_legacy_input,
            }

        if step_id == "step-02-generate-so-and-pure-state":
            scan = state["step_results"]["step-01-scan-legacy"]
            init_fuel = scan["initial_fuel"]
            max_fuel = scan["max_fuel"]

            so_cs = f"""using UnityEngine;

namespace ADarkWorld.Campfire
{{
    [CreateAssetMenu(fileName = "CampfireConfig", menuName = "A Dark World/Campfire Config")]
    public class CampfireConfigSO : ScriptableObject
    {{
        [Header("Balancing (Injected, no magic numbers in code)")]
        public int initialFuel = {init_fuel};
        public int maxFuel = {max_fuel};
        public int stokeGain = 25;
        public float stokeCooldownSeconds = 2.0f;

        [Header("Replaceable Pixel Assets (CTX-04)")]
        public Sprite burningSprite;
    }}
}}
"""
            state_cs = """namespace ADarkWorld.Campfire
{
    /// <summary>Pure C# fuel state testable in Unity EditMode without MonoBehaviour.</summary>
    public class CampfireFuelState
    {
        public int Fuel { get; private set; }
        private readonly int _maxFuel;
        private readonly int _stokeGain;

        public CampfireFuelState(int initialFuel, int maxFuel, int stokeGain)
        {
            _maxFuel = maxFuel;
            _stokeGain = stokeGain;
            Fuel = initialFuel < 0 ? 0 : (initialFuel > maxFuel ? maxFuel : initialFuel);
        }

        public bool TryStoke(ref int woodCount)
        {
            if (woodCount <= 0 || Fuel >= _maxFuel)
            {
                return false;
            }
            woodCount--;
            int next = Fuel + _stokeGain;
            Fuel = next > _maxFuel ? _maxFuel : next;
            return true;
        }
    }
}
"""
            so_path = self.refactored_dir / "CampfireConfigSO.cs"
            pure_path = self.refactored_dir / "CampfireFuelState.cs"
            so_path.write_text(so_cs, encoding="utf-8")
            pure_path.write_text(state_cs, encoding="utf-8")
            state["artifact_hashes"]["CampfireConfigSO.cs"] = sha256_file(so_path)
            state["artifact_hashes"]["CampfireFuelState.cs"] = sha256_file(pure_path)
            return {"files_created": ["CampfireConfigSO.cs", "CampfireFuelState.cs"]}

        if step_id == "step-03-refactor-controller":
            ctrl_cs = """using UnityEngine;
using UnityEngine.InputSystem;

namespace ADarkWorld.Campfire
{
    public class CampfireController : MonoBehaviour
    {
        [SerializeField] private CampfireConfigSO config;
        [SerializeField] private SpriteRenderer fireRenderer;
        [SerializeField] private InputActionReference stokeAction;
        [SerializeField] private int woodCount = 3;

        private CampfireFuelState _state;

        private void Awake()
        {
            _state = new CampfireFuelState(config.initialFuel, config.maxFuel, config.stokeGain);
        }

        private void OnEnable()
        {
            if (stokeAction != null)
            {
                stokeAction.action.performed += OnStokePerformed;
                stokeAction.action.Enable();
            }
        }

        private void OnDisable()
        {
            if (stokeAction != null)
            {
                stokeAction.action.performed -= OnStokePerformed;
            }
        }

        private void OnStokePerformed(InputAction.CallbackContext ctx)
        {
            if (_state.TryStoke(ref woodCount) && fireRenderer != null && config.burningSprite != null)
            {
                fireRenderer.sprite = config.burningSprite;
            }
        }
    }
}
"""
            ctrl_path = self.refactored_dir / "CampfireController.cs"
            ctrl_path.write_text(ctrl_cs, encoding="utf-8")
            state["artifact_hashes"]["CampfireController.cs"] = sha256_file(ctrl_path)
            return {"files_created": ["CampfireController.cs"]}

        if step_id == "step-04-verify-static-bans":
            proc = subprocess.run(
                [
                    sys.executable,
                    str(CHECK_STATIC_BANS),
                    str(self.refactored_dir),
                    "--repo-root",
                    str(REPO_ROOT),
                ],
                stdin=subprocess.DEVNULL,
                capture_output=True,
                text=True,
                encoding="utf-8",
                timeout=15,
            )
            return {
                "exit_code": proc.returncode,
                "stdout": proc.stdout.strip(),
                "clean": proc.returncode == 0,
            }

        raise ValueError(f"Unknown plan step: {step_id}")

    def run(self, *, stop_after_steps: int | None = None, run_label: str = "run") -> dict[str, Any]:
        plan, state = self.initialize_if_needed()
        steps = plan["steps"]
        executed_now: list[str] = []
        skipped_from_checkpoint: list[str] = []

        state["status"] = "running"
        self.save_state(state)

        steps_this_session = 0
        for idx, step in enumerate(steps):
            sid = step["step_id"]
            if sid in state["completed_steps"] and self._verify_step_artifacts(step, state):
                skipped_from_checkpoint.append(sid)
                continue

            if stop_after_steps is not None and steps_this_session >= stop_after_steps:
                state["status"] = "interrupted_checkpoint"
                state["current_step_index"] = idx
                state["run_history"].append(
                    {
                        "label": run_label,
                        "outcome": "interrupted_checkpoint",
                        "skipped_from_checkpoint": skipped_from_checkpoint,
                        "executed_this_run": executed_now,
                        "next_pending_step": sid,
                        "timestamp_utc": utc_now(),
                    }
                )
                self.save_state(state)
                return {
                    "status": "interrupted_checkpoint",
                    "next_pending_step": sid,
                    "skipped_from_checkpoint": skipped_from_checkpoint,
                    "executed_this_run": executed_now,
                }

            step_res = self._execute_step(sid, state)
            state["step_results"][sid] = step_res
            if sid not in state["completed_steps"]:
                state["completed_steps"].append(sid)
            state["current_step_index"] = idx + 1
            executed_now.append(sid)
            steps_this_session += 1
            self.save_state(state)

        state["status"] = "completed"
        state["run_history"].append(
            {
                "label": run_label,
                "outcome": "completed",
                "skipped_from_checkpoint": skipped_from_checkpoint,
                "executed_this_run": executed_now,
                "next_pending_step": None,
                "timestamp_utc": utc_now(),
            }
        )
        self.save_state(state)
        return {
            "status": "completed",
            "next_pending_step": None,
            "skipped_from_checkpoint": skipped_from_checkpoint,
            "executed_this_run": executed_now,
        }
