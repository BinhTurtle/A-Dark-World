# Bài S06 · Skill Instructions: Workflows & Feedback Loops

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` WebGL, Pixelated 2D, Pure Agentic Dev)
- **Mục tiêu bài tập:** Viết phần thân `SKILL.md` theo chuẩn tư duy của kỹ sư QA/Unity giàu kinh nghiệm: **các bước theo thứ tự rõ ràng**, **điểm ra quyết định (Decision Points)** tường minh, và **vòng lặp kiểm tra rồi tự sửa có giới hạn số lần (`max_attempts = 3`)**.
- **Link `SKILL.md` chính thức:** [`adarkworld-unity-test-gen/SKILL.md`](../../../.agents/skills/adarkworld-unity-test-gen/SKILL.md)
- **Tài liệu & Script đi kèm Skill:**
  - Template test Unity 6: [nunit-test-template.md](../../../.agents/skills/adarkworld-unity-test-gen/references/nunit-test-template.md)
  - Planner (Step 1): [plan_test_targets.py](../../../.agents/skills/adarkworld-unity-test-gen/scripts/plan_test_targets.py)
  - Validator & Retry Gate (Step 3): [validate_generated_tests.py](../../../.agents/skills/adarkworld-unity-test-gen/scripts/validate_generated_tests.py)
- **Log chạy thực tế & Output sinh ra trên `FEAT-01`:**
  - Harness chạy vòng lặp: [run_s06_feedback_loop.py](./scripts/run_s06_feedback_loop.py)
  - Log đầy đủ 1 lần chạy có vòng sửa lỗi: [feat01-loop-log.txt](./results/feat01-loop-log.txt)
  - Kết quả EditMode C#: [FEAT01EditModeTests.cs](./outputs/feat01/FEAT01EditModeTests.cs) (`5` tests)
  - Kết quả PlayMode C#: [FEAT01PlayModeTests.cs](./outputs/feat01/FEAT01PlayModeTests.cs) (`6` `[UnityTest]` coroutines)
  - Checklist Play-Test trình duyệt: [FEAT01WebGLPlayTestChecklist.md](./outputs/feat01/FEAT01WebGLPlayTestChecklist.md) (`1` manual check)

---

## Kiến trúc Workflow & Điểm ra quyết định trong `SKILL.md`

```text
[FEAT-XX.json] ──▶ (Step 1: plan_test_targets.py)
                          │
       ┌──────────────────┼──────────────────┐
       ▼                  ▼                  ▼
unity_editmode_test  unity_playmode_test  webgl_manual_check
  (EditMode .cs)       (PlayMode .cs)       (Checklist .md)
       │                  │                  │
       └──────► (Decision Point A: còn missing_context?) ◄──┘
                   ├── Chưa chốt S05 ─▶ BẮT BUỘC gắn [Ignore] / Assert.Inconclusive
                   └── Đã chốt S05   ─▶ Cho phép Assert hằng số đã duyệt
                          │
                          ▼
             (Step 2: Scaffold theo Template Unity 6)
                          │
                          ▼
             (Step 3: validate_generated_tests.py --attempt k)
                   ├── exit 0 [PASS] ──────────────────────▶ (Step 4: Report)
                   ├── exit 1 [FAIL] & k < 3 ─▶ Sửa đúng lỗi ─▶ k+1 (Loop lại Step 3)
                   ├── exit 1 [FAIL] & k == 3 ─▶ [STOP_REQUIRED] Dừng & báo Human
                   └── exit 4 [MAX_ATTEMPTS_EXCEEDED] (nếu gọi k > 3) ─▶ Chặn cứng
```

---

## Bạn đã làm thế nào

### 1. Cách làm
1. **Rà soát hiện trạng test của dự án:** Xác nhận P01 mới dừng ở trích xuất `AC-01..AC-12` trong JSON, S03 chỉ test nội bộ skill review, và `Assets/` chưa có test gameplay → chọn bài mẫu **sinh Unity Test Framework (EditMode + PlayMode + WebGL Checklist)** là mảnh ghép nối thẳng P01 + S05 vào pipeline build game Unity.
2. **Viết thân `SKILL.md` có 4 bước tuần tự + 3 Decision Points (`A`, `B`, `C`):**
   - Tách rạch ròi bài test logic thuần (`[Test] public void`) khỏi bài test coroutine/Input System (`[UnityTest] public IEnumerator`) và checklist trình duyệt (`webgl_manual_check`).
   - Cưỡng chế giới hạn vòng sửa lỗi `max_attempts = 3` cả trong chỉ dẫn Markdown **lẫn trong code** (`validate_generated_tests.py` trả `exit 1 [STOP_REQUIRED]` ở vòng 3 và từ chối cứng `exit 4` nếu cố chạy vòng 4).
3. **Thực nghiệm sửa lỗi parser trong chính quá trình kiểm chứng (`run_s06_feedback_loop.py`):**
   - Ở lần chạy nháp đầu của `validate_generated_tests.py`, hàm `extract_ac_blocks()` khớp nhầm chữ `"AC-07"` nằm trong comment `// Bug: Forgot AC-07` và cửa sổ 18 dòng bị tràn sang hàm `AC-08` kế tiếp khiến `AC-04` không bị bắt lỗi `[Test]` trên PlayMode.
   - Đã sửa `extract_ac_blocks()` để chỉ neo theo marker `// Trace: AC-XX` và cắt đúng ranh giới trước marker tiếp theo, giúp Attempt 1 phát hiện chính xác cả **5/5 lỗi**.

