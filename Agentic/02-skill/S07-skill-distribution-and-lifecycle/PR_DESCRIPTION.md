## Summary
Upgrade `adarkworld-unity-test-gen` from `v1.0.0` to `v1.1.0` with **per-topic S05 decision mapping** and establish repository-wide **Skill Distribution & Lifecycle governance** (`S07`) across all three *A Dark World* skills:
- Added `.github/CODEOWNERS` (`@BinhTurtle` for `.agents/skills/*` & `Agentic/`) and `.github/pull_request_template.md`.
- Standardized lifecycle metadata (`owner`, SemVer `version`, `status`, `review_after`, `sunset_policy`) in all 3 `SKILL.md` files and added per-skill `CHANGELOG.md`.
- Extracted shared helper `.agents/skills/adarkworld-unity-test-gen/scripts/topic_mapper.py` so `plan_test_targets.py` and `validate_generated_tests.py` unlock `[Ignore]` guards **per `missing_context` topic** rather than unlocking the entire spec on a single decision.
- Deprecated `--legacy-coarse-unlock` in `v1.1.0` with explicit sunset date **`2027-02-01`**.

## Skill Lifecycle Checklist
- [x] **Owner:** `metadata.owner` (`Nguyễn Khánh Bình`) verified in all 3 skills and enforced by `.github/CODEOWNERS`
- [x] **Version (SemVer):** `adarkworld-unity-test-gen` bumped `1.0.0` → `1.1.0`; `unity-webgl-code-review` & `adarkworld-spec-interview` aligned at `1.1.0`
- [x] **Changelog:** Added `CHANGELOG.md` for all 3 skills with explicit Deprecation & Sunset dates
- [x] **Evaluation & Regression:** Verified `11/11 PASS` on `evaluate_s07_lifecycle.py` (covering governance, `v1.1.0` vs `v1.0.0` partial-decision safety, `S05` `13/13` runtime, and `S06` feedback loop)

## Evaluation Results
```text
[PASS] governance:codeowners: exists=True
[PASS] governance:pr-template: exists=True
[PASS] lifecycle:unity-webgl-code-review: owner=True, version=1.1.0, status_active=True, sunset_policy=True, changelog_matches=True
[PASS] lifecycle:adarkworld-spec-interview: owner=True, version=1.1.0, status_active=True, sunset_policy=True, changelog_matches=True
[PASS] lifecycle:adarkworld-unity-test-gen: owner=True, version=1.1.0, status_active=True, sunset_policy=True, changelog_matches=True
[PASS] v1.1.0:per-topic-plan: [PLAN] FEAT-01 (12 ACs): EditMode=5, PlayMode=6, WebGLChecklist=1, NeedsIgnoreGuard=['AC-02', 'AC-08', 'AC-11']
[PASS] v1.0.0-deprecated:coarse-flag-warning: stdout=[PLAN] FEAT-01 (12 ACs): EditMode=5, PlayMode=6, WebGLChecklist=1, NeedsIgnoreGuard=[] | stderr=[DEPRECATION WARNING] --legacy-coarse-unlock is deprecated in v1.1.0 and will be removed on 2027-02-01. Use per-topic S05 decision mapping.
[PASS] v1.1.0:validator-blocks-partial-unlock: exit=1, first_line=[FAIL] Attempt 1/3 — FEAT-01: 3 violation(s) found:
[PASS] v1.0.0-deprecated:would-leak-pass: legacy_exit=0 (unsafe pass on partial S05 decisions)
[PASS] regression:S05-runtime-suite: exit=0
[PASS] regression:S06-feedback-loop: exit=0

Summary: 11/11 S07 lifecycle & regression checks passed.
```
