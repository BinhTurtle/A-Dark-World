# FEAT-02 Combat C# API Specification (`Roguelike Combat`)

**Feature:** `FEAT-02` (`roguelike_combat`)  
**Engine Target:** Unity 6 (`6000.7.1f1`), URP 2D, New Input System (`com.unity.inputsystem`), uGUI (`CTX-01`)  
**Runtime Target:** WebGL (GitHub Pages), strictly single-threaded main loop using `deltaTime` / coroutines; **zero `System.IO` file writes** and **zero blocking `Thread.Sleep`** (`CTX-02`).  
**Decoupling:** Core combat state and timers live in pure C# (`ADarkWorld.Combat`) with no `MonoBehaviour` dependency, enabling deterministic Unity EditMode tests (`AC-02`, `AC-05`, `AC-06`, `AC-12`). Visuals, audio, and balancing constants are injected via `ScriptableObject` configs (`CTX-04`).

---

## 1. Namespace & Assembly Structure

| Layer | Namespace | Unity Dependency | Responsibility |
| :--- | :--- | :--- | :--- |
| Pure Simulation | `ADarkWorld.Combat.Core` | `UnityEngine` math types only (`Vector2`, `Mathf`) — no `MonoBehaviour`, no `System.IO`, no `System.Threading` | `CombatState`, `CombatMath`, `WeaponRuntimeState`, `CombatInputFrame`, lifecycle/damage/cooldown timers |
| Config & Assets | `ADarkWorld.Combat.Data` | `ScriptableObject`, `Sprite`, `AudioClip`, `GameObject` | `WeaponConfigSO`, `EnemyConfigSO`, `PlayerCombatConfigSO` |
| Scene Bridge & Input | `ADarkWorld.Combat.Unity` | `MonoBehaviour`, `com.unity.inputsystem`, `uGUI` | `PlayerCombatController`, `CombatInputReader`, `CombatHudPresenter` |

---

## 2. Pure C# Core Contract (`ADarkWorld.Combat.Core`)

### 2.1 Enumerations & Input Snapshot

```csharp
namespace ADarkWorld.Combat.Core
{
    public enum CombatLifecycleState
    {
        Active = 0,
        Defeated = 1
    }

    public readonly struct CombatInputFrame
    {
        public readonly UnityEngine.Vector2 MoveInput;        // Raw WASD / Arrow axes
        public readonly UnityEngine.Vector2 AimWorldPosition; // Pointer world XY
        public readonly bool FireHeld;                        // Left mouse held/pressed
        public readonly bool FirePressedThisFrame;            // Left mouse edge trigger
        public readonly bool DodgePressedThisFrame;           // Space edge trigger
        public readonly bool ReloadPressedThisFrame;          // Optional manual reload (TBD)
    }

    public readonly struct WeaponFireEvent
    {
        public readonly UnityEngine.Vector2 Origin;
        public readonly UnityEngine.Vector2 Direction;
        public readonly float AngleDegrees;
        public readonly int RemainingAmmo;
    }

    public readonly struct DamageResult
    {
        public readonly bool Applied;
        public readonly int NewHp;
        public readonly bool BecameDefeated;
    }
}
```

### 2.2 Pure Math Helpers (`CombatMath`)

- `ComputeMoveVelocity(Vector2 rawInput, float moveSpeed)` (`AC-01`, `AC-02`):
  - If `rawInput.sqrMagnitude <= 1e-6f`, returns `Vector2.zero`.
  - Otherwise returns `rawInput.normalized * moveSpeed` so diagonal input (e.g. `(1, 1)`) yields exact magnitude `5.0f` (`<= 0.001f` tolerance), never `5.0f * sqrt(2)`.
- `ComputeAimDirection(Vector2 weaponWorldPos, Vector2 cursorWorldPos)` (`AC-03`):
  - Returns normalized vector `(cursorWorldPos - weaponWorldPos).normalized` (falls back to previous aim vector if delta is near zero).
- `ComputeAimAngleDegrees(Vector2 aimDirection)` (`AC-03`):
  - Returns `Mathf.Atan2(aimDirection.y, aimDirection.x) * Mathf.Rad2Deg` (`<= 1.0f` deg tolerance).

### 2.3 `CombatState` (Pure C# Simulation & Timers)

Decoupled state machine ticked deterministically by `Tick(float deltaTime, in CombatInputFrame input, Vector2 playerWorldPos)` (in EditMode tests or `PlayerCombatController.Update()`).

