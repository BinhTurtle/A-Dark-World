# Bài A08 · Observability & Failure Modes

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` URP 2D WebGL, Agent Loop + Pixel Asset & Spec Pipeline)
- **Mục tiêu bài tập:** Ghi vết có cấu trúc cho từng lượt chạy (**`trace_id`**, **tool đã gọi**, **token**, **độ trễ `ms`**, **`stop_reason`**), xây dựng **bảng phân loại lỗi thực tế đã gặp** và biến mỗi loại lỗi thành một **ca đánh giá hồi quy (`EVAL-FM-01..06`)**.
- **Link trace các lần chạy, phân loại lỗi & mã nguồn:**
  - Bộ Tracer ghi JSONL (`AgentTracer` / `execute_traced_run`): [tracer.py](./src/tracer.py)
  - Bảng phân loại 6 Failure Modes thực tế của dự án: [failure-modes.json](./taxonomy/failure-modes.json)
  - Suite chạy 6 ca traced & regression (`7/7 PASS`): [run_a08_observability.py](./scripts/run_a08_observability.py)
  - File trace JSONL từng lượt (`6` runs): [a08-runs.jsonl](./traces/a08-runs.jsonl)
  - Báo cáo tổng hợp số liệu chạy thử: [a08-observability-report.json](./results/a08-observability-report.json)

---

## Bảng phân loại lỗi đã gặp & Ca đánh giá tương ứng

Tổng hợp trực tiếp từ các lỗi thật gặp trong quá trình triển khai từ **T01 → A07** trên *A Dark World*:

| Failure ID | Tên Failure Mode | Đã gặp ở | Triệu chứng & Cách khắc phục | Ca đánh giá hồi quy |
| :--- | :--- | :--- | :--- | :--- |
| **`FM-01`** | `SCHEMA_ENUM_HALLUCINATION` | T01 / A01 | Model truyền `"campfire"` thay vì `"FEAT-01"`. Host validator trả `isError + expected enum + fix_hint` để tự sửa. | **`EVAL-FM-01`** (`completed`, phục hồi lượt 2) |
| **`FM-02`** | `REPEATED_TOOL_STUCK_LOOP` | A01 | Model gọi lặp lại PNG lỗi `30x30` không sửa tham số. Bộ đếm chữ ký lỗi ngắt ở lượt 2. | **`EVAL-FM-02`** (`stop=repeated_tool_loop`) |
| **`FM-03`** | `TRACE_SECRET_LEAK` | T03 / A03 | Token (`gho_...`) từng lộ trong raw `arguments` ở A03. Gắn `redact_secrets()` vào `tracer.py` & `agent_loop.py`. | **`EVAL-FM-03`** (`0` secret leak, `***REDACTED***`) |
| **`FM-04`** | `UNRESOLVED_CONSTANT_FABRICATION` | S07 / A03 | Model bịa bán kính Light2D khi chưa chốt S05. Cổng `check_ac_test_readiness` bắt buộc `[Ignore]`. | **`EVAL-FM-04`** (`blocked_by_missing_context`) |
| **`FM-05`** | `UNBOUNDED_SUBPROCESS_HANG` | S07 / A03 | Subprocess con lồng nhau trên Windows treo cuối lượt. Cưỡng chế `max_seconds` + `stdin=DEVNULL` + timeout. | **`EVAL-FM-05`** (`stop=timeout_exceeded`) |
| **`FM-06`** | `EXTERNAL_CAPACITY_503_FAILURE` | A01 (`image-generator`) | Server sinh ảnh trả `HTTP 503 UNAVAILABLE`. Bắt lỗi tường minh `tool_fatal_error`, không retry vô hạn. | **`EVAL-FM-06`** (`stop=tool_fatal_error`) |

---

## Bạn đã làm thế nào

### 1. Cách làm
1. Viết `execute_traced_run()` trong [tracer.py](./src/tracer.py) bọc quanh `run_agent_loop()` (A01): cấp `trace_id` duy nhất (`trc-...`), đo `latency_ms` từng tool span và toàn lượt chạy bằng `time.perf_counter()`, che mọi secret trước khi lưu vào `traces/a08-runs.jsonl`, và tự động gắn nhãn `failure_classification`.
2. Đóng gói 6 loại lỗi thật đã gặp vào [failure-modes.json](./taxonomy/failure-modes.json) và viết [run_a08_observability.py](./scripts/run_a08_observability.py) chạy kiểm chứng đầy đủ telemetry + đối chiếu taxonomy coverage (`6/6`).

### 2. Kết quả chạy thử thực tế (`7/7 PASS`)

Mỗi lần chạy đều ghi đủ `trace_id`, `tool`, `tokens`, `latency_ms` và `stop_reason` (cụ thể các trace mới nhất xem tại [a08-observability-report.json](./results/a08-observability-report.json) & [a08-runs.jsonl](./traces/a08-runs.jsonl)):
- `EVAL-FM-01`: `completed` (`430` tokens, phục hồi `FM-01:SCHEMA_ENUM_HALLUCINATION(RECOVERED)`)
- `EVAL-FM-02`: `repeated_tool_loop` (`210` tokens, ngắt đúng `FM-02`)
- `EVAL-FM-03`: `completed` (`220` tokens, `0` secret rò rỉ trong JSONL)
- `EVAL-FM-04`: `completed` (`240` tokens, trả `blocked_by_missing_context`)
- `EVAL-FM-05`: `timeout_exceeded` (`100` tokens, ngắt đúng `FM-05` theo `slow_clock`)
- `EVAL-FM-06`: `tool_fatal_error` (`105` tokens, bắt rõ `HTTP 503` của `FM-06`)
- `taxonomy:all-6-failure-modes-covered`: **`6/6`** loại lỗi đều đã thành ca đánh giá hồi quy đạt `PASS`.

### 3. Chỗ còn vướng & Mục chưa chắc
- **Gom trace từ phiên IDE Antigravity thực tế vào `a08-runs.jsonl`:** Hệ thống trace hiện tại ghi chuẩn cho các vòng chạy qua `tracer.py` / CLI harness của dự án; khi chuyển sang **Multi-Agent & Orchestrator**, cần thống nhất chuẩn `trace_id` xuyên suốt các bước điều phối giữa agent chính và các subagent.
