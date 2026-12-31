# O02 · Retries & Budgets (`A Dark World`)

> **Bài tập:** O02 — Retries & Budgets (Nhóm 6 · Orchestrator)  
> **Người nộp:** Nguyễn Khánh Bình (`@BinhTurtle`)  
> **Mentor duyệt:** Lê Trần Trung Hiếu

## Link bài làm

- **Code xử lý retry, backoff, idempotency & ngân sách:** [`src/retry_budget_executor.py`](./src/retry_budget_executor.py)
- **Script kiểm thử tự động (4 kịch bản lỗi & ngân sách):** [`scripts/test_o02_retries_budgets.py`](./scripts/test_o02_retries_budgets.py)
- **Log chạy thực tế khi tool lỗi & hết ngân sách:** [`results/o02-retry-budget-log.json`](./results/o02-retry-budget-log.json)

---

## Bạn đã làm thế nào

### 1. Phân loại lỗi Tạm thời (`TRANSIENT`) vs Vĩnh viễn (`PERMANENT`)

Trong [`src/retry_budget_executor.py`](./src/retry_budget_executor.py), mọi ngoại lệ từ tool được gói vào `ToolCallError(kind: ErrorKind, code: str, message: str)` với 2 nhóm xử lý dứt khoát trong `execute_step_with_retry`:

| Loại lỗi (`ErrorKind`) | Ví dụ gặp phải ở *A Dark World* | Chính sách trong `execute_step_with_retry` | Lý do |
| :--- | :--- | :--- | :--- |
| `TRANSIENT` (`transient`) | `HTTP_503` (capacity của `image-generator`), `ACK_TIMEOUT` (mạng rớt sau khi đã ghi) | Retry tối đa `policy.max_retries` (mặc định `3`) với **exponential backoff** `base_backoff_seconds * (backoff_multiplier ** attempt)` | Sự cố tạm thời có thể tự hồi phục sau vài nhịp chờ ngắn |
| `PERMANENT` (`permanent`) | `ENUM_VIOLATION` (`Invalid feature_id 'campfire'`), `403`, sai schema bắt buộc | **Dừng ngay ở lần thử 1** (`stop_reason = "permanent_error_no_retry"`, `backoffs_seconds = []`) | Retry cùng input không thể sửa lỗi logic/schema và chỉ đốt token vô ích |

### 2. Retry có giới hạn, Exponential Backoff & Chống lặp tác dụng phụ (`IdempotencyLedger`)

- **Giới hạn retry & Backoff:** Với `RetryBudgetPolicy(max_retries=3, base_backoff_seconds=0.2, backoff_multiplier=2.0)`, khoảng chờ tăng theo cấp số nhân `0.2s -> 0.4s -> 0.8s` và dừng cứng với `stop_reason = "max_retries_exhausted"` nếu vượt quá `max_retries`.
- **Chống lặp tác dụng phụ (Idempotency Key):**
  - `IdempotencyLedger.make_key(step_id, tool_name, payload)` băm SHA-256 rút gọn (`[:16]`) thành `idempotency_key` duy nhất cho từng bước.
  - Với bước có `is_mutating=True` (ví dụ ghi quyết định `record_decision` ra file), ngay đầu mỗi vòng retry, executor kiểm tra `ledger.has_committed(idem_key)`.
  - Nếu lần thử 1 đã ghi side effect thành công trước khi bị `ACK_TIMEOUT`, lần thử 2 nhận `status = "idempotent_short_circuit"` và trả kết quả đã commit (`written_file`), **không gọi lại handler ghi đè lần thứ 2**.

### 3. Hết ngân sách (`tokens` / `cost`) trả về kết quả tốt nhất kèm trạng thái rõ ràng

Trong `run_budgeted_pipeline`, trước khi chạy từng bước `StepSpec`, orchestrator kiểm tra trước dự toán (`tokens_used + step.estimated_tokens > policy.max_tokens_budget` hoặc `cost_used + step.estimated_cost > policy.max_cost_units`):

