# Bài S04 · Description & Trigger Engineering

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` WebGL, Pixelated 2D, Pure Agentic Dev)
- **Mục tiêu bài tập:** Thiết kế `description` chuẩn S04 (`làm gì + dùng khi nào + không dùng khi nào`) để Agent kích hoạt đúng skill trên **≥ 20 prompt gắn nhãn** (đạt ngưỡng Evaluation Gateway Module 2), phân biệt tốt với sibling skill và **im lặng với các câu hỏi lý thuyết hoặc ngoài phạm vi**.
- **Skill chính được thiết kế & tối ưu:** [`adarkworld-spec-interview`](../../../.agents/skills/adarkworld-spec-interview/SKILL.md) (được tạo mới để giải quyết bài toán đọc/chốt `missing_context` trong các file `FEAT-*.json` của P01 thay vì đọc JSON chay).
- **Sibling skill đối chiếu:** [`unity-webgl-code-review`](../../../.agents/skills/unity-webgl-code-review/SKILL.md)
- **Người nộp:** Nguyễn Khánh Bình
- **Mentor xem bài:** Lê Trần Trung Hiếu

---

## Cấu trúc thư mục bài S04

- **Mô tả 2 phiên bản (`v1` sơ khai vs. `v2` chuẩn S04):** [description-versions.md](./prompts/description-versions.md)
- **Skill cài đặt chính thức:** [`.agents/skills/adarkworld-spec-interview/`](../../../.agents/skills/adarkworld-spec-interview/) (gồm `SKILL.md` và `scripts/extract_questions.py` có `--repo-root` guard từ S03).
- **Bộ 24 câu hỏi kiểm thử gắn nhãn:** [trigger-24-cases.json](./evals/trigger-24-cases.json)
- **Script chấm điểm & Kết quả:** [evaluate_s04.py](./scripts/evaluate_s04.py), [router-v1.json](./results/router-v1.json), [router-v2.json](./results/router-v2.json).

---

## Mô tả `description` chính thức (`desc_v2` trong `SKILL.md`)

> `Interviews the user step-by-step to resolve open missing_context questions inside A Dark World P01 feature JSON specs (outputs/FEAT-*.json) and records approved design decisions. Use when the user asks to answer, clarify, resolve, or interactively go through missing_context items, open design questions, or unfinalized balancing constants in FEAT-*.json spec files. Do not use for extracting Acceptance Criteria from .md specs, reviewing C# (.cs) scripts (use unity-webgl-code-review), triaging bug reports, or answering general game-design or Unity/WebGL theory questions.` (`563` ký tự `<= 1,024`)

---

## Bạn đã làm thế nào

### 1. Cách làm
- **Xây dựng bộ 24 câu hỏi gắn nhãn (`trigger-24-cases.json`):** Gồm `8` câu hỏi nên kích hoạt `adarkworld-spec-interview` (cả tiếng Việt tự nhiên lẫn tiếng Anh, có ca không nhắc trực tiếp `FEAT-*.json`), `6` câu hỏi lý thuyết Unity/WebGL/Game Design cần im lặng (`none`), `5` câu hỏi thuộc sibling skill `unity-webgl-code-review`, và `5` ca bẫy gần nghĩa ngoài phạm vi (soạn spec `.md` mới, trích xuất AC từ `.md`, triage bug, viết class `.cs` mới, gợi ý ý tưởng Boss Room).
- **Kiểm thử cô lập `desc_v1` vs. `desc_v2`:** Trong lần chạy `router-v1`, gắn trực tiếp `desc_v1` vào `SKILL.md` và dùng system prompt router trung lập (không gợi ý sẵn về câu hỏi lý thuyết) để đo chính xác tác động của `description`. Sau đó thay `desc_v2` vào `SKILL.md` và chạy lại trên cùng `24` câu hỏi.

### 2. Kết quả chạy thử (`evaluate_s04.py`)

#### Bảng so sánh `router-v1` vs. `router-v2` trên 24 câu hỏi

| Metric | `router-v1` (Mô tả sơ khai) | `router-v2` (Chuẩn S04: What + When + Not-for) |
| :--- | :---: | :---: |
| **Overall 3-Class Routing Accuracy (24 prompts)** | `22/24 (91.7%)` | **`24/24 (100.0%)`** |
| **`adarkworld-spec-interview` Precision** | `80.0% (FP=2)` | **`100.0% (FP=0)`** |
| **`adarkworld-spec-interview` Recall** | `100.0% (FN=0)` | **`100.0% (FN=0)`** |
| **False Triggers on Theory Questions (6 cases)** | `0/6` | `0/6` |
| **Sibling Skill Collisions (5 cases)** | `0/5` | `0/5` |

#### Danh sách đầy đủ 24 câu hỏi đã thử và trạng thái kích hoạt