#### Immutable / Config Parameters (`PlayerCombatConfig`)

| Field | Default (`FEAT-02`) | AC / Constraint |
| :--- | :--- | :--- |
| `MaxHp` | `5` | `AC-11`, `AC-12` |
| `BaseMoveSpeed` | `5.0f` units/s | `AC-01`, `AC-02` |
| `DodgeDuration` | `0.25f` s | `AC-07`, `AC-08` |
| `DodgeIFrameDuration` | `0.20f` s | `AC-09` (first `0.20s` of dodge) |
| `DodgeCooldown` | `1.0f` s | `AC-10` |
| `HitInvulnerabilityDuration` | `0.50f` s | `AC-11` |
| `DodgeSpeedMultiplier` | `float` (configurable) | `missing_context`: `dodge_roll_speed_and_distance` |
| `CooldownStartsOnDodgeBegin` | `bool` (configurable) | `missing_context`: `dodge_cooldown_start_timing` |
| `AllowFireDuringDodge` | `bool` (configurable) | `missing_context`: `action_interruption_during_dodge_and_reload` |
| `CancelReloadOnDodge` | `bool` (configurable) | `missing_context`: `action_interruption_during_dodge_and_reload` |

#### Observable Runtime Properties & Events

- **Lifecycle & Health (`AC-11`, `AC-12`):**
  - `CombatLifecycleState LifecycleState { get; }` (`Active` / `Defeated`)
  - `int CurrentHp { get; }` (`0..MaxHp`, clamped never `< 0`)
  - `float HitInvulnRemaining { get; }` (`> 0` during `0.5s` post-hit blink)
  - `bool IsInvulnerable => IsDodgeIFrameActive || HitInvulnRemaining > 0f;`
- **Movement & Aim (`AC-01`, `AC-02`, `AC-03`):**
  - `Vector2 CurrentVelocity { get; }`
  - `Vector2 AimDirection { get; }`
  - `float AimAngleDegrees { get; }`
- **Dodge Roll (`AC-07`, `AC-08`, `AC-09`, `AC-10`):**
  - `bool IsDodging { get; }` (`DodgeElapsed < DodgeDuration`)
  - `bool IsDodgeIFrameActive { get; }` (`IsDodging && DodgeElapsed < DodgeIFrameDuration`)
  - `Vector2 DodgeDirection { get; }` (normalized move dir if non-zero, else normalized `AimDirection`)
  - `float DodgeCooldownRemaining { get; }`
  - `bool IsDodgeReady => !IsDodging && DodgeCooldownRemaining <= 0f && LifecycleState == CombatLifecycleState.Active;`
- **Weapon & Ammo (`AC-04`, `AC-05`, `AC-06`):**
  - `int CurrentAmmo { get; }`
  - `int MagazineSize { get; }`
  - `bool IsReloading { get; }`
  - `float ReloadRemaining { get; }`
  - `float FireCooldownRemaining { get; }` (`1f / fireRate`; never reset by repeated clicks)
- **Events (for uGUI HUD & SFX decoupling per `replaceable_assets`):**
  - `event Action<WeaponFireEvent> OnWeaponFired;`
  - `event Action OnReloadStarted;`
  - `event Action OnReloadCompleted;`
  - `event Action<Vector2> OnDodgeStarted;`
  - `event Action<bool, float> OnDodgeReadinessChanged;` (`isReady`, `cooldownRemaining`)
  - `event Action<int, int> OnHpChanged;` (`currentHp`, `maxHp`)
  - `event Action OnDefeated;`

#### Key Methods

```csharp
public CombatState(in PlayerCombatConfig playerConfig, in WeaponStats weaponStats);

public void Tick(float deltaTime, in CombatInputFrame input, UnityEngine.Vector2 weaponOriginWorldPos);
public DamageResult TryApplyDamage(int amount = 1);
```

