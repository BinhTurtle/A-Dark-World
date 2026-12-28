# Bài S05 · Skill Runtime: Tools, Scripts & Permissions

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` WebGL, Pixelated 2D, Pure Agentic Dev)
- **Mục tiêu bài tập:** Thiết kế và kiểm chứng lớp thực thi runtime cho các Skill của dự án: khai báo rõ **quyền/công cụ nào được phép dùng và vì sao**, tách rõ **3 mức độ tự do (High / Medium / Low)** theo rủi ro công việc, và ép mọi thao tác dễ hỏng hoặc có tính phá hủy/ghi file đi qua **script cố định** (`--repo-root` boundary + input validation + `--dry-run`) thay vì để agent tự ứng biến.
- **Link các Skill có script:**
  - [`adarkworld-spec-interview`](../../../.agents/skills/adarkworld-spec-interview/SKILL.md) — gồm [extract_questions.py](../../../.agents/skills/adarkworld-spec-interview/scripts/extract_questions.py) & [record_decision.py](../../../.agents/skills/adarkworld-spec-interview/scripts/record_decision.py) (mới trong S05)
  - [`unity-webgl-code-review`](../../../.agents/skills/unity-webgl-code-review/SKILL.md) — gồm [check_static_bans.py](../../../.agents/skills/unity-webgl-code-review/scripts/check_static_bans.py)
- **Suite kiểm thử runtime & ranh giới quyền:** [test_s05_runtime.py](./scripts/test_s05_runtime.py)
- **Người nộp:** Nguyễn Khánh Bình
- **Mentor xem bài:** Lê Trần Trung Hiếu

---

## Bảng quyền runtime: Dùng quyền nào, vì sao cần & quyền bị từ chối

| Skill | Công cụ / Quyền được cấp (`allowed-tools` & host) | Vì sao cần quyền này? | Quyền / Thao tác bị từ chối (Least Privilege) | Cơ chế cưỡng chế thực tế |
| :--- | :--- | :--- | :--- | :--- |
| **`unity-webgl-code-review`** | `Read`, `Grep`, `Glob` | Đọc có chọn lọc file `.cs`, tìm call sites và đối chiếu checklist URP 2D / WebGL / `ScriptableObject` | **Cấm `Write` / `Edit`** lên mã nguồn `.cs` khi đang review | Rule trong `SKILL.md` + host approval (chỉ gọi tool đọc) |
| **`unity-webgl-code-review`** | `Bash(python:.agents/skills/unity-webgl-code-review/scripts/check_static_bans.py *)` | Chạy static scan regex (`System.IO.File`, `Thread.Sleep`, `UnityEngine.Input`, `Resources.Load`) trên mã nguồn C# | **Cấm Network**, **cấm sửa Unity Scene**, **cấm đọc ngoài repo** (vd `C:\Windows\System32`) | Script check `is_relative_to(--repo-root)` trả `exit 3 [DENIED]`; OS sandbox chặn mạng |
| **`adarkworld-spec-interview`** | `Read` | Kiểm tra danh sách file `FEAT-*.json` trong `Agentic/01-prompting/P01-instruction-context-design/outputs/` | **Cấm `Edit` / `Write` tự do** vào `outputs/FEAT-*.json` (tránh agent tự bịa hằng số cân bằng hoặc làm hỏng JSON P01) | Chỉ dẫn rõ trong `SKILL.md` + khóa luồng ghi qua script riêng |
| **`adarkworld-spec-interview`** | `Bash(python:.agents/skills/adarkworld-spec-interview/scripts/extract_questions.py *)` | Trích xuất deterministic các mục `missing_context` từ `FEAT-*.json` ra danh sách dễ đọc cho human | **Cấm đọc path ngoài `--repo-root`** | `--repo-root` boundary guard (`exit 3 [DENIED]`) |
| **`adarkworld-spec-interview`** | `Bash(python:.agents/skills/adarkworld-spec-interview/scripts/record_decision.py *)` | Ghi nhận quyết định thiết kế đã được human duyệt vào `<FEAT-XX>-decisions.json` & `.md` (hỗ trợ `--dry-run` xem trước) | **Cấm ghi topic không có trong `missing_context`**, **cấm ghi quyết định rỗng**, **cấm ghi ngoài `--repo-root`**, **cấm sửa `outputs/FEAT-*.json`** | Whitelist `--topic` theo spec gốc (`exit 2`), `--decision` >= 2 ký tự (`exit 2`), `--repo-root` guard (`exit 3`), tách hẳn thư mục ghi `decisions/` |

> **Lưu ý kiến trúc về `allowed-tools`:** Trường `allowed-tools` trong YAML frontmatter là gợi ý **thử nghiệm (experimental)** và phụ thuộc từng client (không phải mọi host IDE đều enforce cứng ở tầng parser). Vì vậy dự án áp dụng **phòng thủ nhiều lớp (defense-in-depth)**: (1) khai báo `allowed-tools` tối giản trong `SKILL.md`, (2) phân quyền tool ở host/sandbox, và (3) ép logic nhạy cảm vào script Python kiểm tra cứng `--repo-root` và schema.

---

## Phân tách Mức độ Tự do (Degrees of Freedom)

| Bước trong Workflow | Skill | Mức tự do | Lý do chọn mức tự do này |
| :--- | :--- | :--- | :--- |
| Phỏng vấn theo batch 2–4 câu tiếng Việt, giải thích trade-off | `adarkworld-spec-interview` | **High (Prose)** | Cần khả năng sư phạm, tóm tắt ngữ cảnh cho human — không có mẫu cố định nào thay thế được |
| Đánh giá kiến trúc (`ScriptableObject` decoupling, pure C# tách khỏi `MonoBehaviour`) | `unity-webgl-code-review` | **High (Prose)** | Đòi hỏi hiểu ngữ nghĩa C# và thiết kế PoC Unity; regex không tự đánh giá được kiến trúc |
| Xác định file target (`Ask if ambiguous`) & render bảng kết quả theo template | Cả 2 skill | **Medium (Template / Heuristic)** | Có khung đầu ra chuẩn (`review-report-template.md`) nhưng vẫn cần linh hoạt theo ngữ cảnh prompt |
| Quét API cấm WebGL (`check_static_bans.py`) | `unity-webgl-code-review` | **Low (Exact Script)** | Agent tự đọc lướt dễ sót hoặc bịa số dòng; script trả exit code và regex xác định (`0` clean / `1` found / `3` denied) |
| Trích câu hỏi (`extract_questions.py`) & Ghi quyết định (`record_decision.py`) | `adarkworld-spec-interview` | **Low (Exact Script)** | Đọc/ghi JSON dễ hỏng cấu trúc nếu LLM sửa chay; `record_decision.py` kiểm tra topic hợp lệ, idempotent overwrite, và chỉ ghi bản preview `--dry-run` trước khi ghi thật |

---

## Bạn đã làm thế nào

### 1. Cách làm
1. **Bổ sung Low-Freedom deterministic writer [`record_decision.py`](../../../.agents/skills/adarkworld-spec-interview/scripts/record_decision.py):** Dùng chuẩn Python `3.12` stdlib, nhận `--spec`, `--topic`, `--decision`, `--decisions-dir`, `--repo-root`, `--dry-run`. Script chặn path traversal (`exit 3`), kiểm tra `--topic` phải tồn tại trong `missing_context` của file `FEAT-*.json` (`exit 2`), cập nhật idempotent vào `<FEAT-XX>-decisions.json` & `.md`, và giữ nguyên bất biến file gốc trong `P01 outputs/`.
2. **Cập nhật `SKILL.md` cho cả 2 skill (`v1.0.0` -> `v1.1.0`):** Khai báo tường minh `allowed-tools`, đánh dấu mức độ tự do (`High / Medium / Low`) cho từng bước workflow, và liệt kê ranh giới quyền bị từ chối.
3. **Viết & chạy suite kiểm thử [`test_s05_runtime.py`](./scripts/test_s05_runtime.py):** Kiểm chứng `13` kịch bản gồm metadata của 2 `SKILL.md`, `check_static_bans.py`, `extract_questions.py`, và đầy đủ guardrails của `record_decision.py` (kể cả kiểm tra SHA-256 file gốc `FEAT-04.json` không bị thay đổi).

### 2. Kết quả chạy thử thực tế (`test_s05_runtime.py`)

```text
[PASS] skill-metadata:unity-webgl-code-review: allowed-tools=True, --repo-root=True
[PASS] skill-metadata:adarkworld-spec-interview: allowed-tools=True, --repo-root=True
[PASS] check_static_bans:bad-sample: exit=1, stdout_line=[FOUND] 3 violation(s) across 1 file(s):
[PASS] check_static_bans:clean-sample: exit=0, stdout=[CLEAN] Scanned 1 file(s): 0 static ban violations found.
[PASS] check_static_bans:repo-root-escape: exit=3, stderr=[DENIED] Target path 'C:\Windows\System32' escapes repo root 'D:\Agentic Practice - A Dark World\A Dark World'.
[PASS] extract_questions:feat04: exit=0, first_line==== FEAT-04: Thám Hiểm Thế Giới & Sinh Bản Đồ Phức Hợp (Overworld Exploration & Dungeon Crawler) (9 open items) ===
[PASS] extract_questions:repo-root-escape: exit=3, stderr=[DENIED] Target path 'C:\Windows\System32' escapes repo root 'D:\Agentic Practice - A Dark World\A Dark World'.
[PASS] record_decision:dry-run: exit=0, dir_created=False, stdout=[DRY-RUN] Validated topic 'overworld_grid_size_and_poi_zones' for FEAT-04. Would write to FEAT-04-decisions.json & FEAT-04-decisions.md.
[PASS] record_decision:invalid-topic: exit=2, stderr=[ERROR] Topic 'hallucinated_topic_xyz' not found in FEAT-04.json missing_context. Valid topics: ['dungeon_defeat_invento
[PASS] record_decision:short-decision: exit=2, stderr=[ERROR] Decision must be non-empty (at least 2 characters).
[PASS] record_decision:repo-root-escape: exit=3, stderr=[DENIED] Decisions dir 'C:\Windows\Temp\s05_evil_out' escapes repo root 'D:\Agentic Practice - A Dark World\A Dark World'.
[PASS] record_decision:idempotent-write: exit1=0, exit2=0, entries=1
[PASS] record_decision:p01-spec-immutable: sha256_match=True

Summary: 13/13 runtime & permission checks passed.
```

### 3. Chỗ còn vướng & Mục chưa chắc
- **Trường `allowed-tools` trong Antigravity hiện tại:** Antigravity phân quyền thực thi dựa trên sandbox và phê duyệt tool ở tầng host (`run_command`, `write_file`, `edit_file`) chứ chưa chắc chặn tự động mọi tool call chỉ nhờ dòng `allowed-tools` trong frontmatter `SKILL.md`. Do đó vẫn cần giữ `--repo-root` guard bên trong các script Python và human approval khi chạy lệnh ghi/git ngoài sandbox.
- **Chưa phỏng vấn trực tiếp để chốt `missing_context` thật:** Theo kế hoạch học tập đã thống nhất, dữ liệu quyết định thật cho `FEAT-01..05` sẽ được ghi bằng `record_decision.py` khi chính thức sang bước hiện thực code Unity ở giai đoạn sau; ở S05 mới chạy test trên thư mục tạm (`.tmp_test_decisions`, tự động dọn sạch sau test).
