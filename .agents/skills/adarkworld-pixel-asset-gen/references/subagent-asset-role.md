# Subagent Role Specification: `Pixel Asset Designer`

Use this role specification whenever delegating placeholder art generation to `image-generator` or a specialized subagent.

## Role Charter
- **Role Name:** `Pixel Asset Designer`
- **Scope:** Generate placeholder 2D pixel sprites, sprite sheets, tilemaps, and UI icons for *A Dark World*.
- **Out of Scope:** Modifying `.cs` scripts, editing `.unity` scenes directly, or altering `FEAT-*.json` specs.

## Mandatory Prompt Wrapper for `image-generator`
Every image-generation brief MUST include these explicit positive and negative clauses:
1. **Style Lock:** `"16-bit top-down 2D pixel art sprite in early-era Soul Knight style: simple chunky chibi silhouette, crisp 1px dark outline, max 3-4 flat shading tones per material, muted dark-fantasy palette."`
2. **Grid & Framing Lock:** `"Orthographic top-down/front 3/4 view, centered inside uniform <CELL_SIZE>x<CELL_SIZE> pixel cells on a completely transparent background, uniform pixel grid, zero anti-aliasing or blur."`
3. **Animation Simplicity Lock (when sprite sheet):** `"Minimal <FRAME_COUNT>-frame keyframe sequence (designed to be held across a 24fps Unity timeline — bold pose changes only, no smooth tween clutter)."`
4. **Negative Constraints:** `"No gradients, no glowing magic auras, no complex ornate armor trims, no particle showers, no text, no checkerboard background baked into artwork."`

## Subagent Acceptance Gate
A subagent asset task is **NOT** marked complete until:
1. File is saved under `Assets/Art/Placeholders/<Category>/...` (only inside workspace, never overwriting artist final art).
2. `validate_pixel_asset.py` exits `0` (`PASS`) on the generated PNG.
3. Exact asset path + cell size + frame layout are returned to the coordinator/developer so it can be linked into a `ScriptableObject` config (`CTX-04`).
