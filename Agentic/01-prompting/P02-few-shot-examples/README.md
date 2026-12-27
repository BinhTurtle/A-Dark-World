# Bài P02 · Few-shot Examples

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` WebGL, Pixelated 2D, Pure Agentic Dev)
- **Mục tiêu bài tập:** Dùng ví dụ (`3–5` `<example>` đa dạng, tách khỏi `<instructions>`) để ổn định phân loại & định dạng output; so sánh ít nhất 2 phiên bản prompt trên **cùng một tập Holdout cố định**.
- **Bài toán áp dụng:** **Phân loại Bug Report (QA Triage)** cho quy trình Pure Agentic Dev — định tuyến đúng `module`, `bug_type`, `severity`, `fix_owner` (`ai_coding_agent`, `human_design_decision`, `human_asset_replacement`, `needs_more_info`) và `needs_triage_info`.
- **Người nộp:** Nguyễn Khánh Bình
- **Mentor xem bài:** Lê Trần Trung Hiếu

---

## Cấu trúc thư mục bài P02

- **Prompts (3 phiên bản so sánh trên cùng Holdout):**
  - [v1-zero-shot.md](./prompts/v1-zero-shot.md): Baseline theo chuẩn P01, chưa có `<example>`.
  - [v2-few-shot.md](./prompts/v2-few-shot.md): Bổ sung 4 `<example>` (`EX-01..EX-04`: `high`, `critical`, `low`, `unknown`).
  - [v3-few-shot-refined.md](./prompts/v3-few-shot-refined.md): Tinh chỉnh thành **5 `<example>` đa dạng** (`EX-01..EX-05`, bổ sung `medium` và `design_ambiguity`) + tiêu chuẩn phân biệt `severity` trong `<project_context>`.
- [bug-triage.schema.json](./schema/bug-triage.schema.json): JSON Schema kiểm chứng cấu trúc output.
- [holdout-cases.json](./holdout/holdout-cases.json): Tập **10 Bug Report Holdout cố định** (chưa từng xuất hiện trong `<examples>`, gồm 20% ca cần hỏi/chưa rõ thiết kế `BUG-05`, `BUG-10`).
- [evaluate_versions.py](./scripts/evaluate_versions.py): Script Python 3.12 thuần chấm điểm Schema Valid & Exact-Match theo từng trường giữa `v1`, `v2`, `v3`.
- [results/](./results): Toàn bộ 30 JSON output thực tế của `v1/`, `v2/`, `v3/`.

---

## Bạn đã làm thế nào

### 1. Cách làm
- **Thiết kế schema có suy luận trước khi phân loại:** Thứ tự trường trong JSON đặt `source_evidence` (trích nguyên văn) → `rationale` (lập luận ngắn) → `module` / `bug_type` / `severity` / `fix_owner` / `needs_triage_info`. Cách này tận dụng kỹ thuật *step-by-step reasoning* của P02 để model tự kiểm chứng lý do trước khi chốt nhãn.
- **Tách `<examples>` khỏi `<instructions>` bằng thẻ XML:** Các ví dụ mẫu sử dụng `BUG-00` (tình huống giả lập độc lập, không trùng với `BUG-01..BUG-10` trong tập Holdout) và khớp hệt format JSON output cần nhận.
- **Chạy thử độc lập không lẫn ngữ cảnh:** Mỗi cặp `(version, BUG-XX)` (tổng 30 lần chạy: 10 cho `v1`, 10 cho `v2`, 10 cho `v3`) được chạy bằng sub-agent cô lập hoàn toàn (`p02-triage-runner`) và chấm điểm tự động bằng `evaluate_versions.py` trên **tập Holdout giữ nguyên không sửa đổi**.

### 2. Kết quả chạy thử & Bảng so sánh 3 phiên bản

Chạy `python Agentic/01-prompting/P02-few-shot-examples/scripts/evaluate_versions.py --versions v1 v2 v3`:

| Metric | v1 (Zero-shot) | v2 (4 Examples) | v3 (5 Examples + Rubric) |
| :--- | :---: | :---: | :---: |
| **Schema Valid** | `10/10 (100%)` | `10/10 (100%)` | `10/10 (100%)` |
| **Exact All 5 Labels** | `6/10 (60%)` | `6/10 (60%)` | **`9/10 (90%)`** |
| `module` Accuracy | `9/10 (90%)` | `9/10 (90%)` | **`10/10 (100%)`** |
| `bug_type` Accuracy | `10/10 (100%)` | `10/10 (100%)` | `10/10 (100%)` |
| `severity` Accuracy | `7/10 (70%)` | `7/10 (70%)` | **`9/10 (90%)`** |
| `fix_owner` Accuracy | `10/10 (100%)` | `10/10 (100%)` | `10/10 (100%)` |
| `needs_triage_info` Accuracy | `9/10 (90%)` | `9/10 (90%)` | **`10/10 (100%)`** |

**Phân tích từng ca lệch nhãn:**
- **`v1` → `v2` (dậm chân tại `60%`):** Là phát hiện thực tế rất đáng chú ý — chỉ thêm 4 ví dụ (`high`, `critical`, `low`, `unknown`) **không giúp tăng điểm** vì tập ví dụ của `v2` bỏ sót đúng 2 ranh giới gây lỗi trên Holdout: (1) chưa có ví dụ phân biệt `medium` vs `high` (`BUG-01`, `BUG-02`, `BUG-04`), và (2) chưa có ví dụ cho `design_ambiguity` (`BUG-05` bị gắn `module: "unknown"` và `needs_triage_info: false`).
- **`v2` → `v3` (tăng từ `60%` lên `90%`):** Khi bổ sung `EX-03` (`medium`), `EX-05` (`design_ambiguity` giữ đúng module nguồn + `needs_triage_info: true`) và chuẩn hóa tiêu chí `severity` trong `<project_context>`, `v3` sửa đúng hoàn toàn `BUG-02`, `BUG-04` và `BUG-05`, đạt **+30%** so với `v1` và `v2` trên tập Holdout giữ nguyên.

### 3. Chỗ còn vướng & Mục chưa chắc
- **Tranh luận nhãn `severity` ở `BUG-01` (ca duy nhất `v3` chưa khớp Holdout):** Cả 3 phiên bản `v1`, `v2`, `v3` đều chấm `BUG-01` (*"lửa tụt rồi nhóm lại gây lặp Event Log và spawn thêm NPC thứ hai"*) là `high` thay vì `medium` như nhãn gốc trong Holdout. Lý do hợp lý là việc spawn trùng NPC thực sự có thể làm hỏng trạng thái camp. Đây là ví dụ cho thấy ở thực tế dự án, nhãn `severity` cần được team thống nhất tiêu chí rõ ràng ngay từ đầu thay vì ép model đoán theo cảm tính.
