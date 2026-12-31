# O03 · Evaluator & Aggregation (`A Dark World`)

> **Bài tập:** O03 — Evaluator & Aggregation (Nhóm 6 · Orchestrator)  
> **Người nộp:** Nguyễn Khánh Bình (`@BinhTurtle`)  
> **Mentor duyệt:** Lê Trần Trung Hiếu

## Link bài làm

- **Bước tổng hợp, tiêu chí chấm & vòng lặp giới hạn (`HARD_MAX_REVISION_ROUNDS = 2`):** [`src/evaluator_aggregator.py`](./src/evaluator_aggregator.py)
- **Script kiểm thử trước/sau khi sửa & giới hạn vòng sửa:** [`scripts/run_o03_evaluator.py`](./scripts/run_o03_evaluator.py)
- **Log đối chiếu trước khi sửa (Round 1 FAIL) → sau khi sửa (Round 2 PASS):** [`results/o03-eval-aggregation-log.json`](./results/o03-eval-aggregation-log.json)

---

## Bạn đã làm thế nào

### 1. Kiến trúc tổng hợp & Tiêu chí chấm (`EvaluationRubric`)

Ba worker độc lập trên feature `FEAT-01` (Campfire Survival) trả về các `WorkerClaim` có `claim_id` và `evidence_ref`:
- `worker-spec`: `SPEC-AC01` (`10/100` fuel ở `Dying`, `+25` fuel mỗi `Wood` tối đa `100`), `SPEC-OPEN01` (thông số bán kính `Light2D` vẫn đang `OPEN` trong `missing_context`).
- `worker-arch`: `ARCH-CTX01` (`Unity 6000.7.1f1`, `URP 2D`, `com.unity.inputsystem`, `uGUI`), `ARCH-CTX02` (cấm `Thread.Sleep` và `System.IO` trực tiếp trên WebGL; dùng `PlayerPrefs`/`IndexedDB`).
- `worker-pixel`: `ART-SPR01` (`campfire_4states_64x16.png`, `16x16` mỗi frame, `Point` filter, tách qua `ScriptableObject`).

Hàm chấm điểm `evaluate_synthesis()` kiểm tra mọi `SynthesizedReport` theo các luật cứng sau:

| Tiêu chí | Mã lỗi kiểm tra | Quy tắc áp dụng |
| :--- | :--- | :--- |
| **RUBRIC-01 · Strict Groundedness** | `UNGROUNDED_MISSING_CITATION`, `UNKNOWN_CLAIM_ID`, `UNGROUNDED_NUMBER_OR_VALUE`, `UNGROUNDED_CONCEPT_OR_API` | Bản tổng hợp **chỉ được dùng ý và giá trị có mặt trong `WorkerClaim` được trích dẫn** (`source_claim_ids`); mọi số liệu/API tự bịa thêm đều bị từ chối. |
| **RUBRIC-02 · Full Worker Coverage** | `MISSING_WORKER_COVERAGE`, `EMPTY_SYNTHESIS` | Mọi worker tham gia (`worker-spec`, `worker-arch`, `worker-pixel`) đều phải có đại diện trong bản tổng hợp cuối. |
| **Bounded Revision Loop** | `max_revision_rounds_exhausted` | `run_aggregation_with_eval_loop()` đặt giới hạn cứng `HARD_MAX_REVISION_ROUNDS = 2`; vượt quá ngưỡng hoặc sửa mãi không đạt sẽ dừng an toàn thay vì lặp vô hạn. |

### 2. Kết quả TRƯỚC và SAU khi sửa (Round 1 vs Round 2)

