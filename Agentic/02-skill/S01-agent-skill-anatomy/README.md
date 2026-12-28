# Bài S01 · Agent Skill Anatomy

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` WebGL, Pixelated 2D, Pure Agentic Dev)
- **Mục tiêu bài tập:** Hiểu cấu trúc chuẩn của một Agent Skill (`SKILL.md` frontmatter để harness tự tìm thấy + phần thân quy trình + tài liệu/script kèm theo), áp dụng cho bài mẫu **Skill Review Code** (`unity-webgl-code-review`).
- **Người nộp:** Nguyễn Khánh Bình
- **Mentor xem bài:** Lê Trần Trung Hiếu

---

## 1. Vị trí & Cấu trúc Skill đã cài cho Workspace

Skill được đặt đúng chuẩn discovery của Antigravity tại [`.agents/skills/unity-webgl-code-review/`](../../../.agents/skills/unity-webgl-code-review/):

```text
.agents/skills/unity-webgl-code-review/
├── SKILL.md                                     # Metadata (name, description) + Workflow 4 bước ngắn gọn
├── references/
│   └── webgl-and-unity6-checklist.md            # Tài liệu chi tiết load theo nhu cầu (Progressive Disclosure)
├── scripts/
│   └── check_static_bans.py                     # Script quét tĩnh WebGL/Input/Resources.Load (chỉ stdout vào context)
└── assets/
    └── review-report-template.md                # Mẫu báo cáo review cố định
```

### Kiểm tra quy tắc Anatomy (`S01`)
- **`name`:** `unity-webgl-code-review` (23 ký tự, chỉ gồm chữ thường `a-z` và dấu `-`, không gạch đầu/cuối/liên tiếp, **trùng khớp 100% tên thư mục**).
- **`description`:** 286 ký tự (`<= 1,024` ký tự), viết ở ngôi thứ ba, nêu rõ **skill làm gì** (review file `.cs` Unity 6 về WebGL, New Input System, URP 2D, decoupling `ScriptableObject`), **dùng khi nào** (khi người dùng yêu cầu review/audit/kiểm tra script `.cs`), và **không dùng khi nào** (không dùng để viết tính năng mới, sinh asset hay triage bug report).

---

## 2. Bạn đã làm thế nào

### Cách làm
- Xây dựng Skill [unity-webgl-code-review](../../../.agents/skills/unity-webgl-code-review/SKILL.md) đặt trong `.agents/skills/` của repo `A Dark World` để Antigravity tự phát hiện qua metadata (`name` + `description`) thay vì phải nhắc đường dẫn thủ công trong prompt như thói quen L1 cũ.
- Tách kiến thức chi tiết ra `references/webgl-and-unity6-checklist.md`, tách bước kiểm tra tĩnh xác định ra `scripts/check_static_bans.py`, và cố định khung đầu ra bằng `assets/review-report-template.md` để `SKILL.md` giữ gọn ở 4 bước thực thi.
- Tạo file C# mẫu chứa các lỗi cố ý ([CampfireBadSample.cs](./fixtures/CampfireBadSample.cs), đặt ngoài `Assets/` để Unity không compile), sau đó mở một cuộc hội thoại **New Chat** hoàn toàn sạch và gửi câu yêu cầu tự nhiên (không nhắc tên skill hay `.agents/skills`) để kiểm tra khả năng tự kích hoạt.

### Kết quả chạy thử
- **Kiểm tra script `check_static_bans.py` trên `CampfireBadSample.cs`:**
  - Script chạy thành công (exit code `1` khi phát hiện vi phạm) và bắt chính xác **4 lỗi tĩnh** theo từng dòng:
    - `CampfireBadSample.cs:15` `[MEDIUM][ASSET-01]` (`Resources.Load<Sprite>`)
    - `CampfireBadSample.cs:20` `[HIGH][INPUT-01]` (`Input.GetKeyDown(KeyCode.E)`)
    - `CampfireBadSample.cs:28` `[BLOCKER][WEBGL-02]` (`Thread.Sleep(2000)`)
    - `CampfireBadSample.cs:30` `[BLOCKER][WEBGL-01]` (`File.WriteAllText(...)`)
- **Kiểm tra agent tự kích hoạt skill ở New Chat:**
  - Khi gửi prompt tự nhiên ở New Chat mà không hề nhắc tên `SKILL.md` hay `.agents/skills`, Agent **tự động khớp `description` và nạp lần lượt đúng quy trình của skill**:
    1. Đọc `SKILL.md` (`L1-33`)
    2. Định vị `CampfireBadSample.cs`
    3. Đọc `references/webgl-and-unity6-checklist.md` (`L1-18`) và `assets/review-report-template.md` (`L1-15`)
    4. Đọc `CampfireBadSample.cs` (`L1-33`) và chạy `scripts/check_static_bans.py`
  - Ngoài 4 lỗi từ script quét tĩnh, Agent còn đối chiếu thêm checklist để phát hiện thêm lỗi semantic `CTX-04` (hardcode các hằng số cân bằng `fuel = 10`, delay `2000`, `100`, `+ 25` ở dòng 10 và 28–29), đồng thời phân tích đầy đủ 3 mục *Architecture & Decoupling Notes* đúng hệt template báo cáo.
  - Ảnh chụp chứng minh Agent tự kích hoạt skill: [Agent-skill-call-proof.png](./screenshots/Agent-skill-call-proof.png)

![Chứng minh Agent tự kích hoạt skill unity-webgl-code-review](./screenshots/Agent-skill-call-proof.png)

### Chỗ còn vướng & Mục chưa chắc
- **Lệch đường dẫn khi chạy ở workspace cha:** Trong câu test ở New Chat, khi truyền đường dẫn `Agentic/02-skill/...` theo thói quen, Agent lưu ý file thực tế nằm dưới `A Dark World/Agentic/02-skill/...` (do workspace đang mở thư mục cha `Agentic Practice - A Dark World` chứa `A Dark World`). Nhờ bước 1 trong `SKILL.md` yêu cầu định vị file rõ ràng nên Agent tự tìm đúng file mà không bị đoán nhầm.
