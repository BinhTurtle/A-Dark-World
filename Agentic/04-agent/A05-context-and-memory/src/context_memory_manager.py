#!/usr/bin/env python3
"""
Context Engineering & Persistent Memory Manager (A05) for A Dark World.
Compares:
  1. NaiveContextWindow: dumps all specs & full raw tool outputs, keeps decisions in chat only.
  2. EngineeredContextManager: loads minimal slices on demand, prunes stale tool outputs
     to 1-line tombstones, and persists decisions to disk (JSON + Markdown).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


def estimate_tokens(obj: Any) -> int:
    """Deterministic token estimate (~3.8 chars/token for mixed English/Vietnamese/JSON)."""
    text = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)
    if not text:
        return 0
    return math.ceil(len(text) / 3.8)


@dataclass
class NaiveContextWindow:
    """Unoptimized window: full upfront specs, no pruning, volatile chat-only memory."""
    system_specs: list[dict[str, Any]] = field(default_factory=list)
    tool_history: list[dict[str, Any]] = field(default_factory=list)
    chat_decisions: list[str] = field(default_factory=list)

    def add_upfront_spec(self, spec: dict[str, Any]) -> None:
        self.system_specs.append(spec)

    def record_turn(self, turn: int, tool_name: str, raw_output: Any, note: str = "") -> None:
        self.tool_history.append({"turn": turn, "tool": tool_name, "output": raw_output})
        if note:
            self.chat_decisions.append(note)

    def simulate_window_truncation(self, keep_last_turns: int = 1) -> None:
        """Simulates older chat turns dropping out of context when window resets/compacts."""
        self.tool_history = self.tool_history[-keep_last_turns:]
        self.chat_decisions.clear()

    def total_tokens(self) -> int:
        return estimate_tokens(
            {
                "specs": self.system_specs,
                "history": self.tool_history,
                "chat_decisions": self.chat_decisions,
            }
        )


class EngineeredContextManager:
    """Just-in-time minimal context loader + stale tool pruner + durable disk memory."""

    def __init__(self, memory_json_path: Path, memory_md_path: Path, *, keep_recent_turns: int = 1) -> None:
        self.memory_json_path = memory_json_path
        self.memory_md_path = memory_md_path
        self.keep_recent_turns = keep_recent_turns
        self.active_slices: dict[str, Any] = {}
        self.tool_history: list[dict[str, Any]] = []
        self.memory_json_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.memory_json_path.exists():
            self._save_memory([])

    def _load_memory(self) -> list[dict[str, str]]:
        return json.loads(self.memory_json_path.read_text(encoding="utf-8")).get("decisions", [])

    def _save_memory(self, decisions: list[dict[str, str]]) -> None:
        self.memory_json_path.write_text(
            json.dumps({"project": "A Dark World", "decisions": decisions}, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        lines = [
            "# A Dark World — Durable Design Decisions Memory",
            "",
            "| Key | Confirmed Rule | Source |",
            "| :--- | :--- | :--- |",
        ]
        for d in decisions:
            lines.append(f"| `{d['key']}` | {d['rule']} | `{d['source']}` |")
        lines.append("")
        self.memory_md_path.write_text("\n".join(lines), encoding="utf-8")

    def persist_decision(self, key: str, rule: str, source: str) -> None:
        decisions = self._load_memory()
        for entry in decisions:
            if entry["key"] == key:
                entry["rule"] = rule
                entry["source"] = source
                self._save_memory(decisions)
                return
        decisions.append({"key": key, "rule": rule, "source": source})
        self._save_memory(decisions)

    def load_minimal_slice(self, slice_name: str, payload: Any) -> None:
        """Keep only the active slice needed for the current step (replaces prior slice)."""
        self.active_slices = {slice_name: payload}

    def record_turn(self, turn: int, tool_name: str, raw_output: Any, summary_tombstone: str) -> None:
        self.tool_history.append(
            {
                "turn": turn,
                "tool": tool_name,
                "output": raw_output,
                "tombstone": summary_tombstone,
            }
        )
        self._prune_stale_outputs()

    def _prune_stale_outputs(self) -> None:
        cutoff = max(0, len(self.tool_history) - self.keep_recent_turns)
        for idx in range(cutoff):
            entry = self.tool_history[idx]
            if not entry.get("pruned"):
                entry["output"] = entry["tombstone"]
                entry["pruned"] = True

    def reset_session_and_reload(self) -> list[dict[str, str]]:
        """Clears volatile chat/tool buffers cleanly and recovers decisions solely from file memory."""
        self.active_slices.clear()
        self.tool_history.clear()
        return self._load_memory()

    def total_tokens(self) -> int:
        pinned_memory = [{"key": d["key"], "rule": d["rule"]} for d in self._load_memory()]
        prompt_view = {
            "active_slice": self.active_slices,
            "tool_history": [{"turn": e["turn"], "tool": e["tool"], "output": e["output"]} for e in self.tool_history],
            "pinned_file_memory": pinned_memory,
        }
        return estimate_tokens(prompt_view)
