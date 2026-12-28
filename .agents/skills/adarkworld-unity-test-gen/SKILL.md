---
name: adarkworld-unity-test-gen
description: >-
  Generates Unity Test Framework (NUnit EditMode and UnityTest PlayMode) C# test skeletons
  and WebGL manual play-test checklists from A Dark World P01 FEAT-*.json specs, running a
  bounded verification-and-fix loop (max 3 attempts). Use when the user asks to generate,
  scaffold, or refine Unity unit tests, PlayMode play-tests, or test cases from FEAT-*.json
  feature specs. Do not use for reviewing existing gameplay C# scripts (use
  unity-webgl-code-review), interviewing missing_context decisions (use
  adarkworld-spec-interview), triaging bug reports, or implementing production gameplay code.
allowed-tools: Read Write(Agentic/02-skill/S06-skill-instructions-workflows-loops/outputs/*) Bash(python:.agents/skills/adarkworld-unity-test-gen/scripts/plan_test_targets.py *) Bash(python:.agents/skills/adarkworld-unity-test-gen/scripts/validate_generated_tests.py *)
metadata:
  owner: Nguyễn Khánh Bình
  version: 1.0.0
  project: A Dark World
---

# A Dark World Unity Test Generator

Convert confirmed **A Dark World** feature specs (`FEAT-*.json` from P01 + optional S05 decisions) into Unity `6000.7.1f1` WebGL-safe test artifacts using deterministic routing, strict acceptance-criteria traceability, and a hard-capped verify/fix feedback loop.

## Ordered Workflow & Decision Points

Execute steps **1 → 4** in order. Never skip verification or exceed **3 repair attempts**.

### Step 1 — Inspect Spec & Plan Test Targets (`Low freedom`)
Run [plan_test_targets.py](./scripts/plan_test_targets.py) on the target spec:
```text
python .agents/skills/adarkworld-unity-test-gen/scripts/plan_test_targets.py --spec <FEAT-XX.json> [--decisions <FEAT-XX-decisions.json>] --repo-root <repo-root>
```
- **Decision Point A (Unresolved `missing_context`):**
  - If an `AC` references unresolved `missing_context` and no confirmed S05 decision covers it → you **MUST** keep the test non-asserting on unconfirmed constants via `[Ignore("Pending S05 decision: <topic>")]` or `Assert.Inconclusive(...)`. **Never invent balancing numbers.**
  - If S05 decisions resolve the constants → generate full assertions tagged with `[Category("SpecConfirmed")]`.
- **Decision Point B (Route by `verification_method`):**
  - `unity_editmode_test` → `<FEAT-XX>EditModeTests.cs` (`[Test] public void ...`)
  - `unity_playmode_test` → `<FEAT-XX>PlayModeTests.cs` (`[UnityTest] public IEnumerator ...`)
  - `webgl_manual_check` → `<FEAT-XX>WebGLPlayTestChecklist.md` (manual browser verification; never fake NUnit assertions for browser DOM/IndexedDB checks).

### Step 2 — Scaffold Unity 6 Test Artifacts (`Medium freedom`)
Follow [nunit-test-template.md](./references/nunit-test-template.md) to generate the routed files:
- Trace every `AC-XX` 1-to-1 with a clear `AC_<Num>_<ShortSummary>` method name and `// Trace: AC-XX | <source_quote>`.
- Use **`UnityEngine.InputSystem`** (`Keyboard.current`, `InputTestFixture`) or `Button.onClick.Invoke()` for PlayMode input — **never** `UnityEngine.Input` / `Input.GetKeyDown`.
- Keep even test fixtures free of WebGL-banned calls (`Thread.Sleep`, `System.IO.File`, `Resources.Load`).

### Step 3 — Run Bounded Verify-and-Fix Feedback Loop (`Low freedom Gate`, **Max 3 Attempts**)
Run [validate_generated_tests.py](./scripts/validate_generated_tests.py) starting at `--attempt 1`:
```text
python .agents/skills/adarkworld-unity-test-gen/scripts/validate_generated_tests.py --spec <FEAT-XX.json> --editmode <file> --playmode <file> --checklist <file> --attempt <k> --repo-root <repo-root>
```
The script verifies **5 hard gates**: `TRACE-COVERAGE`, `METHOD-ATTRIBUTE`, `UNRESOLVED-CONTEXT-GUARD`, `WEBGL-STATIC-BANS`, and `CSHARP-SYNTAX-SANITY`.

- **Decision Point C (Feedback Loop Control):**
  - **`exit 0` (`[PASS]`):** Exit loop cleanly and proceed to Step 4.
  - **`exit 1` (`[FAIL]`) AND `attempt < 3`:** Read each reported failure, fix **only** the affected methods/files, increment `attempt`, and re-run Step 3.
  - **`exit 1` (`[FAIL]`) AND `attempt == 3` (`[STOP_REQUIRED]`):** **HARD STOP.** Do **not** start attempt 4. Escalate unresolved gates to the human developer.
  - **`exit 2` / `exit 3` / `exit 4` (`[ERROR]` / `[DENIED]` / `[MAX_ATTEMPTS_EXCEEDED]`):** Abort immediately without retrying; report argument, boundary, or retry-cap failure visibly.

### Step 4 — Report Outcomes & Traceability (`High freedom`)
Summarize: (1) count of ACs routed to `EditMode`, `PlayMode`, and `WebGL Checklist`; (2) exact `[Ignore]` guards left pending S05 interviews; and (3) attempt-by-attempt verification log (`Attempt 1 -> fixes -> Attempt k PASS/STOP`).
