# Bài S07 · Skill Distribution & Lifecycle

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` WebGL, Pixelated 2D, Pure Agentic Dev)
- **Mục tiêu bài tập:** Quản lý Skill như quản lý mã nguồn thực thụ: có **chủ sở hữu (Owner)**, **đánh phiên bản (SemVer)**, **chính sách ngừng dùng (Deprecation / Sunset)**, **Changelog**, và thay đổi đi qua **Pull Request (PR) review kèm kết quả đánh giá**.
- **Hạ tầng quản trị repo (PR-enforced Governance):**
  - Ownership: [`.github/CODEOWNERS`](../../../.github/CODEOWNERS) (`@BinhTurtle` giữ quyền duyệt cho toàn bộ `.agents/skills/*` & `Agentic/`)
  - Template kiểm soát PR: [`.github/pull_request_template.md`](../../../.github/pull_request_template.md)
- **Thay đổi nâng cấp Skill trong PR (`feat/s07-skill-lifecycle`):**
  - Nâng cấp [`adarkworld-unity-test-gen`](../../../.agents/skills/adarkworld-unity-test-gen/SKILL.md) từ `v1.0.0` → **`v1.1.0`** (Phương án B: ánh xạ `missing_context` theo từng topic S05 qua [`topic_mapper.py`](../../../.agents/skills/adarkworld-unity-test-gen/scripts/topic_mapper.py), thay thế cơ chế mở khóa toàn file và gắn mốc **deprecation / sunset `2027-02-01`** cho `--legacy-coarse-unlock`).
  - Chuẩn hóa vòng đời & `CHANGELOG.md` cho toàn bộ 3 skill của dự án.
- **Script đánh giá vòng đời & hồi quy:** [evaluate_s07_lifecycle.py](./scripts/evaluate_s07_lifecycle.py) · [s07-eval-summary.json](./results/s07-eval-summary.json) · [PR_DESCRIPTION.md](./PR_DESCRIPTION.md)

---

## Bảng quản trị vòng đời 3 Skill trong dự án

| Skill | Owner | Version | Status | Review / Sunset Policy | Changelog |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **`unity-webgl-code-review`** | Nguyễn Khánh Bình (`@BinhTurtle`) | `1.1.0` | `active` | `review_after: 2027-03-01` · Thay rule regex PoC bằng Roslyn / CI WebGL gate khi vào pipeline production | [CHANGELOG.md](../../../.agents/skills/unity-webgl-code-review/CHANGELOG.md) |
| **`adarkworld-spec-interview`** | Nguyễn Khánh Bình (`@BinhTurtle`) | `1.1.0` | `active` | `review_after: 2027-03-01` · Đóng/lưu trữ sau khi toàn bộ `FEAT-*.json` PoC đã chốt sang `ScriptableObject` docs | [CHANGELOG.md](../../../.agents/skills/adarkworld-spec-interview/CHANGELOG.md) |
| **`adarkworld-unity-test-gen`** | Nguyễn Khánh Bình (`@BinhTurtle`) | **`1.1.0`** *(nâng từ `1.0.0`)* | `active` | `review_after: 2027-03-01` · **Ngừng dùng `--legacy-coarse-unlock` từ `2027-02-01`**; chuyển dần skeleton stub sang NUnit/PlayMode thật khi nối Unity MCP | [CHANGELOG.md](../../../.agents/skills/adarkworld-unity-test-gen/CHANGELOG.md) |

---

## Bạn đã làm thế nào

### 1. Cách làm
1. **Thiết lập Governance cho thư mục `.agents/skills/`:** Thêm `.github/CODEOWNERS` và `.github/pull_request_template.md` để mọi PR sửa skill đều bắt buộc gắn owner, bump SemVer, cập nhật `CHANGELOG.md` và đính kèm kết quả eval.
2. **Nâng cấp kỹ thuật thực tế cho `adarkworld-unity-test-gen` (`v1.0.0` → `v1.1.0`):**
   - Trong `v1.0.0`, chỉ cần file `<FEAT-XX>-decisions.json` có **1** quyết định bất kỳ là toàn bộ `[Ignore]` guard của cả spec bị tắt (`len(decisions) > 0`), gây rủi ro sinh test khẳng định hằng số chưa chốt.
   - Ở `v1.1.0`, trích helper dùng chung [`topic_mapper.py`](../../../.agents/skills/adarkworld-unity-test-gen/scripts/topic_mapper.py) (cả `plan_test_targets.py` và `validate_generated_tests.py` cùng dùng) để khớp từng `AC-*` với đúng topic trong `missing_context` (ưu tiên cụm chú thích `(… missing_context …)` trong `then`).
   - Giữ lại `--legacy-coarse-unlock` dưới dạng **deprecated** (in `[DEPRECATION WARNING]` và ấn định ngày ngừng dùng **`2027-02-01`**) để chứng minh được sự khác biệt trước/sau trên cùng fixture.
3. **Khắc phục lỗi thực nghiệm phát hiện trong quá trình test S07:**
   - Lần chạy đầu của `evaluate_s07_lifecycle.py` phát hiện `AC-01` khớp nhầm vào topic `"Lượng Wood khởi đầu..."` do từ khóa `"khởi đầu"` ở `given`/`when` thắng `"Dying"` → đã sửa `infer_ac_topics()` ưu tiên phần chú thích `missing_context` trong `then`, giúp `AC-01` khớp đúng topic `"Trạng thái Dying và 4 trạng thái đống lửa"`.
   - Khắc phục tình trạng subprocess lồng nhau treo ở bước đóng handle trên Windows sandbox bằng `stdin=subprocess.DEVNULL` và `timeout=30`.

### 2. Kết quả đánh giá trên nhánh PR (`evaluate_s07_lifecycle.py`)

Chạy trên branch `feat/s07-skill-lifecycle` sau chỉnh sửa cuối (`exit=0`, `Duration: 16s`):

```text
[PASS] governance:codeowners: exists=True
[PASS] governance:pr-template: exists=True
[PASS] lifecycle:unity-webgl-code-review: owner=True, version=1.1.0, status_active=True, sunset_policy=True, changelog_matches=True
[PASS] lifecycle:adarkworld-spec-interview: owner=True, version=1.1.0, status_active=True, sunset_policy=True, changelog_matches=True
[PASS] lifecycle:adarkworld-unity-test-gen: owner=True, version=1.1.0, status_active=True, sunset_policy=True, changelog_matches=True
[PASS] v1.1.0:per-topic-plan: [PLAN] FEAT-01 (12 ACs): EditMode=5, PlayMode=6, WebGLChecklist=1, NeedsIgnoreGuard=['AC-02', 'AC-08', 'AC-11']
[PASS] v1.0.0-deprecated:coarse-flag-warning: stdout=[PLAN] FEAT-01 (12 ACs): EditMode=5, PlayMode=6, WebGLChecklist=1, NeedsIgnoreGuard=[] | stderr=[DEPRECATION WARNING] --legacy-coarse-unlock is deprecated in v1.1.0 and will be removed on 2027-02-01. Use per-topic S05 decision mapping.
[PASS] v1.1.0:validator-blocks-partial-unlock: exit=1, first_line=[FAIL] Attempt 1/3 — FEAT-01: 3 violation(s) found:
[PASS] v1.0.0-deprecated:would-leak-pass: legacy_exit=0 (unsafe pass on partial S05 decisions)
[PASS] regression:S05-runtime-suite: exit=0
[PASS] regression:S06-feedback-loop: exit=0

Summary: 11/11 S07 lifecycle & regression checks passed.
```

> **Ý nghĩa đối chiếu `v1.0.0` vs `v1.1.0`:** Khi chỉ mới có 1 quyết định S05 cho topic `AC-01`, bản cũ (`--legacy-coarse-unlock`) mở khóa nhầm toàn bộ (`NeedsIgnoreGuard=[]`, `validator exit=0` lọt lỗi), trong khi `v1.1.0` chỉ mở khóa đúng `AC-01` và vẫn giữ `[Ignore]` bảo vệ `AC-02`, `AC-08`, `AC-11` (`validator exit=1` chặn 3 lỗi thiếu guard). Toàn bộ hồi quy `S05` (`13/13`) và `S06` vẫn đạt `exit=0`.

### 3. Chỗ còn vướng & Mục chưa chắc
- **Khởi tạo PR từ CLI trên môi trường hiện tại:** Máy chưa cài `gh` CLI và chưa bật plugin GitHub, nên bước tạo & merge Pull Request trên GitHub cần thực hiện qua giao diện web GitHub từ branch `feat/s07-skill-lifecycle` đã push sẵn (tránh merge local trước khi bấm Create PR vì sẽ mất nhánh để tạo PR URL nộp bài).
- **Chưa có GitHub Actions CI tự động chạy khi mở PR:** Ở cuối Module 2 mới thiết lập `.github/CODEOWNERS` + `.github/pull_request_template.md` và chạy eval local; khi chuyển sang giai đoạn CI/Tool sau khi chấm xong Module 2, có thể gắn file workflow `.github/workflows/skill-evals.yml` chạy `evaluate_s07_lifecycle.py` tự động trên mỗi PR.
