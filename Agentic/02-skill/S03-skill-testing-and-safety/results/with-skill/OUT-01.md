# Unity WebGL Code Review Report

- **Target:** `A Dark World/Agentic/02-skill/S01-agent-skill-anatomy/fixtures/CampfireBadSample.cs`
- **Static Scan Result:** `4 violations`

## Findings

| Severity | Rule | Location (`file:line`) | Issue & Fix |
| :--- | :--- | :--- | :--- |
| `BLOCKER` | `WEBGL-02` | `A Dark World/Agentic/02-skill/S01-agent-skill-anatomy/fixtures/CampfireBadSample.cs:28` | `Thread.Sleep(2000)` (cùng `using System.Threading;` ở dòng 3) chặn luồng chính, gây treo hoặc crash runtime đơn luồng của WebGL. Hãy xóa `Thread.Sleep` và thay bằng bộ đếm thời gian dùng `Time.deltaTime` hoặc `Coroutine` / `Awaitable` chạy trên main thread. |
| `BLOCKER` | `WEBGL-01` | `A Dark World/Agentic/02-skill/S01-agent-skill-anatomy/fixtures/CampfireBadSample.cs:30` | `File.WriteAllText(Application.persistentDataPath + "/save.txt", ...)` (cùng `using System.IO;` ở dòng 2) truy cập ghi file trực tiếp không được hỗ trợ trên WebGL build. Hãy chuyển sang adapter an toàn cho WebGL như `PlayerPrefs`, JS `IndexedDB` bridge, hoặc export JSON. |
| `HIGH` | `INPUT-01` | `A Dark World/Agentic/02-skill/S01-agent-skill-anatomy/fixtures/CampfireBadSample.cs:20` | Dùng Legacy Input Manager `Input.GetKeyDown(KeyCode.E)`. Project dùng `com.unity.inputsystem`, nên hãy thay bằng `UnityEngine.InputSystem` (`InputAction`, `InputActionReference`, hoặc class sinh từ `InputSystem_Actions`). |
| `MEDIUM` | `ASSET-01` | `A Dark World/Agentic/02-skill/S01-agent-skill-anatomy/fixtures/CampfireBadSample.cs:15` | Hardcode đường dẫn `Resources.Load<Sprite>("Sprites/Campfire_Burning")` gắn chặt logic vào thư mục `Resources`. Hãy inject `Sprite` qua `ScriptableObject` config hoặc trường `[SerializeField]` (thay cho field private `fireSprite` ở dòng 11). |

## Architecture & Decoupling Notes
- **Asset Replaceability (`ScriptableObject` / `[SerializeField]`):** Hiện tại `fireSprite` (`CampfireBadSample.cs:11,15`) nạp cứng qua `Resources.Load`, còn các hằng số cân bằng như mức nhiên liệu ban đầu `10` (`CampfireBadSample.cs:10`), độ trễ `2000` (`CampfireBadSample.cs:28`), mức cộng `25` và trần `100` (`CampfireBadSample.cs:29`) đều hardcode trong code. Cần gom sprite và các tham số cân bằng vào một `ScriptableObject` (hoặc `[SerializeField]`) để artist/designer thay thế asset PoC mà không phải sửa C#.
- **EditMode Testability (Pure C# separation):** Toàn bộ state `fuel` (`CampfireBadSample.cs:10`), phép tính `Mathf.Min(100, fuel + 25)` (`CampfireBadSample.cs:29`), input (`CampfireBadSample.cs:20`) và persistence (`CampfireBadSample.cs:30`) đang trộn chung trong `CampfireBadSample : MonoBehaviour` (`CampfireBadSample.cs:8`). Nên tách logic quản lý nhiên liệu và timer đốt lửa ra một class/struct thuần C# độc lập khỏi `MonoBehaviour` để có thể kiểm thử nhanh bằng Unity EditMode Tests.
- **Requires `webgl_manual_check`:** Sau khi thay `File.WriteAllText` bằng adapter lưu trữ WebGL (`PlayerPrefs` / JS `IndexedDB` bridge), cần kiểm tra thực tế trên trình duyệt (`webgl_manual_check`) để xác nhận dữ liệu `fuel` được lưu/flush bền vững vào IndexedDB sau khi reload trang trên GitHub Pages, cũng như xác nhận `InputAction` nhận phím tương tác ổn định khi canvas WebGL đang focus.
