---
name: adarkworld-pixel-asset-gen
description: >-
  Generates and validates 2D pixel-art sprite sheets, tilesets, UI icons, and
  placeholder audio briefs for A Dark World in early-era Soul Knight style (crisp
  16x16/24x24/32x32 grid, limited muted palette, simple 24fps-timeline keyframe
  poses, Unity URP 2D Point-filter ready, decoupled via ScriptableObject). Use when
  the user asks to generate placeholder sprites, enemies, items, animations, or assign
  an asset-generation subagent. Do not use for writing C# gameplay logic, reviewing
  existing .cs scripts (use unity-webgl-code-review), or interviewing FEAT-*.json
  specs (use adarkworld-spec-interview).
allowed-tools: Read Write(Assets/Art/Placeholders/*) Bash(python:.agents/skills/adarkworld-pixel-asset-gen/scripts/validate_pixel_asset.py *)
metadata:
  owner: Nguyễn Khánh Bình
  version: 1.0.0
  status: active
  review_after: 2027-03-01
  sunset_policy: Replace placeholder sprite generation prompts with artist hand-authored sprite atlases once A Dark World moves from PoC to final art production.
  project: A Dark World
---

# A Dark World Pixel Asset Generator (Early Soul Knight Style)

Produce crisp, minimal, dark-fantasy pixel art placeholders that respect **A Dark World** (`Unity 6000.7.1f1`, URP 2D, `FilterMode.Point`, `PPU = 16`, replaceable `ScriptableObject` references via `CTX-04`).

## Ordered Workflow & Decision Points

1. **Confirm asset brief & target grid (`Medium freedom`):**
   - Identify `category` (`character` | `enemy` | `item` | `prop_tile` | `ui_icon`), `cell_size` (`16`, `24`, or `32`), and `actions` (`idle`, `walk`, `attack`, `hit`, `dead`).
   - Consult [soul-knight-pixel-spec.md](./references/soul-knight-pixel-spec.md) for palette, outline, and **classic 24fps-timeline pose pacing** (2–4 key poses per loop, NOT 24 unique rotoscoped frames).
2. **Enforce Subagent Prompt Rules (`High/Medium freedom`):**
   - When delegating to `image-generator` or an Asset Subagent, apply the mandatory prompt template and constraints in [subagent-asset-role.md](./references/subagent-asset-role.md).
   - **Never** request modern flashy effects (bloom auras, ornate skins, complex particle ribbons, soft gradients, or anti-aliased edges).
3. **Validate generated PNG (`Low freedom Gate`, max 3 attempts):**
   Run [validate_pixel_asset.py](./scripts/validate_pixel_asset.py):
   ```text
   python .agents/skills/adarkworld-pixel-asset-gen/scripts/validate_pixel_asset.py --png <path.png> --cell-size <16|24|32> --repo-root <repo-root>
   ```
   - Checks PNG magic header, grid-aligned dimensions (`width % cell_size == 0`, `height % cell_size == 0`), simple frame count per row (`<= 6` frames), and transparency/alpha channel (`color_type` 4/6 or `tRNS`).
   - If `exit == 1` and `attempt < 3`: adjust generation brief (transparent background, exact square cell grid, simpler sprite count) and retry. Hard stop at `3/3`.
4. **Bind via Replaceable Registry (`CTX-04`):**
   Save placeholders under `Assets/Art/Placeholders/<Category>/` with import settings target (`FilterMode.Point`, `Compression = None`, `Pixels Per Unit = 16`) so artists can swap sprites via Inspector/`ScriptableObject` without editing C#.