- **`Tick` Execution Order (Single-Threaded, `deltaTime`-Driven):**
  1. Early-out if `LifecycleState == Defeated` (`CurrentVelocity = Vector2.zero`).
  2. Decrement timers (`HitInvulnRemaining`, `DodgeCooldownRemaining`, `FireCooldownRemaining`, `ReloadRemaining`) using `Mathf.Max(0f, timer - deltaTime)`.
  3. Complete reload if `IsReloading && ReloadRemaining <= 0f` -> `CurrentAmmo = MagazineSize`, `IsReloading = false`, invoke `OnReloadCompleted`.
  4. Update `AimDirection` / `AimAngleDegrees` from `weaponOriginWorldPos` and `input.AimWorldPosition` (`AC-03`).
  5. Handle `input.DodgePressedThisFrame`: if `IsDodgeReady`, set `IsDodging = true`, `DodgeElapsed = 0f`, `DodgeDirection = input.MoveInput.sqrMagnitude > 1e-6f ? input.MoveInput.normalized : AimDirection` (`AC-07`, `AC-08`), start cooldown per `CooldownStartsOnDodgeBegin`, invoke `OnDodgeStarted` & `OnDodgeReadinessChanged`.
  6. Compute `CurrentVelocity`: if `IsDodging`, advance `DodgeElapsed += deltaTime` and end dodge at `>= DodgeDuration`; otherwise compute `CombatMath.ComputeMoveVelocity(input.MoveInput, BaseMoveSpeed)` (`AC-01`, `AC-02`).
  7. Handle fire/reload (`AC-04`, `AC-05`, `AC-06`):
     - If `CurrentAmmo <= 0` and `(input.FirePressedThisFrame || input.FireHeld)` and `!IsReloading`, start reload (`ReloadRemaining = weaponStats.ReloadDuration`), invoke `OnReloadStarted`.
     - Else if `!IsReloading` and `CurrentAmmo > 0` and `FireCooldownRemaining <= 0f` and `(input.FireHeld || input.FirePressedThisFrame)` (and dodge fire gate allows), decrement `CurrentAmmo`, set `FireCooldownRemaining = 1f / weaponStats.FireRate`, invoke `OnWeaponFired`.
- **`TryApplyDamage(int amount = 1)` (`AC-09`, `AC-11`, `AC-12`):**
  - If `LifecycleState == Defeated` or `IsInvulnerable` or `amount <= 0`: return `DamageResult(Applied: false, CurrentHp, false)`.
  - Subtract `amount` clamped at `0`: `CurrentHp = Mathf.Max(0, CurrentHp - amount)`.
  - Invoke `OnHpChanged`.
  - If `CurrentHp == 0`: set `LifecycleState = Defeated`, invoke `OnDefeated`, return `DamageResult(true, 0, true)`.
  - Otherwise set `HitInvulnRemaining = HitInvulnerabilityDuration` (`0.50f` s), return `DamageResult(true, CurrentHp, false)`.

---

## 3. ScriptableObject Asset Contracts (`ADarkWorld.Combat.Data`)

### 3.1 `WeaponConfigSO`

```csharp
[CreateAssetMenu(menuName = "ADarkWorld/Combat/Weapon Config", fileName = "Weapon_RustyPistol")]
public sealed class WeaponConfigSO : ScriptableObject
{
    [Header("Identity")]
    public string WeaponId = "rusty_pistol";
    public string DisplayName = "Rusty Pistol";

    [Header("Combat Stats (AC-04, AC-05, AC-06)")]
    [Min(0.1f)] public float FireRate = 2.0f;       // Shots per second (0.5s interval)
    [Min(1)]    public int MagazineSize = 6;        // 6 rounds
    [Min(0.1f)] public float ReloadDuration = 1.2f; // 1.2 seconds

    [Header("Projectile Stats (Configurable - see missing_context)")]
    [Min(0.1f)] public float ProjectileSpeed = 14.0f;
    [Min(0.1f)] public float ProjectileLifetime = 1.5f;
    [Min(1)]    public int DamagePerShot = 1;
    [Range(0f, 30f)] public float SpreadDegrees = 0f;

    [Header("Replaceable Assets (CTX-04)")]
    public Sprite WeaponSprite;          // 16x16 Soul Knight spec
    public Sprite ProjectileSprite;      // 16x16 Soul Knight spec
    public GameObject ProjectilePrefab;  // Optional pooled prefab override
    public AudioClip FireSfx;
    public AudioClip ReloadSfx;
    public AudioClip EmptyClickSfx;
}
```

### 3.2 `EnemyConfigSO`

