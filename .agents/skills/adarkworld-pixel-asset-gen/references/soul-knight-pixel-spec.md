# Early Soul Knight Pixel Art & Animation Spec (`A Dark World`)

## 1. Visual Identity (Retro Minimalist, Zero Modern Bloat)
- **Target Aesthetic:** Early-era *Soul Knight* (chibi 2D top-down proportions, bold 1px dark outline `#141013`, 2–3 tone flat/cel shading per color, readable silhouette at small scale) fused with *A Dark World*'s stark dark-fantasy mood (charcoal greys, ember oranges, tarnished iron, muted forest greens).
- **Explicit Bans:**
  - NO soft shadows, smooth anti-aliasing, painterly gradients, or mixels (inconsistent pixel sizes).
  - NO modern ornate skins, glowing neon aura rings, cape physics trails, or multi-layer particle blooms.
  - Background MUST be solid transparent (`alpha = 0`), never white paper or checkerboard baked into pixels.

## 2. Grid Sizes & Unity URP 2D Import Standards
| Category | Base Cell Size | Typical Sprite Sheet Layout | Unity Import Target |
| :--- | :--- | :--- | :--- |
| **Items / Resources / UI Icons** | `16 x 16` | Single frame (`16x16`) or 2-frame glint (`32x16`) | `PPU = 16`, `Point (no filter)`, `Compression = None` |
| **Camp Props / Campfire** | `24 x 24` or `32 x 32` | 4 states in 1 row (`Dead`, `Flickering`, `Burning`, `Roaring`) | `PPU = 16`, `Multiple` sprite mode |
| **Player / Enemies** | `16 x 16` or `24 x 24` | Rows per action (`Idle`, `Walk`, `Attack`, `Hit`), max `6` cols | `PPU = 16`, bottom-center pivot `(0.5, 0.1)` |

## 3. "24fps Timeline, Classic Keyframe Simplicity" Rule
Even when Unity `AnimationClip` uses a **`24` samples/sec (`24fps`)** timeline for smooth transform/hit-flash alignment:
- **Hold poses on `4s`, `6s`, or `8s` (stepped keyframes)** — do **NOT** draw 24 distinct pixel drawings per second:
  - **Idle (breathing bounce):** `2` or `3` poses held across `24` timeline frames (each pose held `8–12` frames on `24fps` -> crisp subtle squash/stretch without jitter).
  - **Walk / Run:** `4` crisp poses (`contact -> down -> pass -> up`) held `4–6` frames each on the `24fps` timeline (`~0.67s–1.0s` cycle).
  - **Attack / Tool Swing:** `3` poses (`1` anticipation hold, `1` snappy swing smear frame, `1` brief recovery) spanning `8–12` timeline frames (`0.33s–0.5s`).
  - **Hit / Hurt:** `1` recoil pose + white-flash shader/tint toggle (`3–4` frames on `24fps`).
- Keep melee slash / bullet VFX to **1–2 monochrome crescent frames**, avoiding modern multi-color ribbons.
