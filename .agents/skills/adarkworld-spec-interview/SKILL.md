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
allowed-tools: Read Bash(python:.agents/skills/adarkworld-spec-interview/scripts/extract_questions.py *) Bash(python:.agents/skills/adarkworld-spec-interview/scripts/record_decision.py *)
metadata:
  owner: Nguyễn Khánh Bình
  version: 1.1.0
  status: active
  review_after: 2027-03-01
  sunset_policy: Retire after all P01 FEAT-*.json missing_context topics are resolved and migrated into ScriptableObject design docs.
  project: A Dark World
---

# A Dark World Spec Interview

Guide the human designer through unresolved `missing_context` items in P01 `FEAT-*.json` files without forcing them to read raw JSON manually, and record their approved answers cleanly.

## Workflow Checklist

1. **Locate target spec JSON (Medium freedom):** Find the `FEAT-*.json` file(s) under `Agentic/01-prompting/P01-instruction-context-design/outputs/` (ask if ambiguous; never invent spec paths).
2. **Extract questions deterministically (Low freedom):** Run [extract_questions.py](./scripts/extract_questions.py) with `--repo-root` set to the repository root to list `missing_context` items cleanly.
3. **Interview in small batches (High freedom):** Present `2–4` related questions at a time in plain Vietnamese (or multiple-choice options when clear trade-offs exist), explaining *why the AI Coding Agent needs each constant*.
4. **Record approved decisions deterministically (Low freedom):** Once the user confirms a decision, preview first with `--dry-run` and then execute [record_decision.py](./scripts/record_decision.py) (`--spec`, `--topic`, `--decision`, `--decisions-dir`, `--repo-root`). Never freehand-edit `outputs/FEAT-*.json` or hand-craft decision JSON files.

## Runtime Permissions & Degrees of Freedom

- **Tools used:** `Read` (inspect `FEAT-*.json`), scoped `Bash` for `extract_questions.py` and `record_decision.py`. *(Note: `allowed-tools` in frontmatter is an experimental, client-dependent hint; runtime enforcement relies on host tool permissions and the script-level `--repo-root` boundary.)*
- **Denied operations:** Mutating P01 `outputs/FEAT-*.json` directly, network calls, or accessing paths outside `--repo-root`.
- **Rules:**
  - Never guess or invent unconfirmed balancing numbers; only record numbers explicitly confirmed by the user.
  - Keep both `extract_questions.py` and `record_decision.py` bounded to `--repo-root` and report validation/boundary errors visibly (`exit 2` / `exit 3`).
