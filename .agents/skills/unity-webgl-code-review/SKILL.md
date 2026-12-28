---
name: unity-webgl-code-review
description: >-
  Reviews Unity 6 C# (.cs) scripts for A Dark World against WebGL compatibility,
  New Input System usage, URP 2D conventions, and replaceable ScriptableObject asset decoupling.
  Use when the user asks to review, audit, or check Unity C# code, scripts, or PR diffs
  before WebGL build. Do not use for writing new gameplay features, generating assets,
  or triaging player bug reports.
metadata:
  owner: Nguyễn Khánh Bình
  version: 1.0.0
  project: A Dark World
---

# Unity WebGL Code Review

Audit Unity C# (`.cs`) scripts for **A Dark World** (Unity `6000.7.1f1`, URP 2D, `com.unity.inputsystem`, uGUI, WebGL on GitHub Pages) and return a structured, line-cited review report.

## Workflow Checklist

Copy and execute these steps in order:

1. **Locate target `.cs` files:** Identify the file paths provided by the user. If no target file or folder is specified, ask the user before proceeding—never guess file paths.
2. **Run deterministic static scan:** Execute [check_static_bans.py](./scripts/check_static_bans.py) with `--repo-root` set to the repository root on the target path to detect banned WebGL/Legacy APIs (`System.IO.File`, `Thread.Sleep`, `UnityEngine.Input`, hardcoded `Resources.Load`).
3. **Read target code and reference rules:** Read only the relevant lines of each target `.cs` file and consult [webgl-and-unity6-checklist.md](./references/webgl-and-unity6-checklist.md) for semantic checks (asset decoupling via `ScriptableObject`, single-threaded timers, separation of pure C# logic from `MonoBehaviour`).
4. **Render the review report:** Format findings strictly following [review-report-template.md](./assets/review-report-template.md).

## Rules

- Cite exact `file:line` for every finding; never report an issue without verifying the line in the file.
- Do not modify `.cs` source files during review unless the user explicitly asks to apply fixes afterwards.
- Keep static scan retries to at most 2 attempts if arguments need fixing; report script errors visibly instead of fabricating findings.
- Mark any unverified runtime behavior (e.g., browser audio autoplay or IndexedDB behavior) as requiring `webgl_manual_check`.
