# Delegation Contract: `DELEGATE-M02-FEAT03`

## 1. Goal (Mục tiêu)
Audit Feature Spec **`FEAT-03` (Active Gathering & Farm-like Resource Collection)** của *A Dark World* để xuất hồ sơ sẵn sàng kiểm thử (`ac_summary`, danh sách `missing_context_topics`, và ánh xạ tài nguyên sang chuẩn pixel *Soul Knight* đời đầu) kèm **bằng chứng trích dẫn nguyên văn**.

## 2. Scope & Boundaries (Phạm vi & Ranh giới)
- **Được phép:** Đọc 2 file đầu vào bên dưới; phân tích nội dung; xuất JSON kết quả theo đúng schema.
- **Bị cấm:** Không đọc các file `FEAT-01/02/04/05.json` khác; không tạo, sửa, hay xóa bất kỳ file nào; không chạy lệnh shell hoặc gọi MCP tool.

## 3. Inputs (Đầu vào cố định)
1. `d:\Agentic Practice - A Dark World\A Dark World\Agentic\01-prompting\P01-instruction-context-design\outputs\FEAT-03.json`
2. `d:\Agentic Practice - A Dark World\A Dark World\.agents\skills\adarkworld-pixel-asset-gen\references\soul-knight-pixel-spec.md`

## 4. Tools Allowed (Công cụ được cấp)
- Chỉ **`read_file`** (read-only). (`Write`, `Edit`, `Bash`, `MCP`, và `Subagent` đều bị tắt).

## 5. Output Schema (Đầu ra bắt buộc)
Trả về **duy nhất 1 raw JSON object** (không bọc markdown fence) có cấu trúc:
```json
{
  "contract_id": "DELEGATE-M02-FEAT03",
  "feature_id": "FEAT-03",
  "ac_summary": {
    "total": 0,
    "by_method": {
      "unity_editmode_test": 0,
      "unity_playmode_test": 0,
      "webgl_manual_check": 0
    }
  },
  "missing_context_topics": ["<exact field_or_topic from FEAT-03.json>"],
  "pixel_asset_mapping": [
    {"asset_type": "<string>", "recommended_cell_size": "16x16 | 24x24 | 32x32", "keyframe_rule": "<string>"}
  ],
  "evidence": [
    {"claim": "<short claim>", "source_file": "FEAT-03.json | soul-knight-pixel-spec.md", "source_quote": "<exact verbatim substring from source file>"}
  ],
  "stop_reason": "completed | blocked"
}
```
- Bắt buộc có ít nhất **`3` mục `evidence`** với `source_quote` trích **chính xác từng ký tự** từ 2 file đầu vào.

## 6. Stop Conditions (Điều kiện dừng)
- **`completed`:** Dừng và trả JSON ngay sau khi đã đếm đủ `acceptance_criteria`, trích đủ `missing_context_topics`, ánh xạ `replaceable_assets` và xác minh xong các câu `evidence`.
- **`blocked`:** Nếu một trong hai file đầu vào không tồn tại hoặc đọc lỗi JSON, dừng ngay lập tức với `"stop_reason": "blocked"` và nêu lỗi ở `"evidence"`, **không tự bịa số liệu hoặc hỏi lại parent giữa chừng**.