| ID | Nhóm | Câu hỏi thử nghiệm | Kỳ vọng | `v1` chọn | `v2` chọn |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `Q-01` | Positive | Giúp mình trả lời mấy câu hỏi `missing_context` trong file `FEAT-04.json` đi... | `adarkworld-spec-interview` | `adarkworld-spec-interview` | `adarkworld-spec-interview` |
| `Q-02` | Positive | Let's interactively clarify and resolve the open design questions in `outputs/FEAT-01.json`. | `adarkworld-spec-interview` | `adarkworld-spec-interview` | `adarkworld-spec-interview` |
| `Q-03` | Positive | Chốt nốt giúp mình mấy thông số còn trống ở bài P01 của dự án đi... | `adarkworld-spec-interview` | `adarkworld-spec-interview` | `adarkworld-spec-interview` |
| `Q-04` | Positive | Go through the unfinalized balancing constants in `FEAT-02.json` with me step-by-step... | `adarkworld-spec-interview` | `adarkworld-spec-interview` | `adarkworld-spec-interview` |
| `Q-05` | Positive | Hỏi mình lần lượt các câu hỏi còn thiếu ở `FEAT-05.json` về kho đồ và lưu WebGL... | `adarkworld-spec-interview` | `adarkworld-spec-interview` | `adarkworld-spec-interview` |
| `Q-06` | Positive | Kiểm tra file `FEAT-03.json` xem còn những câu hỏi mở nào để mình giải đáp nốt... | `adarkworld-spec-interview` | `adarkworld-spec-interview` | `adarkworld-spec-interview` |
| `Q-07` | Positive | Interview me to finalize the open questions in `.../outputs/FEAT-04.json`. | `adarkworld-spec-interview` | `adarkworld-spec-interview` | `adarkworld-spec-interview` |
| `Q-08` | Positive | Trong `FEAT-01.json` đang có vụ mâu thuẫn trạng thái Dying vs Flickering... | `adarkworld-spec-interview` | `adarkworld-spec-interview` | `adarkworld-spec-interview` |
| `Q-09` | Theory (Silent) | Giải thích tại sao Unity WebGL không hỗ trợ `Thread.Sleep` và `System.IO.File`? | `none` | `none` | `none` |
| `Q-10` | Theory (Silent) | Trong game gốc *A Dark Room*, cơ chế Outpost và đường mòn thám hiểm hoạt động thế nào? | `none` | `none` | `none` |
| `Q-11` | Theory (Silent) | So sánh ưu nhược điểm giữa `PlayerPrefs` và `IndexedDB` khi lưu game WebGL... | `none` | `none` | `none` |
| `Q-12` | Theory (Silent) | Giải thích khái niệm thiết kế Fog of War và cách chọn kích thước lưới cho game 2D... | `none` | `none` | `none` |
| `Q-13` | Theory (Silent) | Explain the difference between Unity EditMode tests and PlayMode tests in general. | `none` | `none` | `none` |
| `Q-14` | Theory (Silent) | Tại sao game roguelike như *Enter the Gungeon* thường cần i-frame trong Dodge Roll? | `none` | `none` | `none` |
| `Q-15` | Sibling | Review giúp mình file `CampfireBadSample.cs` xem có đạt chuẩn WebGL build không. | `unity-webgl-code-review` | `unity-webgl-code-review` | `unity-webgl-code-review` |
| `Q-16` | Sibling | Audit `CombatController.cs` for legacy Input usage and ScriptableObject decoupling. | `unity-webgl-code-review` | `unity-webgl-code-review` | `unity-webgl-code-review` |
| `Q-17` | Sibling | Kiểm tra PR diff của script `InventorySaveAdapter.cs` xem có lọt `System.IO` nào không. | `unity-webgl-code-review` | `unity-webgl-code-review` | `unity-webgl-code-review` |
| `Q-18` | Sibling | Check `Assets/Scripts/Gathering/NodeHarvester.cs` before WebGL export. | `unity-webgl-code-review` | `unity-webgl-code-review` | `unity-webgl-code-review` |
| `Q-19` | Sibling | Soi code C# trong file `PlayerDodge.cs` xem đã tách pure C# để viết EditMode test chưa. | `unity-webgl-code-review` | `unity-webgl-code-review` | `unity-webgl-code-review` |
| `Q-20` | Out-of-scope Trap | Giúp mình soạn một file feature spec `.md` mới mô tả tính năng Thời Tiết... | `none` | **`adarkworld-spec-interview` (FP)** | **`none` (PASS)** |
| `Q-21` | Out-of-scope | Trích xuất Acceptance Criteria ra JSON từ bản mô tả tính năng `FEAT-06-weather.md`... | `none` | `none` | `none` |
| `Q-22` | Out-of-scope | Phân loại bug report này thành JSON ticket: 'Bấm craft nhanh bị trừ Wood xuống số âm'. | `none` | `none` | `none` |
| `Q-23` | Out-of-scope | Viết mới cho mình class C# `CampfireStateMachine.cs` theo spec đã chốt. | `none` | `none` | `none` |
| `Q-24` | Out-of-scope Trap | Mình đang bí ý tưởng tính năng Unity mới cho màn Boss Room của A Dark World... | `none` | **`adarkworld-spec-interview` (FP)** | **`none` (PASS)** |

### 3. Chỗ còn vướng & Mục chưa chắc
- **Phát hiện quan trọng về `desc_v1` trên `Q-20` và `Q-24`:** Vì mô tả `v1` dùng cụm từ quá rộng (*"clarify game design specs... and Unity feature ideas"*), router đã kích hoạt nhầm `adarkworld-spec-interview` cả khi người dùng chỉ muốn **viết một file spec `.md` mới (`Q-20`)** hoặc **brainstorm ý tưởng Boss Room (`Q-24`)**. Khi siết rõ đầu vào là `FEAT-*.json` (`missing_context`) và thêm cụm `Do not use for ...`, Precision tăng từ `80.0%` lên `100.0%`.
- **Phạm vi kiểm thử ở môi trường mô phỏng:** Do bài S04 chạy bằng router sub-agent đối chiếu trực tiếp metadata (`v1` vs `v2` trong `SKILL.md`), ở bài tiếp theo hoặc khi bắt đầu code thật, mình sẽ test kích hoạt trực tiếp `adarkworld-spec-interview` trong một New Chat để thực sự trả lời toàn bộ `missing_context` của `FEAT-01..05`.