### 2. Log một lần chạy thực tế có vòng sửa lỗi (`FEAT-01`)

Trích nguyên văn từ [feat01-loop-log.txt](./results/feat01-loop-log.txt):

```text
=== adarkworld-unity-test-gen Execution Log (FEAT-01) ===

[STEP 1] plan_test_targets.py
exit=0
[PLAN] FEAT-01 (12 ACs): EditMode=5, PlayMode=6, WebGLChecklist=1, NeedsIgnoreGuard=['AC-01', 'AC-02', 'AC-08', 'AC-11']

[STEP 3 - ATTEMPT 1/3] Initial draft verification
exit=1
[FAIL] Attempt 1/3 — FEAT-01: 5 violation(s) found:
  - [WEBGL-STATIC-BANS:INPUT-01] PlayMode: Legacy Input Manager is banned; use UnityEngine.InputSystem.
  - [UNRESOLVED-CONTEXT-GUARD] AC-01 (EditMode): references missing_context without S05 decision; add [Ignore(...)] or Assert.Inconclusive(...).
  - [UNRESOLVED-CONTEXT-GUARD] AC-02 (PlayMode): references missing_context without S05 decision; add [Ignore(...)] or Assert.Inconclusive(...).
  - [METHOD-ATTRIBUTE] AC-04 (PlayMode): must use [UnityTest] returning IEnumerator with yield return.
  - [TRACE-COVERAGE] AC-07: missing in EditMode C# test file.
[DECISION POINT C] exit=1 and attempt (1) < max_attempts (3) -> Repair ONLY failing gates.

[STEP 3 - ATTEMPT 2/3] Re-verification after targeted fixes
exit=0
[PASS] Attempt 2/3 — FEAT-01: All 5 validation gates passed across 12 Acceptance Criteria.
[DECISION POINT C] exit=0 -> Exit feedback loop and save final artifacts.

=== Hard Retry Cap Safety Check (Negative Boundary Proof) ===
[ATTEMPT 3/3 ON UNFIXED DRAFT] exit=1
[FAIL] Attempt 3/3 — FEAT-01: 5 violation(s) found:
  - [WEBGL-STATIC-BANS:INPUT-01] PlayMode: Legacy Input Manager is banned; use UnityEngine.InputSystem.
  - [UNRESOLVED-CONTEXT-GUARD] AC-01 (EditMode): references missing_context without S05 decision; add [Ignore(...)] or Assert.Inconclusive(...).
  - [UNRESOLVED-CONTEXT-GUARD] AC-02 (PlayMode): references missing_context without S05 decision; add [Ignore(...)] or Assert.Inconclusive(...).
  - [METHOD-ATTRIBUTE] AC-04 (PlayMode): must use [UnityTest] returning IEnumerator with yield return.
  - [TRACE-COVERAGE] AC-07: missing in EditMode C# test file.
[STOP_REQUIRED] Attempt 3/3 exhausted retry cap. Do NOT start Attempt 4; escalate unresolved issues to human reviewer.
[ATTEMPT 4/3 GUARD] exit=4
[MAX_ATTEMPTS_EXCEEDED] Attempt 4 exceeds hard cap (3). Stop loop and escalate to human.
```

### 3. Chỗ còn vướng & Mục chưa chắc
- **Chưa compile thực tế trong Unity Test Runner:** Trong `Packages/manifest.json` của dự án hiện chưa thêm gói `com.unity.test-framework` và các class gameplay thật (`CampfireState`, `EventLogPresenter`, `CampUnlockController`) chưa được hiện thực (theo lộ trình học xong Tool/MCP mới code game). Vì vậy vòng kiểm định ở S06 kiểm tra tĩnh (cú pháp cân bằng ngoặc/using, attribute NUnit, API cấm WebGL, độ phủ AC, guard `[Ignore]`) trên **skeleton C#**; khi bước vào giai đoạn **Tool & MCP (Unity MCP)**, vòng Step 3 sẽ nối thêm bước chạy compiler & Unity Test Runner thật.
- **Nhận diện `missing_context` qua P01 `then` text:** `plan_test_targets.py` hiện xác định test cần `[Ignore]` dựa theo chuỗi `missing_context` trong `acceptance_criteria[].then` và kiểm tra có file decision S05 hay chưa; sau này khi chốt từng topic lẻ bằng `record_decision.py`, có thể nâng cấp ánh xạ trực tiếp theo từng `field_or_topic` cụ thể.
