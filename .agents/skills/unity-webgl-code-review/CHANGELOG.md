# Changelog — `unity-webgl-code-review`

Maintainer: `Nguyễn Khánh Bình` (`@BinhTurtle`)

## [1.1.0] - 2026-12-28 (S05 Runtime Hardening + S07 Lifecycle Metadata)
### Added
- Lifecycle metadata in `SKILL.md` (`status: active`, `review_after: 2027-03-01`, `sunset_policy`).
- Scoped `allowed-tools` (`Read`, `Grep`, `Glob`, `Bash(check_static_bans.py)`) and explicit High/Medium/Low degrees of freedom (S05).

## [1.0.0] - 2026-12-24 (S01 / S03 Release)
### Added
- Initial Unity 6 WebGL code review skill with `check_static_bans.py`, `--repo-root` boundary guard, URP 2D checklist, and structured review report template.
