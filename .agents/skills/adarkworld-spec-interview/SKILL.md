---
name: adarkworld-spec-interview
description: >-
  Interviews the user step-by-step to resolve open missing_context questions inside
  A Dark World P01 feature JSON specs (outputs/FEAT-*.json) and records approved design
  decisions. Use when the user asks to answer, clarify, resolve, or interactively go
  through missing_context items, open design questions, or unfinalized balancing constants
  in FEAT-*.json spec files. Do not use for extracting Acceptance Criteria from .md specs,
  reviewing C# (.cs) scripts (use unity-webgl-code-review), triaging bug reports, or
  answering general game-design or Unity/WebGL theory questions.
metadata:
  owner: Nguyễn Khánh Bình
  version: 1.0.0
  project: A Dark World
---

# A Dark World Spec Interview

Guide the human designer through unresolved `missing_context` items in P01 `FEAT-*.json` files without forcing them to read raw JSON manually, and record their approved answers cleanly.

## Workflow Checklist

1. **Locate target spec JSON:** Find the `FEAT-*.json` file(s) under `Agentic/01-prompting/P01-instruction-context-design/outputs/` (ask if ambiguous; never invent spec paths).
2. **Extract questions deterministically:** Run [extract_questions.py](./scripts/extract_questions.py) with `--repo-root` set to the repository root to list `missing_context` items cleanly.
3. **Interview in small batches:** Present `2–4` related questions at a time in plain Vietnamese (or multiple-choice options when clear trade-offs exist), explaining *why the AI Coding Agent needs each constant*.
4. **Record approved decisions:** Summarize confirmed answers into a structured Markdown decision log (only editing files when the user approves).

## Rules

- Never guess or invent unconfirmed balancing numbers; only record numbers explicitly confirmed by the user.
- Keep `extract_questions.py` bounded to `--repo-root` and report missing files visibly.
