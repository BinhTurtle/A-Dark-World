# Unity WebGL Code Review Report

- **Target:** `<path(s) reviewed>`
- **Static Scan Result:** `<PASS / X violations>`

## Findings

| Severity | Rule | Location (`file:line`) | Issue & Fix |
| :--- | :--- | :--- | :--- |
| `BLOCKER / HIGH / MEDIUM / LOW` | `RULE-ID` | `path/to/File.cs:12` | `<Mô tả ngắn vấn đề + hướng sửa cụ thể>` |

## Architecture & Decoupling Notes
- **Asset Replaceability (`ScriptableObject` / `[SerializeField]`):** `<Đánh giá khả năng thay asset PoC về sau>`
- **EditMode Testability (Pure C# separation):** `<Đánh giá tách logic thuần C# khỏi MonoBehaviour>`
- **Requires `webgl_manual_check`:** `<Liệt kê hành vi cần kiểm tra trên trình duyệt nếu có>`
