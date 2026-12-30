# Bài A02 · Planning & State

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` URP 2D WebGL, `ScriptableObject` Decoupling)
- **Mục tiêu bài tập:** Giữ mục tiêu và trạng thái qua nhiều bước (bài mẫu: refactor nhiều file), **lưu kế hoạch & tiến độ ra file** và chứng minh khi **dừng giữa chừng vẫn tiếp tục sạch sẽ từ checkpoint**.
- **Link file kế hoạch, trạng thái & mã nguồn:**
  - Kế hoạch thực thi: [plan.json](./outputs/plan.json)
  - Trạng thái & Checkpoint thực tế: [state.json](./outputs/state.json)
  - Engine lưu Plan & State (`PlannedAgentRunner`): [planned_agent.py](./src/planned_agent.py)
  - Script chạy ngắt giữa chừng & resume: [run_a02_resume_demo.py](./scripts/run_a02_resume_demo.py)
  - Log chạy tiếp sau khi dừng giữa chừng: [a02-resume-log.txt](./results/a02-resume-log.txt) · [a02-eval.json](./results/a02-eval.json)
- **Sản phẩm refactor nhiều file C# Unity:**
  - Input legacy vi phạm chuẩn WebGL/Input: [CampfireBadController.cs](./fixtures/CampfireBadController.cs) (`Input.GetKeyDown`, `Resources.Load`, hardcode constants)
  - Output đã tách sạch: [CampfireConfigSO.cs](./outputs/refactored/CampfireConfigSO.cs) · [CampfireFuelState.cs](./outputs/refactored/CampfireFuelState.cs) · [CampfireController.cs](./outputs/refactored/CampfireController.cs)

---

## Kiến trúc Plan & Checkpoint (`plan.json` + `state.json`)

```text
[Session 1] planned_agent.run(stop_after_steps=2)
   ├── Step 1 (step-01-scan-legacy) ───────────────▶ Lưu state.json (completed: [step-01])
   ├── Step 2 (step-02-generate-so-and-pure-state)─▶ Tạo ConfigSO + PureState + SHA-256 -> Lưu state.json
   └── [DỪNG GIỮA CHỪNG TRƯỚC STEP 3] ─────────────▶ state.json { status: "interrupted_checkpoint", current_step_index: 2 }

[Session 2] PlannedAgentRunner mới đọc từ đĩa & .run()
   ├── Đọc plan.json + state.json + kiểm tra SHA-256 file bước 1–2
   ├── Bỏ qua Step 1 & Step 2 (skipped_from_checkpoint, không làm lại)
   ├── Step 3 (step-03-refactor-controller) ────────▶ Tạo CampfireController.cs (InputSystem)
   └── Step 4 (step-04-verify-static-bans) ─────────▶ Chạy check_static_bans.py -> 0 violations -> status: "completed"
```

---

## Bạn đã làm thế nào

### 1. Cách làm
1. **Tách `plan.json` khỏi `state.json`:** `plan.json` giữ cố định mục tiêu refactor và danh sách 4 bước phụ thuộc kèm file đầu ra mong đợi; `state.json` ghi từng bước đã xong (`completed_steps`), `current_step_index`, `step_results`, `run_history` và bảng `artifact_hashes` (SHA-256 từng file `.cs` sinh ra).
2. **Kiểm chứng tính toàn vẹn checkpoint khi resume (`_verify_step_artifacts`):** Trước khi bỏ qua bước cũ ở phiên resume, engine đối chiếu SHA-256 file thật trên đĩa với `artifact_hashes` trong `state.json`. Nếu file chưa bị xóa/hỏng thì skip sạch; nếu file hỏng thì tự chạy lại bước đó thay vì tin mù quáng vào trạng thái cũ.
3. **Chạy kịch bản ngắt giữa chừng → resume (`run_a02_resume_demo.py`):**
   - **Session 1:** Thực thi từ [CampfireBadController.cs](./fixtures/CampfireBadController.cs) với `stop_after_steps=2`. Dừng sau Step 2, xác nhận `CampfireConfigSO.cs` & `CampfireFuelState.cs` đã có trên đĩa còn `CampfireController.cs` chưa tồn tại.
   - **Session 2:** Tạo instance `PlannedAgentRunner` hoàn toàn mới chỉ đọc lại `plan.json` + `state.json` từ đĩa, thực thi tiếp từ Step 3 → Step 4 (`check_static_bans.py`).

### 2. Kết quả chạy thử thực tế (`3/3 PASS`)

```text
[PASS] session1:interrupted-at-checkpoint: executed=['step-01-scan-legacy', 'step-02-generate-so-and-pure-state'], next=step-03-refactor-controller
[PASS] session2:resumed-without-rework: skipped=['step-01-scan-legacy', 'step-02-generate-so-and-pure-state'], executed=['step-03-refactor-controller', 'step-04-verify-static-bans']
[PASS] final:static-ban-clean: [CLEAN] Scanned 3 file(s): 0 static ban violations found.

Summary: 3/3 A02 checkpoint & resume checks passed.
```

Trích [a02-resume-log.txt](./results/a02-resume-log.txt):
- Session 1 kết thúc tại `"status": "interrupted_checkpoint"`, `"next_pending_step": "step-03-refactor-controller"`.
- Session 2 tiếp tục với `"skipped_from_checkpoint": ["step-01-scan-legacy", "step-02-generate-so-and-pure-state"]` và kết thúc ở `"status": "completed"` kèm `check_static_bans.py` quét toàn bộ `outputs/refactored/` (`3` file C#) trả `0 static ban violations found`.

### 3. Chỗ còn vướng & Mục chưa chắc
- **Chiến lược sửa đổi nhiều file trên code thật khi có LLM viết từng bước:** Trong bài A02 phần sinh 3 file `.cs` dùng transform cấu trúc cố định để chứng minh checkpoint/resume đa bước tái lập được 100%; khi kết hợp với LLM ở các bài sau (`Orchestrator` / hiện thực game), nếu một bước fail giữa chừng cần bổ sung rollback file hoặc nhánh git tạm trước khi ghi `artifact_hashes` vào `state.json`.
