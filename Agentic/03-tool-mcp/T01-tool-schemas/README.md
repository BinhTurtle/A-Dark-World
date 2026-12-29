# Bài T01 · Tool Schemas

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` WebGL, Pixelated 2D, Pure Agentic Dev)
- **Mục tiêu bài tập:** Thiết kế định nghĩa Tool & JSON Schema chặt chẽ sao cho **Model đề xuất tool và tham số, Host kiểm tra schema trước khi chạy**, và khi tham số sai thì trả về `isError: true` kèm lý do/hướng sửa để Model tự sửa được ở lượt kế tiếp.
- **Link code định nghĩa Tool & Host Validator:**
  - Schema định nghĩa 2 tool (`inputSchema`): [tools-schema.json](./schemas/tools-schema.json)
  - Bộ kiểm tra schema của Host (`isError: true` + `fix_hint`): [host_validator.py](./src/host_validator.py)
  - Bộ xử lý & tra cứu Spec *A Dark World*: [adarkworld_spec_tools.py](./src/adarkworld_spec_tools.py)
- **Log chạy thực tế & Kiểm thử:**
  - Script kiểm thử & dispatcher CLI: [run_t01_tool_demo.py](./scripts/run_t01_tool_demo.py)
  - Log 8 ca gọi đúng/sai của Host: [t01-host-log.txt](./results/t01-host-log.txt) · [t01-host-tests.json](./results/t01-host-tests.json)
  - Trace thật Model (`flash`) tự sửa sau `isError`: [t01-model-recovery-trace.json](./results/t01-model-recovery-trace.json)

---

## Thiết kế 2 Tool Schema cho *A Dark World*

| Tool Name | Nhiệm vụ | Ràng buộc Schema (`inputSchema`) | Trường hợp trả `isError: true` điển hình |
| :--- | :--- | :--- | :--- |
| **`get_feature_spec_status`** | Tra cứu trạng thái, Acceptance Criteria (`AC-*`) và `missing_context` của `FEAT-01..05` (tương đương bài mẫu tra trạng thái issue) | • `feature_id` *(bắt buộc)*: enum `FEAT-01..FEAT-05`<br>• `section` *(tùy chọn, default `"all"`)*: enum `summary \| acceptance_criteria \| missing_context \| all`<br>• `verification_method` *(tùy chọn)*: enum `unity_editmode_test \| unity_playmode_test \| webgl_manual_check`<br>• `additionalProperties: false` | Truyền `feature_id: "campfire"` (`ENUM_VIOLATION`), thêm tham số lạ `priority: "P0"` (`UNKNOWN_PROPERTIES`), thiếu `feature_id` (`MISSING_REQUIRED_FIELD`), hoặc ghép `section="summary"` với `verification_method` (`INCOMPATIBLE_ARGUMENTS`). |
| **`check_ac_test_readiness`** | Kiểm tra 1 `AC-XX` đã sẵn sàng viết assert Unity EditMode/PlayMode hay còn bị chặn bởi `missing_context` chưa chốt ở S05 | • `feature_id` *(bắt buộc)*: enum `FEAT-01..FEAT-05`<br>• `ac_id` *(bắt buộc)*: regex `^AC-\d{2}$`<br>• `additionalProperties: false` | Sai format `ac_id: "AC-1"` (`PATTERN_MISMATCH`) hoặc gọi mã vượt phạm vi `AC-99` (`AC_NOT_FOUND` kèm `fix_hint` dải hợp lệ `AC-01..AC-12`). |

---

## Bạn đã làm thế nào

### 1. Cách làm
1. **Tách rõ lớp Model đề xuất vs. Host kiểm định:** Tạo [tools-schema.json](./schemas/tools-schema.json) với `additionalProperties: false`, `required`, `enum`, `pattern` và `description` rõ ràng. Mọi lời gọi đều phải đi qua `validate_tool_arguments()` trong [host_validator.py](./src/host_validator.py) **trước khi** handler [adarkworld_spec_tools.py](./src/adarkworld_spec_tools.py) chạm vào file JSON của dự án.
2. **Tái sử dụng logic S07 (`topic_mapper.py`):** `check_ac_test_readiness` import trực tiếp [`topic_mapper.py`](../../../.agents/skills/adarkworld-unity-test-gen/scripts/topic_mapper.py) thay vì copy lại code đối chiếu `missing_context`.
3. **Chuẩn hóa phản hồi lỗi `isError: true`:** Mọi lỗi schema hoặc lỗi ngữ nghĩa đều trả cấu trúc MCP (`isError: true`, `error_code`, `invalid_field`, `expected`, `fix_hint`) giúp Model sửa đúng ngay ở lượt kế tiếp.
4. **Kiểm chứng cả suite tự động lẫn Model thật:** Chạy 8 ca unit trên Host, sau đó gọi 1 subagent `flash` với câu hỏi lắt léo (`"Kiểm tra trạng thái tính năng campfire (filter priority=P0) và xem AC-99 của nó sẵn sàng test chưa"`), chấm lượt 1 qua `run_t01_tool_demo.py --call`, trả `isError: true` về cho subagent và kiểm chứng lượt 2 subagent tự sửa đúng tham số.

### 2. Kết quả chạy thử thực tế

#### A. Bộ 8 ca kiểm thử Host (`run_t01_tool_demo.py` → `8/8 PASS`)
```text
[PASS] VALID-01:get_feature_spec_status(FEAT-01,EditMode) -> isError=False
[PASS] VALID-02:check_ac_test_readiness(FEAT-01,AC-02) -> isError=False
[PASS] VALID-03:check_ac_test_readiness(FEAT-01,AC-03) -> isError=False
[PASS] ERROR-01:unknown_property(priority) -> isError=True, error_code=UNKNOWN_PROPERTIES
[PASS] ERROR-02:enum_violation(campfire) -> isError=True, error_code=ENUM_VIOLATION
[PASS] ERROR-03:missing_required(feature_id) -> isError=True, error_code=MISSING_REQUIRED_FIELD
[PASS] ERROR-04:pattern_mismatch(AC-1) -> isError=True, error_code=PATTERN_MISMATCH
[PASS] ERROR-05:ac_not_found(AC-99) -> isError=True, error_code=AC_NOT_FOUND

