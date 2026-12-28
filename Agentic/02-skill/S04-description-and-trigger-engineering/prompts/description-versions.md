# S04 · So sánh `description` cho `adarkworld-spec-interview`

## Phiên bản 1 — `desc_v1` (Mô tả ngắn kiểu L1 chưa tối ưu trigger)
```yaml
name: adarkworld-spec-interview
description: >-
  Helps clarify game design specs, missing context, and Unity feature ideas for A Dark World.
```
- **Điểm yếu dự đoán:** Quá chung chung; không nêu định dạng file mục tiêu (`FEAT-*.json`), không nêu rõ *dùng khi nào* và không có ranh giới *không dùng khi nào* trước câu hỏi lý thuyết game design hay sibling skill (`unity-webgl-code-review`).

---

## Phiên bản 2 — `desc_v2` (Áp dụng công thức S04: What + When + Not-for)
```yaml
name: adarkworld-spec-interview
description: >-
  Interviews the user step-by-step to resolve open missing_context questions inside
  A Dark World P01 feature JSON specs (outputs/FEAT-*.json) and records approved design
  decisions. Use when the user asks to answer, clarify, resolve, or interactively go
  through missing_context items, open design questions, or unfinalized balancing constants
  in FEAT-*.json spec files. Do not use for extracting Acceptance Criteria from .md specs,
  reviewing C# (.cs) scripts (use unity-webgl-code-review), triaging bug reports, or
  answering general game-design or Unity/WebGL theory questions.
```
- **Độ dài:** `563` ký tự (`<= 1,024` ký tự).
- **Công thức S04:**
  1. **Làm gì:** Phỏng vấn từng bước để chốt các câu hỏi `missing_context` trong file `FEAT-*.json` và ghi nhận quyết định thiết kế.
  2. **Dùng khi nào:** Chứa đầy đủ file type (`FEAT-*.json`), động từ (`answer`, `clarify`, `resolve`, `trả lời`, `chốt thông số`), danh từ miền (`missing_context`, `open design questions`, `balancing constants`).
  3. **Không dùng khi nào:** Loại trừ rõ trích xuất AC từ `.md`, review `.cs` (nhường cho sibling skill `unity-webgl-code-review`), triage bug report, và **im lặng với câu hỏi lý thuyết game design / Unity / WebGL**.
