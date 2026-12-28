# Changelog — `adarkworld-unity-test-gen`

Maintainer: `Nguyễn Khánh Bình` (`@BinhTurtle`)

## [1.1.0] - 2026-12-29 (S07 PR Upgrade)
### Added
- **Per-topic S05 decision mapping** via shared helper [`scripts/topic_mapper.py`](./scripts/topic_mapper.py): unlocks `[Ignore]` guard **only** on Acceptance Criteria whose specific `missing_context` topics are confirmed in `<FEAT-XX>-decisions.json`.
- Lifecycle metadata in `SKILL.md` (`status: active`, `review_after: 2027-03-01`, `sunset_policy`).

### Changed
- Upgraded `plan_test_targets.py` and `validate_generated_tests.py` to emit exact `unresolved_topics` per `AC-*` instead of a coarse file-wide unlock boolean.

### Deprecated
- Whole-spec unlock flag `--legacy-coarse-unlock` (`decisions_resolved = len(decisions) > 0`) is **deprecated** as of `1.1.0` and scheduled for removal on **2027-02-01** (`[DEPRECATION WARNING]` printed to stderr when invoked).

## [1.0.0] - 2026-12-28 (S06 Initial Release)
### Added
- Initial skill release supporting 4-step ordered workflow, 3 decision points, EditMode/PlayMode/WebGL Checklist routing, and bounded verify/fix feedback loop (`max_attempts = 3`).