Summary: 8/8 T01 host schema & execution checks passed.
```

#### B. Log 1 lần trả lỗi & 1 lần gọi đúng thật với Model (`t01-model-recovery-trace.json`)
- **Lượt 1 — Model đề xuất sai schema:**
  - `{"tool": "get_feature_spec_status", "arguments": {"feature_id": "campfire"}}`
  - `{"tool": "check_ac_test_readiness", "arguments": {"feature_id": "campfire", "ac_id": "AC-99"}}`
- **Host từ chối trước khi chạy (`isError: true`):**
  - Trả `error_code: "ENUM_VIOLATION"`, `invalid_field: "feature_id"`, `expected: ["FEAT-01", "FEAT-02", "FEAT-03", "FEAT-04", "FEAT-05"]`, `fix_hint: "Retry with 'feature_id' set to one of: ['FEAT-01', 'FEAT-02', 'FEAT-03', 'FEAT-04', 'FEAT-05']."`
- **Lượt 2 — Model tự sửa từ `fix_hint` và gọi thành công (`isError: false`):**
  - Model đổi từ `"campfire"` sang các mã `FEAT-01..FEAT-05` hợp lệ; khi Host thực thi `{"tool": "get_feature_spec_status", "arguments": {"feature_id": "FEAT-01"}}` (`exit=0`), trả `isError: false` với `12` Acceptance Criteria và `6` topic `missing_context` của `FEAT-01` (*Ngọn Lửa & Trại Sinh Tồn*).

### 3. Chỗ còn vướng & Mục chưa chắc
- **Giới hạn JSON Schema subset tự viết:** `host_validator.py` cài đặt gọn nhẹ các từ khóa cần dùng (`type`, `enum`, `pattern`, `required`, `additionalProperties`, `default`) bằng Python stdlib (do máy chưa cài `jsonschema`); nếu schema phức tạp hơn (nested `oneOf`/`allOf`) về sau cần dùng thư viện `jsonschema` hoặc Pydantic.
