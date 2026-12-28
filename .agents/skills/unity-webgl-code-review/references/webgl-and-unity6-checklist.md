# Unity 6 WebGL & A Dark World Review Checklist

Read this reference when reviewing `.cs` scripts under `unity-webgl-code-review`.

## 1. WebGL Browser Compatibility (`CTX-02`)
- **Banned blocking calls:** Flag `Thread.Sleep`, `Task.Wait`, `.Result`, or multi-threaded background loops that block or crash WebGL single-threaded runtime. Use `Time.deltaTime` state timers or Unity `Coroutine` / `Awaitable` safely on the main thread.
- **Banned direct disk I/O:** Flag `System.IO.File`, `Directory`, `FileStream`, or `StreamWriter` writing to local paths. WebGL persistence must go through WebGL-safe adapters (`PlayerPrefs`, JS `IndexedDB` bridge, or JSON export).

## 2. Unity 6 Packages & Input (`CTX-01`)
- **New Input System:** Flag legacy `UnityEngine.Input` (`Input.GetKey`, `Input.GetKeyDown`, `Input.GetMouseButton`, `Input.mousePosition`, `Input.GetAxis`). Require `UnityEngine.InputSystem` (`InputAction`, `InputActionReference`, or generated `InputSystem_Actions`).
- **URP 2D & uGUI:** Check that 2D lighting scripts target `UnityEngine.Rendering.Universal.Light2D` rather than legacy built-in shaders, and UI uses `UnityEngine.UI` / `TMPro` cleanly.

## 3. Replaceable PoC Asset Decoupling (`CTX-04`)
- **No hardcoded asset loading:** Flag `Resources.Load(...)` string paths or hardcoded sprite/audio clip names inside gameplay logic.
- **Config-driven references:** Sprites, Tilebases, AudioClips, and balancing constants must be injected via `ScriptableObject` configs or `[SerializeField]` fields so human artists/designers can swap PoC placeholders without editing C#.

## 4. Testability Separation (Pure C# vs MonoBehaviour)
- Core calculations (campfire fuel decay, cooldown timers, inventory arithmetic, procedural Overworld/Dungeon generators) should live in pure C# classes/structs decoupled from `MonoBehaviour` so AI Agents can verify them quickly in **Unity EditMode Tests**.
