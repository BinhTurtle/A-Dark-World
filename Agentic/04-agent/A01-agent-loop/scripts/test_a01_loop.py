#!/usr/bin/env python3
"""
Verification suite for:
  1. adarkworld-pixel-asset-gen/scripts/validate_pixel_asset.py (Soul Knight 16px PNG checks)
  2. A01 bounded Agent Loop (all StopReasons + budgets + real spec/asset tools)
Saves execution logs into Agentic/04-agent/A01-agent-loop/results/.
"""

from __future__ import annotations

import json
import shutil
import struct
import subprocess
import sys
import zlib
from pathlib import Path
from typing import Any

A01_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = Path(__file__).resolve().parents[4]
SRC_DIR = A01_DIR / "src"
RESULTS_DIR = A01_DIR / "results"
T01_SRC = REPO_ROOT / "Agentic/03-tool-mcp/T01-tool-schemas/src"
PIXEL_VALIDATOR = REPO_ROOT / ".agents/skills/adarkworld-pixel-asset-gen/scripts/validate_pixel_asset.py"

for p in (SRC_DIR, T01_SRC):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from adarkworld_spec_tools import execute_tool_call as execute_spec_tool  # noqa: E402
from agent_loop import LoopBudgets, ModelTurnDecision, StopReason, run_agent_loop  # noqa: E402


def make_minimal_png(path: Path, width: int, height: int, *, with_alpha: bool = True) -> None:
    """Writes a minimal valid PNG using Python stdlib (no Pillow dependency)."""
    color_type = 6 if with_alpha else 2  # 6=RGBA, 2=RGB (no alpha)
    bpp = 4 if with_alpha else 3
    raw_scanlines = b"".join(b"\x00" + (b"\x00" * (width * bpp)) for _ in range(height))

    def chunk(tag: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, color_type, 0, 0, 0)
    idat = zlib.compress(raw_scanlines)
    png_bytes = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", idat) + chunk(b"IEND", b"")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png_bytes)


class ScriptedModel:
    def __init__(self, steps: list[ModelTurnDecision]) -> None:
        self._steps = steps
        self._idx = 0

    def next_step(self, observation_history: list[dict[str, Any]], goal: str) -> ModelTurnDecision:
        if self._idx < len(self._steps):
            step = self._steps[self._idx]
            self._idx += 1
            return step
        return self._steps[-1]


