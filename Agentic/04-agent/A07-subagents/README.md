# Bài A07 · Subagents

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` URP 2D WebGL, `FEAT-*` Specs & Soul Knight Pixel Art Pipeline)
- **Mục tiêu bài tập:** Thiết kế các subagent **ngữ cảnh cô lập, mô tả hẹp, ít tool nhất và định dạng output JSON rõ ràng**; giao việc **song song chỉ cho các tác vụ độc lập**, không nuốt ngữ cảnh dài (như log console nhiều stacktrace) vào agent điều phối chính.
- **Link mô tả các subagent, log giao việc thật & kiểm định:**
  - Danh mục 3 Subagent & quy tắc song song/tuần tự: [subagents-catalog.json](./specs/subagents-catalog.json)
  - File log đầu vào (kết hợp log Console Unity thật + ca WebGL): [unity-console-dump.log](./fixtures/unity-console-dump.log)
  - Log giao việc thật & kết quả JSON trả về: [a07-delegation-log.json](./results/a07-delegation-log.json)
  - Script đối chiếu độ chính xác kết quả subagent: [verify_a07_subagents.py](./scripts/verify_a07_subagents.py)

---

## Danh mục Subagent & Phân tách Quyền / Song song

| Tên Subagent | Vai trò hẹp (`Scope`) | Quyền / Tool được cấp | Output Format | Chế độ chạy |
| :--- | :--- | :--- | :--- | :--- |
| **`unity-console-log-triager`** | Đọc raw Unity Console log ở ngữ cảnh tách biệt, gom nguyên nhân gốc + dòng dẫn chứng | **Chỉ đọc** (`EnableWriteTools=false`, `EnableMCPTools=false`) | Raw JSON `{total_errors_seen, root_causes, affects_unity_mcp, recommended_action}` | **Song song được** (chỉ đọc file log độc lập) |
| **`spec-coverage-auditor`** | Đọc các file `FEAT-*.json` được chỉ định để đếm `verification_method` & `missing_context` | **Chỉ đọc** (`EnableWriteTools=false`, `EnableMCPTools=false`) | Raw JSON `{features: {FEAT-ID: {total_ac, edit, play, webgl, missing_context_count}}}` | **Song song được** với `log-triager` (2 tập file hoàn toàn rời nhau) |
| **`pixel-asset-designer`** | Sinh placeholder pixel *Soul Knight* đời đầu & chạy kiểm định PNG | `image-generator` + `validate_pixel_asset` (`Assets/Art/Placeholders/*`) | JSON `{asset_path, cell_size, frame_count, validation_passed}` | **Chạy tuần tự sau** bước kiểm spec/validate (vì phụ thuộc output bước trước) |

---

## Bạn đã làm thế nào

### 1. Cách làm
1. Đăng ký trực tiếp 2 subagent chuyên biệt trong Antigravity bằng `define_subagent`: **`unity-console-log-triager`** (conversation `4b001c83-d3af-4dfa-a1d4-cb117581db88`) và **`spec-coverage-auditor`** (conversation `e36cc8c1-56e7-45fe-94a4-d336f47de46d`), cả hai dùng model `flash`, tắt hoàn toàn `Write`, `MCP`, và quyền gọi subagent con.
2. Gọi `invoke_subagent` **cùng một lượt (song song)** cho 2 việc độc lập hoàn toàn (`unity-console-dump.log` vs `FEAT-02.json` + `FEAT-04.json`).
3. Đối chiếu output JSON trả về từ 2 agent con với dữ liệu gốc trên đĩa bằng [verify_a07_subagents.py](./scripts/verify_a07_subagents.py).

### 2. Kết quả giao việc thật & Kiểm định (`4/4 PASS`)

- **`unity-console-log-triager` trả về (JSON gọn, không làm phình ngữ cảnh cha):**
  - Đếm đúng `total_errors_seen: 6`, tách thành `4` nguyên nhân gốc (`curl-unitytls-send-error`, `unity-ai-assistant-refresh-failed`, `unity-generators-no-subscription`, `webgl-thread-sleep-not-supported` tại `CampfireBadSample.cs:28`) và khẳng định `affects_unity_mcp: false`.
- **`spec-coverage-auditor` trả về:**
  - `FEAT-02`: `total_ac = 13` (`EditMode = 4`, `PlayMode = 8`, `WebGL = 1`, `missing_context = 7`)
  - `FEAT-04`: `total_ac = 13` (`EditMode = 9`, `PlayMode = 3`, `WebGL = 1`, `missing_context = 9`)
- **Kiểm tra chéo (`verify_a07_subagents.py`):**
```text
[PASS] catalog:narrow-scope-and-parallel-policy: subagents=3, readers_readonly=True, seq_rules=True
[PASS] subagent:spec-coverage-auditor:FEAT-02: total_ac=13, edit=4, play=8, missing=7
[PASS] subagent:spec-coverage-auditor:FEAT-04: total_ac=13, edit=9, play=3, missing=9
[PASS] subagent:unity-console-log-triager:accuracy: errors_seen=6/6, affects_unity_mcp=False, causes=4

Summary: 4/4 A07 subagent verification checks passed.
```

### 3. Chỗ còn vướng & Mục chưa chắc
- **Khai báo `pixel-asset-designer` trong catalog vs. hạn chế capacity `image-generator`:** Khi gọi nhiều subagent `image-generator` cùng lúc có thể đụng `HTTP 503` (đã gặp ở A01); do đó trong sản xuất quy mô lớn cần điều phối từng batch nhỏ hoặc fallback sang renderer lưới pixel xác định.