```csharp
[CreateAssetMenu(menuName = "ADarkWorld/Combat/Enemy Config", fileName = "Enemy_Slime")]
public sealed class EnemyConfigSO : ScriptableObject
{
    public enum AttackPattern { ContactMelee = 0, RangedProjectile = 1 }

    [Header("Identity")]
    public string EnemyId = "slime"; // e.g., "slime", "shadow_stalker"
    public string DisplayName = "Slime";

    [Header("Stats (Configurable - see missing_context)")]
    [Min(1)]    public int MaxHp = 3;
    [Min(0f)]   public float MoveSpeed = 2.5f;
    [Min(1)]    public int ContactDamage = 1;
    public AttackPattern Pattern = AttackPattern.ContactMelee;
    [Min(0f)]   public float RangedAttackInterval = 1.5f;
    [Min(0f)]   public float ProjectileSpeed = 6.0f;

    [Header("Replaceable Visual & Audio Assets (CTX-04)")]
    public Sprite IdleSprite;            // 24x24 Soul Knight spec
    public RuntimeAnimatorController AnimatorController;
    public Sprite ProjectileSprite;      // 16x16 if RangedProjectile
    public AudioClip HitSfx;
    public AudioClip AttackSfx;
    public AudioClip DefeatedSfx;
}
```

---

## 4. New Input System Bindings (`CTX-01`)

Action Map: **`Combat`** (in `InputActionAsset`, consumed via `PlayerInput` or `InputActionReference` — **no legacy `UnityEngine.Input` calls**).

| Action Name | Type | Default Bindings | Maps To (`CombatInputFrame`) |
| :--- | :--- | :--- | :--- |
| `Move` | `Value` (`Vector2`) | `WASD` + `Arrow Keys` (`2DVector` composite) | `MoveInput` (`AC-01`, `AC-02`) |
| `Aim` | `Value` (`Vector2`) | `<Mouse>/position` (converted via `Camera.ScreenToWorldPoint`) | `AimWorldPosition` (`AC-03`) |
| `Fire` | `Button` | `<Mouse>/leftButton` | `FireHeld` (`IsPressed()`), `FirePressedThisFrame` (`WasPressedThisFrame()`) (`AC-04..06`) |
| `Dodge` | `Button` | `<Keyboard>/space` | `DodgePressedThisFrame` (`WasPressedThisFrame()`) (`AC-07..10`) |
| `Reload` *(optional)* | `Button` | `<Keyboard>/r` | `ReloadPressedThisFrame` (pending `missing_context`) |

---

## 5. WebGL & Threading Guarantees (`CTX-02`, `AC-13`)

1. **Zero `System.IO`**: No `File.ReadAllText`, `File.WriteAllText`, or disk path lookups anywhere in `ADarkWorld.Combat.*`.
2. **Zero `Thread.Sleep` / `Task.Delay` / background threads**: All timers (`FireCooldownRemaining`, `ReloadRemaining`, `DodgeElapsed`, `DodgeCooldownRemaining`, `HitInvulnRemaining`) advance strictly via `Time.deltaTime` on Unity's main loop.
3. **uGUI HUD Decoupling (`replaceable_assets`)**: `CombatHudPresenter` subscribes to `CombatState` events (`OnDodgeReadinessChanged`, `OnHpChanged`, `OnReloadStarted`, `OnReloadCompleted`) and updates uGUI sprites/fills without owning simulation state.

---

## 6. Open Design Decisions (`missing_context` in `FEAT-02.json`)

These constants are parameterized in `PlayerCombatConfig`, `WeaponConfigSO`, and `EnemyConfigSO` pending human sign-off:

- `dodge_roll_speed_and_distance`: Exact dodge speed multiplier / travel distance during `0.25s`.
- `action_interruption_during_dodge_and_reload`: Whether firing/aiming is allowed during dodge, and whether dodge cancels/pauses reload.
- `dodge_cooldown_start_timing`: Whether `1.0s` cooldown starts at `t = 0.0s` or `t = 0.25s`.
- `rusty_pistol_projectile_and_damage_stats`: Exact bullet speed, lifetime, damage, spread, and manual `R` reload support.
- `enemy_stats_and_ai_behavior`: Exact HP, speed, attack type, and spawn rules for `Slime` and `Shadow Stalker`.
- `defeated_state_flow_and_hud_scope`: Post-`Defeated` screen flow (Retry vs Camp) and whether HUD includes HP + ammo alongside Dodge status.
- `dodge_collision_with_walls_and_enemies`: Layer collision matrix behavior during i-frames (pass through enemies/bullets, blocked by walls).
