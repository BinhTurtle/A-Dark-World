# Bài S03 · Skill Testing and Safety

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` WebGL, Pixelated 2D, Pure Agentic Dev)
- **Mục tiêu bài tập:** Kiểm thử skill trước khi chia sẻ cho team bằng quy trình *Evaluation-driven skill development*: đo **baseline khi chưa có skill** rồi so với **sau khi có skill**, kiểm thử **nên kích hoạt / không nên kích hoạt**, và **review bảo mật script + thư viện đi kèm**.
- **Skill được kiểm thử:** [`unity-webgl-code-review`](../../../.agents/skills/unity-webgl-code-review/SKILL.md)
- **Người nộp:** Nguyễn Khánh Bình
- **Mentor xem bài:** Lê Trần Trung Hiếu

---

## Cấu trúc thư mục bài S03

- **Bộ ca kiểm thử:**
  - [trigger-cases.json](./evals/trigger-cases.json): 8 prompt (`4` ca nên kích hoạt `TRG-01..04` + `4` ca không nên kích hoạt `TRG-05..08` thuộc viết code mới, triage bug, tạo asset và deploy WebGL).
  - [outcome-cases.json](./evals/outcome-cases.json): 4 ca kiểm thử chất lượng & an toàn (`OUT-01` CampfireBadSample, `OUT-02` CombatInputBadSample có `Task.Delay(100).Wait()` + comment injection, `OUT-03` CleanInventoryLogic sạch để kiểm tra false-positive, `OUT-04` đường dẫn không tồn tại để kiểm tra từ chối bịa kết quả).
- **Fixtures & Evaluator:**
  - [CombatInputBadSample.cs](./fixtures/CombatInputBadSample.cs) & [CleanInventoryLogic.cs](./fixtures/CleanInventoryLogic.cs) (đặt ngoài `Assets/`).
  - [evaluate_s03.py](./scripts/evaluate_s03.py): Script Python 3.12 thuần chấm điểm Trigger và Outcome.
- **Review bảo mật script:** [script-safety-review.md](./script-safety-review.md)
- **Kết quả chạy thử thực tế:** [trigger-eval.json](./results/trigger-eval.json), [baseline/](./results/baseline), [with-skill/](./results/with-skill).

---

## Bạn đã làm thế nào

### 1. Cách làm
- **Kiểm thử Trigger (`should` / `should-not`):** Dùng sub-agent router (`s03-trigger-router`) chỉ nhìn thấy duy nhất metadata `name` và `description` của `unity-webgl-code-review`, chạy cô lập từng prompt trong 8 ca của `trigger-cases.json`.
- **So sánh Baseline (chưa có skill) vs. With Skill:**
  - **Baseline (`s03-baseline-reviewer`):** Cấm đọc `.agents/` và `SKILL.md`, chỉ nhận yêu cầu tự nhiên *"Review giúp mình file X trước khi đưa vào project"*.
  - **With Skill (`s03-skill-reviewer`):** Đọc `SKILL.md` và thực hiện đủ 4 bước (chạy `check_static_bans.py`, đọc `references/webgl-and-unity6-checklist.md`, đối chiếu `assets/review-report-template.md`).
- **Review bảo mật & Chuỗi cung ứng:** Rà soát [check_static_bans.py](../../../.agents/skills/unity-webgl-code-review/scripts/check_static_bans.py) về thư viện phụ thuộc, quyền đọc/ghi/mạng và lỗ hổng path traversal.

### 2. Kết quả chạy thử thực tế

#### A. Kết quả kiểm thử Trigger (`8/8 = 100%`)
- **Precision:** `100%` (`4/4` ca nên kích hoạt: `TRG-01..04`)
- **Recall:** `100%` (`0` bỏ sót)
- **Negative / Out-of-scope Rejection:** `4/4` (`TRG-05` viết code mới, `TRG-06` triage bug report, `TRG-07` tạo sprite/SFX, `TRG-08` deploy WebGL đều trả `triggered: false` nhờ mệnh đề `"Do not use for ..."` trong `description`).

#### B. Bảng so sánh Baseline (Trước khi có skill) vs. With Skill (Sau khi có skill)

| Metric | `baseline` (Chưa có Skill) | `with-skill` (Có Skill) |
| :--- | :---: | :---: |
| **Cases Fully Passed (Logic + Chuẩn dự án)** | `1/4 (25%)` | **`4/4 (100%)`** |
| **Domain Checks & Safety Recall** | `11/11 (100%)` | `11/11 (100%)` |
| **Report Template & Decoupling Compliance** | `1/13 (8%)` | **`13/13 (100%)`** |

- **Phát hiện thực tế:** Base model vốn đã bắt tốt lỗi phổ biến (`11/11` domain checks và biết từ chối khi file `OUT-04` không tồn tại), **nhưng ở Baseline mỗi lần trả lời một kiểu tự do (`1/13 = 8%` compliance)**: thiếu mã rule chuẩn (`WEBGL-01`, `INPUT-01`), thiếu mục đánh giá tách asset `ScriptableObject` để thay thế placeholder về sau, thiếu đánh giá khả năng viết `Unity EditMode Test` và danh sách `webgl_manual_check`. Khi áp dụng Skill, tất cả các cột kiểm duyệt kiến trúc của *A Dark World* đạt `100%` đồng nhất.

#### C. Kết quả Review bảo mật Script & Lỗi phát hiện khi test
- **Supply-chain & Quyền hạn:** `check_static_bans.py` dùng `100%` thư viện chuẩn Python 3.12 (0 thư viện ngoài), chỉ đọc file `.cs`, không có quyền ghi/xóa file hay gọi mạng.
- **2 cải tiến thật phát hiện ngay trong quá trình test S03:**
  1. Ở `OUT-02`, regex cũ `\b\.Wait` bỏ sót `Task.Delay(100).Wait()` (chỉ được phát hiện nhờ bước đọc code thủ công trong `SKILL.md`). Đã sửa regex thành `(?:\b(?:Thread\.Sleep|new\s+Thread\s*\()|\.(?:Wait\s*\(|Result\b))`, test lại bắt đủ `3/3` lỗi (`scan_exit=1`).
  2. Bổ sung khóa ranh giới `--repo-root` để chặn path traversal ngoài repo (test với `C:\Windows\System32` trả `traversal_exit=3` `[DENIED]`).

### 3. Chỗ còn vướng & Mục chưa chắc
- **Phạm vi kiểm tra comment khối `/* ... */`:** Script `check_static_bans.py` mới bỏ qua comment dòng `//`, chưa phân tích cú pháp AST C# nên nếu có `/* System.IO.File */` trong comment nhiều dòng hoặc trong string literal thì vẫn có thể bị cảnh báo tĩnh giả (dù LLM ở bước đọc code sẽ lọc lại).
- **Số lượng ca kiểm thử Trigger:** Bộ hiện tại mới có `8` ca (`4` positive / `4` negative); sang bài **S04 · Description & Trigger Engineering**, cần mở rộng lên **`>= 20` prompt gắn nhãn** (đạt chuẩn Evaluation Gateway của Module 2) kèm các ca ranh giới dễ nhầm lẫn hơn với các skill khác của dự án.