def main() -> int:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    tmp_art = A01_DIR / ".tmp_sprites"
    if tmp_art.exists():
        shutil.rmtree(tmp_art)
    tmp_art.mkdir(parents=True, exist_ok=True)

    checks: list[tuple[str, bool, str]] = []
    traces: dict[str, Any] = {}

    def rec(name: str, ok: bool, detail: str) -> None:
        checks.append((name, ok, detail))
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    try:
        good_png = tmp_art / "campfire_sheet_64x16.png"
        bad_png = tmp_art / "bad_sprite_30x30_noalpha.png"
        make_minimal_png(good_png, 64, 16, with_alpha=True)
        make_minimal_png(bad_png, 30, 30, with_alpha=False)

        # Tool router combining T01 spec tools + Pixel Asset validator
        def run_real_tool(tool_name: str, args: dict[str, Any]) -> dict[str, Any]:
            if tool_name == "validate_pixel_asset":
                png_path = Path(str(args["png_path"]))
                cell_size = int(args.get("cell_size", 16))
                proc = subprocess.run(
                    [
                        sys.executable,
                        str(PIXEL_VALIDATOR),
                        "--png", str(png_path),
                        "--cell-size", str(cell_size),
                        "--repo-root", str(REPO_ROOT),
                    ],
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    timeout=10,
                )
                if proc.returncode == 3:
                    return {"fatal": True, "error": proc.stderr.strip()}
                if proc.returncode != 0:
                    return {"isError": True, "message": proc.stderr.strip()}
                return {"isError": False, "message": proc.stdout.strip()}
            if tool_name == "crash_tool":
                raise RuntimeError("Simulated unhandled Unity bridge crash")
            return execute_spec_tool(tool_name, args)

        # 1. Pixel Validator direct checks
        r_good = run_real_tool("validate_pixel_asset", {"png_path": str(good_png), "cell_size": 16})
        r_bad = run_real_tool("validate_pixel_asset", {"png_path": str(bad_png), "cell_size": 16})
        r_esc = run_real_tool("validate_pixel_asset", {"png_path": r"C:\Windows\System32\evil.png", "cell_size": 16})
        rec(
            "pixel-validator:grid+alpha+boundary",
            (not r_good.get("isError")) and bool(r_bad.get("isError")) and bool(r_esc.get("fatal")),
            f"good=PASS, bad_rejected={r_bad.get('isError')}, escape_denied={r_esc.get('fatal')}",
        )

        # 2. A01 COMPLETED with self-correction (error -> fix -> complete)
        m_complete = ScriptedModel(
            [
                ModelTurnDecision(
                    "call_tool",
                    "Check campfire spec status first (mistyped ID 'campfire').",
                    "get_feature_spec_status",
                    {"feature_id": "campfire"},
                    input_tokens=120,
                    output_tokens=45,
                ),
                ModelTurnDecision(
                    "call_tool",
                    "Self-corrected to FEAT-01 after ENUM_VIOLATION.",
                    "get_feature_spec_status",
                    {"feature_id": "FEAT-01", "section": "summary"},
                    input_tokens=160,
                    output_tokens=40,
                ),
                ModelTurnDecision(
                    "call_tool",
                    "Validate 4-frame 16px Soul Knight placeholder sprite sheet.",
                    "validate_pixel_asset",
                    {"png_path": str(good_png), "cell_size": 16},
                    input_tokens=140,
                    output_tokens=35,
                ),
                ModelTurnDecision(
                    "finish",
                    "Both FEAT-01 summary and 64x16 pixel sheet verified.",
                    final_answer="FEAT-01 has 12 ACs and campfire_sheet_64x16.png passed 16px grid + alpha validation.",
                    input_tokens=130,
                    output_tokens=50,
                ),
            ]
        )
        res_complete = run_agent_loop(
            "Verify FEAT-01 and campfire sprite placeholder",
            m_complete,
            run_real_tool,
            LoopBudgets(max_turns=6, max_tokens=2000, max_seconds=10.0),
        )
        traces["completed_with_recovery"] = res_complete.to_dict()
        rec(
            "a01:completed-with-self-correction",
            res_complete.stop_reason == StopReason.COMPLETED and res_complete.turns_used == 4,
            f"stop={res_complete.stop_reason.value}, turns={res_complete.turns_used}, tokens={res_complete.tokens_used}",
        )

        # 3. StopReason: MAX_TURNS_REACHED
        m_turns = ScriptedModel(
            [
                ModelTurnDecision(
                    "call_tool",
                    "Keep polling AC readiness.",
                    "check_ac_test_readiness",
                    {"feature_id": "FEAT-01", "ac_id": f"AC-0{i}"},
                    input_tokens=80,
                    output_tokens=30,
                )
                for i in range(1, 6)
            ]
        )
        res_turns = run_agent_loop(
            "Keep checking specs without finishing",
            m_turns,
            run_real_tool,
            LoopBudgets(max_turns=3, max_tokens=5000, max_seconds=10.0),
        )
        traces["max_turns_stop"] = res_turns.to_dict()
        rec(
            "a01:stop-max-turns",
            res_turns.stop_reason == StopReason.MAX_TURNS_REACHED and res_turns.turns_used == 3,
            f"stop={res_turns.stop_reason.value}, detail={res_turns.error_detail}",
        )

        # 4. StopReason: MAX_TOKENS_EXCEEDED
        m_tokens = ScriptedModel(
            [
                ModelTurnDecision(
                    "call_tool",
                    "Large context turn 1.",
                    "get_feature_spec_status",
                    {"feature_id": "FEAT-01", "section": "summary"},
                    input_tokens=350,
                    output_tokens=100,
                ),
                ModelTurnDecision(
                    "call_tool",
                    "Turn 2 pushes total over budget=500.",
                    "get_feature_spec_status",
                    {"feature_id": "FEAT-02", "section": "summary"},
                    input_tokens=120,
                    output_tokens=80,
                ),
            ]
        )
        res_tokens = run_agent_loop(
            "Heavy context search",
            m_tokens,
            run_real_tool,
            LoopBudgets(max_turns=5, max_tokens=500, max_seconds=10.0),
        )
        traces["max_tokens_stop"] = res_tokens.to_dict()
        rec(
            "a01:stop-max-tokens",
            res_tokens.stop_reason == StopReason.MAX_TOKENS_EXCEEDED and res_tokens.tokens_used > 500,
            f"stop={res_tokens.stop_reason.value}, tokens={res_tokens.tokens_used}/500",
        )

        # 5. StopReason: TIMEOUT_EXCEEDED (using deterministic simulated clock)
        tick = {"t": 0.0}

        def fake_clock() -> float:
            val = tick["t"]
            tick["t"] += 0.6
            return val

        res_timeout = run_agent_loop(
            "Slow Unity tool execution",
            ScriptedModel(
                [
                    ModelTurnDecision(
                        "call_tool",
                        "Slow call",
                        "get_feature_spec_status",
                        {"feature_id": "FEAT-01", "section": "summary"},
                        input_tokens=50,
                        output_tokens=20,
                    )
                ]
            ),
            run_real_tool,
            LoopBudgets(max_turns=5, max_tokens=2000, max_seconds=1.0),
            clock=fake_clock,
        )
        traces["timeout_stop"] = res_timeout.to_dict()
        rec(
            "a01:stop-timeout",
            res_timeout.stop_reason == StopReason.TIMEOUT_EXCEEDED,
            f"stop={res_timeout.stop_reason.value}, detail={res_timeout.error_detail}",
        )

        # 6. StopReason: REPEATED_TOOL_LOOP
        m_stuck = ScriptedModel(
            [
                ModelTurnDecision(
                    "call_tool",
                    "Stuck repeating bad PNG without fixing.",
                    "validate_pixel_asset",
                    {"png_path": str(bad_png), "cell_size": 16},
                    input_tokens=80,
                    output_tokens=25,
                )
            ]
        )
        res_stuck = run_agent_loop(
            "Fix sprite without changing input",
            m_stuck,
            run_real_tool,
            LoopBudgets(max_turns=6, max_tokens=2000, max_seconds=10.0, max_repeated_failures=2),
        )
        traces["repeated_loop_stop"] = res_stuck.to_dict()
        rec(
            "a01:stop-repeated-loop",
            res_stuck.stop_reason == StopReason.REPEATED_TOOL_LOOP and res_stuck.turns_used == 2,
            f"stop={res_stuck.stop_reason.value}, turns={res_stuck.turns_used}",
        )

        # 7. StopReason: TOOL_FATAL_ERROR (exception surfaced visibly, never swallowed)
        m_fatal = ScriptedModel(
            [
                ModelTurnDecision(
                    "call_tool",
                    "Call crashing tool.",
                    "crash_tool",
                    {},
                    input_tokens=50,
                    output_tokens=20,
                )
            ]
        )
        res_fatal = run_agent_loop(
            "Trigger crashing tool",
            m_fatal,
            run_real_tool,
            LoopBudgets(max_turns=5, max_tokens=2000, max_seconds=10.0),
        )
        traces["fatal_error_stop"] = res_fatal.to_dict()
        rec(
            "a01:stop-fatal-error-visible",
            res_fatal.stop_reason == StopReason.TOOL_FATAL_ERROR and "RuntimeError" in (res_fatal.error_detail or ""),
            f"stop={res_fatal.stop_reason.value}, detail={res_fatal.error_detail}",
        )

        (RESULTS_DIR / "a01-stop-traces.json").write_text(
            json.dumps(traces, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
        )
        summary_lines = [
            "=== A01 Agent Loop & Pixel Asset Verification Log ===",
            *[f"[{'PASS' if ok else 'FAIL'}] {n}: {d}" for n, ok, d in checks],
            f"\nSummary: {sum(1 for _, ok, _ in checks if ok)}/{len(checks)} A01 checks passed.",
        ]
        (RESULTS_DIR / "a01-test-log.txt").write_text("\n".join(summary_lines) + "\n", encoding="utf-8")
        print(f"\nSummary: {sum(1 for _, ok, _ in checks if ok)}/{len(checks)} A01 checks passed.")
        return 0 if all(ok for _, ok, _ in checks) else 1
    finally:
        if tmp_art.exists():
            shutil.rmtree(tmp_art)


if __name__ == "__main__":
    raise SystemExit(main())