| Phiên bản tổng hợp | Trạng thái Evaluator | Độ phủ Worker | Lỗi bị bắt (`violations`) & Sửa đổi |
| :--- | :---: | :---: | :--- |
| **Trước khi sửa (`Round 1` — Draft v1)** | **`FAIL`** (`grounded_ratio = 0.0`) | `2/3` (thiếu `worker-pixel`) | 1. `UNGROUNDED_NUMBER_OR_VALUE` (`ST-01`): bịa `4.5` cho bán kính `Light2D` dù `SPEC-OPEN01` đang đánh dấu `OPEN`.<br>2. `UNGROUNDED_CONCEPT_OR_API` (`ST-02`): đưa `System.IO.File.WriteAllText` vào WebGL dù `ARCH-CTX02` không hề đề xuất.<br>3. `MISSING_WORKER_COVERAGE`: bỏ sót `worker-pixel`. |
| **Sau khi sửa (`Round 2` — Revised v2)** | **`PASS`** (`grounded_ratio = 1.0`, `stop_reason = evaluator_approved`) | **`3/3`** (`worker-arch`, `worker-pixel`, `worker-spec`) | - Gỡ bỏ hằng số bịa `4.5`, giữ nguyên trạng thái `OPEN` của `Light2D` trong `ST-02`.<br>- Thay bằng `PlayerPrefs/IndexedDB` đúng như `ARCH-CTX02` trong `ST-03`.<br>- Bổ sung `ST-04` trích `ART-SPR01` cho `campfire_4states_64x16.png` (`16x16`, `Point` filter, `ScriptableObject`). |

---

## Kết quả chạy thử thực tế

Chạy kiểm thử từ workspace gốc:

```powershell
python -m py_compile "A Dark World\Agentic\06-orchestrator\O03-evaluator-and-aggregation\src\evaluator_aggregator.py" "A Dark World\Agentic\06-orchestrator\O03-evaluator-and-aggregation\scripts\run_o03_evaluator.py" && python "A Dark World\Agentic\06-orchestrator\O03-evaluator-and-aggregation\scripts\run_o03_evaluator.py"
```

Kết quả (`4/4` PASS, log đầy đủ tại [`results/o03-eval-aggregation-log.json`](./results/o03-eval-aggregation-log.json)):

```text
[PASS] eval:reject-ungrounded-before-fix: round1_passed=False, violations=['MISSING_WORKER_COVERAGE', 'UNGROUNDED_CONCEPT_OR_API', 'UNGROUNDED_NUMBER_OR_VALUE']
[PASS] eval:grounded-after-revision: status=passed, rounds=2, grounded_ratio=1.0
[PASS] safety:max-revision-rounds-capped: rounds=2/2, stop_reason=max_revision_rounds_exhausted
[PASS] safety:reject-unbounded-cap-config: rejected max_revision_rounds=3 (> HARD_MAX_REVISION_ROUNDS=2)

Summary: 4/4 O03 evaluator & aggregation checks passed.
```

Ngoài kịch bản hồi phục ở Round 2, bài test `incorrigible_aggregator` kiểm chứng vòng chấm-và-sửa khi aggregator cố tình giữ hằng số `9.9` ngoài output worker: hệ thống dừng đúng tại vòng `2/2` với `status = "failed_max_revisions"` và `stop_reason = "max_revision_rounds_exhausted"`, còn cấu hình vượt ngưỡng `max_revision_rounds=3` bị chặn ngay bằng `ValueError`.

---

## Chỗ còn vướng & Mục chưa chắc

- Hiện `evaluate_synthesis` đối chiếu số liệu và khái niệm thông qua `asserted_numbers` / `asserted_terms` đi kèm từng `SynthesizedStatement` và tập token trích từ `WorkerClaim.fact`; ở tầng Production sau này khi đầu ra tổng hợp là đoạn văn tự do do LLM viết, cần kết hợp thêm trích xuất tự động mọi con số/tên API trong câu văn (`natural language claim extraction`) để tránh trường hợp LLM viết trôi con số trong prose mà không khai báo vào trường kiểm tra.
- Khi nhiều worker đưa ra hai giá trị **mâu thuẫn nhau nhưng đều có trích dẫn hợp lệ** (như tình huống ở M03), `O03` chỉ làm bước kiểm chứng tổng hợp dựa trên nguồn đã thống nhất; phần hòa giải mâu thuẫn bằng test/evidence vẫn cần nối tiếp từ cơ chế `Result Reconciliation` (M03) trước khi tổng hợp cuối.
