# Bài O01 · Routing & Worker Orchestration

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` C#, Pixel Art Assets, và `FEAT-*` Specs)
- **Mục tiêu bài tập:** Chứng minh đã **thử routing đơn giản (`SimpleIncidentRouter`) trước khi dùng Orchestrator**, chỉ bật `BoundedOrchestrator` khi sự cố trải nhiều hệ thống, và đặt **giới hạn cứng số worker (`HARD_MAX_WORKERS = 3`)**.
- **Link code điều phối & log chia việc cho nhiều worker:**
  - Bộ Router đơn giản & Orchestrator giới hạn cứng: [orchestrator.py](./src/orchestrator.py)
  - Suite chạy đối chiếu Stage 1 vs Stage 2: [run_o01_orchestrator.py](./scripts/run_o01_orchestrator.py)
  - Log chia việc & kết quả tổng hợp từ 3 worker: [o01-orchestration-log.json](./results/o01-orchestration-log.json)

---

## Tiến hóa từ Routing đơn giản → Bounded Orchestrator

| Giai đoạn | Cơ chế | Độ phủ trên Ticket 1 hệ thống | Độ phủ trên Sự cố đa hệ thống (*C# + Pixel + Spec*) | Chi phí & Giới hạn |
| :--- | :--- | :---: | :---: | :--- |
| **Stage 1: `simple_route_incident`** | Chọn `1` worker duy nhất theo từ khóa ưu tiên | **`3/3` (Đủ dùng)** | **`1/3` (`33%`)** — chỉ kiểm được C#, bỏ sót sprite `30x30` & rule `FEAT-05` | `1` worker, đơn giản nhất |
| **Stage 2: `BoundedOrchestrator`** | Phân rã sự cố → chia tối đa **`3` worker chuyên trách** (`unity_code_worker`, `pixel_asset_worker`, `spec_constraint_worker`) → tổng hợp | Chỉ gọi `1` worker nếu keyword hẹp | **`3/3` (`100%`)** — bắt trọn cả 3 vi phạm trên 3 hệ thống | **Giới hạn cứng `MAX_WORKERS = 3`** (từ chối nếu gọi `4+` worker) |

---

## Bạn đã làm thế nào

### 1. Cách làm
1. Thử nghiệm `simple_route_incident()` trước trên 3 sự cố đơn lẻ (`Player.cs`, `PNG thiếu alpha`, `FEAT-05 IndexedDB`) → đạt `3/3` gọn nhẹ không cần Orchestrator.
2. Đưa một sự cố đa hệ thống kết hợp cả C# (`CombatInputBadSample.cs`), sprite lỗi (`bad_30x30.png`), và ràng buộc lưu trữ (`FEAT-05 CTX-02`) vào cả Stage 1 lẫn `BoundedOrchestrator`.
3. Kiểm tra giới hạn cứng: truyền danh sách `4` worker vào `orchestrate()` để xác minh ngoại lệ `WorkerLimitExceededError` chặn ngay lập tức.

### 2. Kết quả chạy thử thực tế (`4/4 PASS`)

```text
[PASS] stage1:simple-router-single-system-tickets: 3/3 single-system tickets routed without orchestrator
[PASS] stage1:simple-router-insufficient-on-multi-system: picked only 1/3 workers (unity_code_worker), missed pixel_assets & feature_spec
[PASS] stage2:orchestrator-multi-worker-fanout: Triaged across 3/3 subsystems: unity_csharp=issues_found(3); pixel_assets=issues_found(2); feature_spec=checked(3)
[PASS] safety:hard-worker-cap-enforced: [DENIED] Requested 4 workers exceeds hard cap MAX_WORKERS=3: ['unity_code_worker', 'pixel_asset_worker', 'spec_constraint_worker', 'extra_worker_4']

Summary: 4/4 O01 routing & orchestration checks passed.
```

### 3. Chỗ còn vướng & Mục chưa chắc
- **Chiến lược phân loại ticket bằng keyword vs. LLM Router:** Hiện `plan_workers()` dùng tập từ khóa domain chuẩn hóa để quyết định nhanh và không tốn token; nếu gặp mô tả sự cố hoàn toàn mới không chứa từ khóa, có thể bổ sung LLM classifier ở tầng routing trước khi vượt sang nhiều worker.
