# Soul Knight Combat Sprite & Asset Spec (`FEAT-02`)

**Feature:** `FEAT-02` (`Roguelike Combat`)  
**Visual Standard:** `.agents/skills/adarkworld-pixel-asset-gen/references/soul-knight-pixel-spec.md`  
**Decoupling Standard:** `CTX-04` & `replaceable_assets` — all sprites, animations, VFX, HUD icons, and SFX are referenced via `ScriptableObject` configs (`WeaponConfigSO`, `EnemyConfigSO`, `PlayerCombatVisualConfigSO`) or `[SerializeField]` prefab fields; zero hardcoded asset paths in C#.

---

## 1. Visual & Technical Rules

- **Aesthetic:** Early-era *Soul Knight* chibi top-down proportions, bold `1px` dark outline (`#141013`), 2–3 tone flat/cel shading, merged with *A Dark World*'s stark dark-fantasy palette (charcoal greys, ember oranges, tarnished iron, muted forest greens).
- **Explicit Bans:**
  - NO soft shadows, smooth anti-aliasing, painterly gradients, or mixels.
  - NO modern ornate skins, glowing neon aura rings, cape physics trails, or multi-layer particle blooms.
  - Background MUST be solid transparent (`alpha = 0`).
- **Unity URP 2D Import Settings:**
  - `Pixels Per Unit (PPU)` = `16`
  - `Filter Mode` = `Point (no filter)`
  - `Compression` = `None`
  - Sprite Pivot: `Center (0.5, 0.5)` for `16x16` weapons/projectiles/icons; `Bottom-Center (0.5, 0.1)` for `24x24` player/enemy characters.
- **24fps Timeline, Stepped Keyframe Rule:**
  - Unity `AnimationClip` sample rate = `24` samples/sec (`24fps`).
  - Hold `2–4` crisp stepped poses on `4s`, `6s`, or `8s` (never 24 unique drawings/sec).
  - Bullet/hit VFX capped at `1–2` monochrome/ember pixel frames.

---

## 2. `16x16` Weapons, Projectiles, VFX & HUD Icons

| Asset ID | Category | Cell Size | Sheet Layout | Animation (`24fps` Stepped Keyframes) | Unity Import | `ScriptableObject` Reference |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `spr_weapon_rusty_pistol` | Weapon (`Rusty Pistol`) | `16 x 16` | `32 x 16` (`2` cols: Idle, Recoil) | `Idle`: 1 pose; `Fire`: 2 poses (`recoil -> settle`, held `4` frames each on `24fps`) | `PPU = 16`, `Point`, `None`, pivot `(0.25, 0.5)` grip | `WeaponConfigSO.WeaponSprite` |
| `spr_proj_pistol_bullet` | Projectile (`Rusty Pistol`) | `16 x 16` | `32 x 16` (`2` cols) | `2` poses (`core -> ember trail flicker`, held `4` frames each on `24fps`) | `PPU = 16`, `Point`, `None`, pivot `(0.5, 0.5)` | `WeaponConfigSO.ProjectileSprite` |
| `spr_proj_enemy_orb` | Projectile (Enemy placeholder) | `16 x 16` | `32 x 16` (`2` cols) | `2` poses (`pulse A -> pulse B`, held `6` frames each on `24fps`) | `PPU = 16`, `Point`, `None`, pivot `(0.5, 0.5)` | `EnemyConfigSO.ProjectileSprite` |
| `spr_vfx_hit_spark` | Hit / Muzzle VFX | `16 x 16` | `32 x 16` (`2` cols) | `2` monochrome crescent/spark frames held `3–4` frames each on `24fps` | `PPU = 16`, `Point`, `None`, pivot `(0.5, 0.5)` | `WeaponConfigSO.ProjectilePrefab` / VFX `[SerializeField]` |
| `spr_ui_dodge_icon` | uGUI HUD Icon (`AC-10`) | `16 x 16` | `32 x 16` (`2` cols: Ready, Cooldown) | Static swap driven by `CombatState.IsDodgeReady` (no idle animation) | `PPU = 16`, `Point`, `None`, `Multiple` | `CombatHudVisualSO.DodgeReadySprite` / `DodgeCooldownSprite` |
| `spr_ui_hp_pip` | uGUI HUD Icon (`AC-11`) | `16 x 16` | `32 x 16` (`2` cols: Full, Empty) | Static swap driven by `CombatState.CurrentHp` (`5` HP pips) | `PPU = 16`, `Point`, `None`, `Multiple` | `CombatHudVisualSO.HpFullSprite` / `HpEmptySprite` |