- Không cắt ngang giữa lúc ghi dữ liệu hoặc đánh mất các bước đã xong.
- Trả về cấu trúc gồm:
  - `status`: `"partial_budget_exhausted"` (hoặc `"completed"` / `"partial_stopped_on_<stop_reason>"`)
  - `budget_usage`: `{tokens_used, max_tokens_budget, cost_used, max_cost_units}`
  - `completed_count`, `total_steps`
  - `best_so_far`: toàn bộ output các bước đã hoàn thành và kiểm chứng
  - `pending_steps`: danh sách `step_id` chưa kịp chạy để phiên sau nối tiếp

---

## Kết quả chạy thử thực tế

Chạy kiểm thử từ workspace gốc:

```powershell
python -m py_compile "A Dark World\Agentic\06-orchestrator\O02-retries-and-budgets\src\retry_budget_executor.py" "A Dark World\Agentic\06-orchestrator\O02-retries-and-budgets\scripts\test_o02_retries_budgets.py" && python "A Dark World\Agentic\06-orchestrator\O02-retries-and-budgets\scripts\test_o02_retries_budgets.py"
```

Kết quả (`4/4` PASS, log chi tiết tại [`results/o02-retry-budget-log.json`](./results/o02-retry-budget-log.json)):

```text
[PASS] retry:transient-exponential-backoff: attempts=3, backoffs=[0.2, 0.4]
[PASS] retry:permanent-error-no-retry: calls=1, stop_reason=permanent_error_no_retry
[PASS] retry:no-duplicate-side-effects: actual_side_effects=1, attempts=2
[PASS] budget:graceful-best-so-far-on-exhaustion: status=partial_budget_exhausted, completed=2/4, tokens=650/900

Summary: 4/4 O02 retry & budget checks passed.
```

Chi tiết từ `o02-retry-budget-log.json`:
- `transient_recovery`: Bước `step-gen-sprite` (`image-generator`) gặp `HTTP_503` ở lần 1 và 2, lùi `0.2s` rồi `0.4s`, thành công ở lần 3 với `{"sprite": "campfire_4states_64x16.png"}`.
- `permanent_no_retry`: Bước `step-bad-enum` (`get_feature_spec_status`) gặp `ENUM_VIOLATION`, dừng ngay ở attempt 1 (`stop_reason: "permanent_error_no_retry"`, `backoffs_seconds: []`).
- `idempotent_retry`: Bước `step-save-decision` (`is_mutating=true`) commit `FEAT-01-decisions.json` ở lần 1 nhưng mất ACK (`ACK_TIMEOUT`); lần 2 short-circuit qua `idempotency_key: "612e42a7c162b8d6"` (`status: "idempotent_short_circuit"`), số lần ghi thực tế = `1`.
- `budget_exhausted_best_effort`: Với `max_tokens_budget = 900`, chạy xong `s1-feat01` (300 tokens) + `s2-feat02` (350 tokens) = `650/900` tokens (`cost_used = 3.3/6.0`); tới `s3-feat03` (400 tokens -> tổng 1050 > 900), pipeline dừng an toàn với `status = "partial_budget_exhausted"`, giữ nguyên 2 kết quả trong `best_so_far` và liệt kê `pending_steps = ["s3-feat03", "s4-feat04"]`.

---

## Chỗ còn vướng & Mục chưa chắc

- Hiện `IdempotencyLedger` đang giữ trạng thái cam kết trong bộ nhớ phiên chạy (`self._committed: dict[str, dict[str, Any]]`) để kiểm chứng cơ chế không lặp side effect trong phạm vi 1 pipeline; khi nối vào tool ghi file thật hoặc Unity MCP ở giai đoạn code game/Workflow & Harness, cần lưu `idempotency_key` ra checkpoint JSON trên đĩa (tương tự `A02`) để bảo toàn idempotency cả khi process khởi động lại giữa 2 lần retry.
- `estimated_tokens` đang kiểm tra trước mỗi bước (`pre-flight check`); thực tế một bước có thể tiêu tốn vượt dự toán nếu sinh output dài hoặc retry `max_retries` lần, nên ngoài pre-flight cần cộng `tokens_used` thực tế sau mỗi attempt (hiện `tokens_used += step.estimated_tokens * len(step_outcome["attempts"])` mới cộng sau khi `execute_step_with_retry` xong bước đó) — sẽ siết budget từng-attempt ở tích hợp game/harness sau.
