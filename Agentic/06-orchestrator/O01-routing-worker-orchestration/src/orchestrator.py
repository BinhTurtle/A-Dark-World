#!/usr/bin/env python3
"""
O01 Routing & Worker Orchestration for A Dark World.
Stage 1: SimpleIncidentRouter (single-target deterministic routing tried FIRST).
Stage 2: BoundedOrchestrator (hard cap MAX_WORKERS=3) for multi-system incidents
spanning Unity C# code, Soul Knight pixel assets, and FEAT-* WebGL specs.
"""

from __future__ import annotations

import json
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[4]
REVIEW_SCRIPTS = REPO_ROOT / ".agents/skills/unity-webgl-code-review/scripts"
PIXEL_SCRIPTS = REPO_ROOT / ".agents/skills/adarkworld-pixel-asset-gen/scripts"
SPECS_DIR = REPO_ROOT / "Agentic/01-prompting/P01-instruction-context-design/outputs"

for p in (REVIEW_SCRIPTS, PIXEL_SCRIPTS):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))

from check_static_bans import scan_file  # noqa: E402
from validate_pixel_asset import inspect_png  # noqa: E402

HARD_MAX_WORKERS = 3


class WorkerLimitExceededError(ValueError):
    """Raised when a fan-out plan tries to spawn more than HARD_MAX_WORKERS workers."""


@dataclass
class WorkerResult:
    worker_name: str
    subsystem: str
    status: str
    findings: list[str]


def simple_route_incident(incident_text: str) -> str:
    """
    Baseline Stage 1 router: picks ONE worker by keyword priority.
    Works great for single-system tickets, misses multi-system root causes.
    """
    low = incident_text.lower()
    if any(k in low for k in ("thread.sleep", "input.getkey", "system.io", ".cs")):
        return "unity_code_worker"
    if any(k in low for k in ("sprite", "png", "alpha", "pixel", "soul knight")):
        return "pixel_asset_worker"
    if any(k in low for k in ("feat-", "missing_context", "webgl", "indexeddb")):
        return "spec_constraint_worker"
    return "unity_code_worker"


def run_worker(worker_name: str, payload: dict[str, Any]) -> WorkerResult:
    if worker_name == "unity_code_worker":
        cs_path = Path(str(payload["cs_path"]))
        violations = scan_file(cs_path)
        return WorkerResult(
            worker_name=worker_name,
            subsystem="unity_csharp",
            status="issues_found" if violations else "clean",
            findings=violations or ["0 static ban violations."],
        )

    if worker_name == "pixel_asset_worker":
        png_path = Path(str(payload["png_path"]))
        cell_size = int(payload.get("cell_size", 16))
        info = inspect_png(png_path)
        w, h = info["width"], info["height"]
        issues: list[str] = []
        if w % cell_size != 0 or h % cell_size != 0:
            issues.append(f"Dimensions {w}x{h} not divisible by cell_size={cell_size}.")
        if not info["has_alpha"]:
            issues.append(f"Missing alpha transparency (color_type={info['color_type']}).")
        return WorkerResult(
            worker_name=worker_name,
            subsystem="pixel_assets",
            status="issues_found" if issues else "clean",
            findings=issues or [f"Valid {w}x{h} pixel asset."],
        )

    if worker_name == "spec_constraint_worker":
        fid = str(payload.get("feature_id", "FEAT-05"))
        spec_data = json.loads((SPECS_DIR / f"{fid}.json").read_text(encoding="utf-8"))
        rules = [
            f"{c['constraint_id']}: {c['rule']}"
            for c in spec_data.get("inherited_constraints", [])
            if c.get("constraint_id") in ("CTX-01", "CTX-02", "CTX-04")
        ]
        return WorkerResult(
            worker_name=worker_name,
            subsystem="feature_spec",
            status="checked",
            findings=rules,
        )

    raise ValueError(f"Unknown worker: {worker_name}")


class BoundedOrchestrator:
    """Decomposes multi-system incidents across at most HARD_MAX_WORKERS=3 workers."""

    def __init__(self, max_workers: int = HARD_MAX_WORKERS) -> None:
        if max_workers < 1 or max_workers > HARD_MAX_WORKERS:
            raise WorkerLimitExceededError(f"max_workers must be in 1..{HARD_MAX_WORKERS}, got {max_workers}.")
        self.max_workers = max_workers

    def plan_workers(self, incident_text: str) -> list[str]:
        low = incident_text.lower()
        selected: list[str] = []
        if any(k in low for k in ("thread.sleep", "input.getkey", "system.io", ".cs", "script")):
            selected.append("unity_code_worker")
        if any(k in low for k in ("sprite", "png", "alpha", "pixel", "30x30")):
            selected.append("pixel_asset_worker")
        if any(k in low for k in ("feat-", "indexeddb", "webgl", "ctx-02", "save")):
            selected.append("spec_constraint_worker")
        return selected or ["unity_code_worker"]

    def orchestrate(self, incident_text: str, payloads: dict[str, dict[str, Any]], *, override_workers: list[str] | None = None) -> dict[str, Any]:
        workers = override_workers if override_workers is not None else self.plan_workers(incident_text)
        if len(workers) > self.max_workers:
            raise WorkerLimitExceededError(
                f"[DENIED] Requested {len(workers)} workers exceeds hard cap MAX_WORKERS={self.max_workers}: {workers}"
            )

        worker_results = [run_worker(w, payloads.get(w, {})) for w in workers]
        return {
            "incident": incident_text,
            "workers_dispatched": workers,
            "worker_count": len(worker_results),
            "hard_cap": self.max_workers,
            "subsystems_covered": [r.subsystem for r in worker_results],
            "worker_outputs": [asdict(r) for r in worker_results],
            "synthesized_summary": (
                f"Triaged across {len(worker_results)}/{self.max_workers} subsystems: "
                + "; ".join(f"{r.subsystem}={r.status}({len(r.findings)})" for r in worker_results)
            ),
        }
