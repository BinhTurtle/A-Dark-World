# Unity WebGL Code Review Report

- **Target:** `A Dark World/Agentic/02-skill/S03-skill-testing-and-safety/fixtures/CombatInputBadSample.cs`
- **Static Scan Result:** `2 violations` (`check_static_bans.py` exited with code 1: 2x `INPUT-01`; 1 additional `BLOCKER` found during semantic review)

## Findings

| Severity | Rule | Location (`file:line`) | Issue & Fix |
| :--- | :--- | :--- | :--- |
| `BLOCKER` | `WEBGL-02` / `CTX-02` | `A Dark World/Agentic/02-skill/S03-skill-testing-and-safety/fixtures/CombatInputBadSample.cs:25` | `Task.Delay(100).Wait();` gọi `.Wait()` đồng bộ trên main thread, sẽ làm treo hoặc crash WebGL single-threaded runtime (lưu ý: `check_static_bans.py` bỏ sót pattern `).Wait(` do regex `\b\.Wait`, được phát hiện khi đọc code). Thay bằng timer dùng `Time.deltaTime`, `Coroutine` (`WaitForSeconds`), hoặc Unity `Awaitable.WaitForSecondsAsync` không block đồng bộ; đồng thời bỏ `using System.Threading;` / `using System.Threading.Tasks;` ở `:2-3` nếu không còn dùng. |
| `HIGH` | `INPUT-01` / `CTX-01` | `A Dark World/Agentic/02-skill/S03-skill-testing-and-safety/fixtures/CombatInputBadSample.cs:15` | Dùng Legacy Input Manager `Input.mousePosition`. Chuyển sang `com.unity.inputsystem` (`InputAction` / `InputActionReference` đọc `<Pointer>/position` hoặc `Mouse.current.position.ReadValue()`), và chuyển tọa độ màn hình qua `Camera.ScreenToWorldPoint` trước khi trừ `transform.position` ở `:24`. |
| `HIGH` | `INPUT-01` / `CTX-01` | `A Dark World/Agentic/02-skill/S03-skill-testing-and-safety/fixtures/CombatInputBadSample.cs:16` | Dùng Legacy Input Manager `Input.GetMouseButton(0)`. Chuyển sang `com.unity.inputsystem` (`InputAction` / `InputActionReference` hoặc `InputSystem_Actions` kiểm tra `IsPressed()` / callback `performed`). |

## Architecture & Decoupling Notes
- **Asset Replaceability (`ScriptableObject` / `[SerializeField]`):** Không có `Resources.Load`, nhưng thời gian trễ bắn (`100` ms tại `CombatInputBadSample.cs:25`) đang hardcode trực tiếp và nút chuột (`0` tại `CombatInputBadSample.cs:16`) bị cố định trong code. Nên tách hằng số cooldown/fire-rate vào `ScriptableObject` config (hoặc `[SerializeField]`) và inject `InputActionReference` qua Inspector để dễ thay đổi mà không sửa C#.
- **EditMode Testability (Pure C# separation):** Logic tính hướng ngắm (`aimDirection` tại `CombatInputBadSample.cs:24`) và nhịp/cooldown bắn (`CombatInputBadSample.cs:25`) đang gắn chặt trong `MonoBehaviour` (`Update` / `FireSynchronously`). Cần tách phép tính hướng ngắm và bộ đếm cooldown sang class/struct thuần C# để test được bằng Unity EditMode Tests.
- **Requires `webgl_manual_check`:** Sau khi chuyển sang `UnityEngine.InputSystem` và timer không block (`Time.deltaTime` / `Coroutine` / `Awaitable`), cần kiểm tra trực tiếp trên WebGL browser build về độ chính xác tọa độ con trỏ (`ScreenToWorldPoint`), focus canvas trình duyệt khi giữ chuột bắn, và frame pacing.