---

## 3. `24x24` Player & Enemy Sprites

All character sheets use `24 x 24` cells, max `6` columns per row, `PPU = 16`, `Point (no filter)`, `Compression = None`, pivot `(0.5, 0.1)`.

| Asset ID | Entity | Cell Size | Sheet Rows (Max 6 Cols) | Keyframes per Action (`24fps` Stepped Timeline) | `ScriptableObject` Reference |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `spr_player_wanderer` | Player (`Wanderer`) | `24 x 24` | Row 0: `Idle`<br>Row 1: `Walk`<br>Row 2: `Dodge`<br>Row 3: `Hit`<br>Row 4: `Defeated` | - **Idle:** `2–3` breathing poses held `8–12` frames each<br>- **Walk:** `4` poses (`contact -> down -> pass -> up`) held `4–6` frames each<br>- **Dodge (`0.25s`):** `3` stepped roll poses held `2` frames each (`6` frames total on `24fps`)<br>- **Hit (`0.5s` invuln):** `1` recoil pose + white-flash material/tint toggle (`3–4` frames) + alpha/visibility blink<br>- **Defeated:** `2` collapse poses held `6` frames each | `PlayerCombatVisualConfigSO.AnimatorController` & `IdleSprite` |
| `spr_enemy_slime` | Enemy (`Slime`) | `24 x 24` | Row 0: `Idle`<br>Row 1: `Walk`<br>Row 2: `Attack`<br>Row 3: `Hit` | - **Idle:** `2` squash/stretch poses held `10–12` frames each<br>- **Walk:** `4` hop poses (`compress -> launch -> apex -> land`) held `4–6` frames each<br>- **Attack:** `3` poses (`anticipation -> lunge -> recovery`) across `8–12` frames<br>- **Hit:** `1` recoil pose + white-flash toggle (`3–4` frames) | `EnemyConfigSO.IdleSprite` & `AnimatorController` |
| `spr_enemy_shadow_stalker` | Enemy (`Shadow Stalker`) | `24 x 24` | Row 0: `Idle`<br>Row 1: `Walk`<br>Row 2: `Attack`<br>Row 3: `Hit` | - **Idle:** `3` cloak-bob poses held `8` frames each<br>- **Walk:** `4` glide/step poses held `4–6` frames each<br>- **Attack:** `3` poses (`telegraph -> cast/strike -> recovery`) across `8–12` frames<br>- **Hit:** `1` recoil pose + white-flash toggle (`3–4` frames) | `EnemyConfigSO.IdleSprite` & `AnimatorController` |

---

## 4. `ScriptableObject` Decoupling Mapping (`CTX-04`)

| `ScriptableObject` Asset | Referenced Assets (`[SerializeField]`) | Consumers |
| :--- | :--- | :--- |
| `WeaponConfigSO` (`Weapon_RustyPistol.asset`) | `WeaponSprite`, `ProjectileSprite`, `ProjectilePrefab`, `FireSfx`, `ReloadSfx`, `EmptyClickSfx` | `PlayerWeaponView`, `ProjectileSpawner` |
| `EnemyConfigSO` (`Enemy_Slime.asset`, `Enemy_ShadowStalker.asset`) | `IdleSprite`, `AnimatorController`, `ProjectileSprite`, `HitSfx`, `AttackSfx`, `DefeatedSfx` | `EnemyController`, `EnemyVisualView` |
| `PlayerCombatVisualConfigSO` (`Player_CombatVisuals.asset`) | `IdleSprite`, `AnimatorController`, `DodgeSfx`, `HitSfx`, `DefeatedSfx` | `PlayerCombatView` |
| `CombatHudVisualSO` (`Hud_CombatVisuals.asset`) | `DodgeReadySprite`, `DodgeCooldownSprite`, `HpFullSprite`, `HpEmptySprite` | `CombatHudPresenter` (uGUI) |
