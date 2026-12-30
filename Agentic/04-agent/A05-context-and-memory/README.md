# Bài A05 · Context Engineering & Memory

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` URP 2D WebGL, `FEAT-01..05` Specs + `unityMCP` + Soul Knight Pixel Spec)
- **Mục tiêu bài tập:** Chỉ nạp đúng lát cắt thông tin cần thiết cho từng bước, **dọn bỏ kết quả tool đã cũ** thay bằng tombstone 1 dòng, và lưu **quyết định quan trọng ra file bền vững** (`memory/project-decisions.json` + `.md`) thay vì chỉ giữ trong hội thoại.
- **Link bản ghi token, memory & mã nguồn:**
  - Trình quản lý ngữ cảnh & memory bền vững: [context_memory_manager.py](./src/context_memory_manager.py)
  - Benchmark 6 lượt Before vs. After: [run_a05_benchmark.py](./scripts/run_a05_benchmark.py)
  - Bản ghi chi tiết số token trước & sau khi dọn ngữ cảnh: [a05-token-comparison.json](./results/a05-token-comparison.json) · [a05-benchmark-log.txt](./results/a05-benchmark-log.txt)
  - File Memory lưu quyết định thiết kế: [project-decisions.json](./memory/project-decisions.json) · [project-decisions.md](./memory/project-decisions.md)

---

## 3 Cơ chế tối ưu Ngữ cảnh & Memory (`EngineeredContextManager`)

1. **Just-in-time Slice Loading (`load_minimal_slice`):** Thay vì nạp thẳng cả 5 file `FEAT-01.json..FEAT-05.json` (~`19,652` tokens ban đầu), chỉ giữ đúng lát cắt dữ liệu đang dùng ở bước hiện tại (`active_slice`) và thay thế khi chuyển bước.
2. **Stale Tool-Output Compaction (`_prune_stale_outputs`):** Chỉ giữ nguyên văn kết quả của `keep_recent_turns = 1` lượt gần nhất; toàn bộ kết quả tool cũ hơn (`read_console`, `list_resources`, spec JSON lượt trước) được rút thành **tombstone 1 dòng** (`[PRUNED T2: Console checked -> com.unity.ai.assistant...]`).
3. **External File Memory (`persist_decision`):** `4` quyết định cốt lõi (`DyingVsFlickering`, `SoulKnightPixelRule`, `RoadEncounterRule`, `WebGLStorageRule`) được ghi ra [project-decisions.json](./memory/project-decisions.json) + [project-decisions.md](./memory/project-decisions.md) và nạp bản tóm tắt gọn khi phiên mới/compaction bắt đầu.

---

## Bạn đã làm thế nào

### 1. Cách làm
1. Xây dựng `NaiveContextWindow` (mô phỏng agent không tối ưu: nạp hết 5 spec P01 vào system prompt, tích lũy nguyên JSON của mọi tool call, giữ quyết định thiết kế trong list hội thoại) để làm mốc đo Before.
2. Xây dựng `EngineeredContextManager` trong [context_memory_manager.py](./src/context_memory_manager.py) và chạy song song 2 cấu hình qua 6 lượt làm việc thực tế trên `FEAT-01..05`, `unityMCP/read_console` và `unityMCP/list_resources`.
3. Thực hiện bài test **Session Reset / Window Truncation**: cắt lịch sử chat cũ để kiểm chứng quyết định lưu trong chat bị mất sạch (`0/4`) trong khi quyết định lưu file khôi phục đủ **`4/4` (`100%`)**.

### 2. Bảng ghi số token trước & sau khi dọn ngữ cảnh (`a05-benchmark-log.txt`)

*(Đơn vị token ước lượng xác định qua `ceil(len(json) / 3.8)` trên dữ liệu tiếng Việt/Anh/JSON thật của dự án.)*

| Turn | Tác vụ ở lượt chạy | Before (`Naive`) | After (`Engineered`) | Giảm được |
| :---: | :--- | ---: | ---: | ---: |
| 1 | Kiểm tra `FEAT-01` (`AC-01`, `AC-03`) | `19,652` | `240` | `98.78%` |
| 2 | Đọc log Unity Console (`read_console`) | `21,057` | `158` | `99.25%` |
| 3 | Kiểm tra `FEAT-02` Roguelike Combat | `24,411` | `209` | `99.14%` |
| 4 | Kiểm tra `FEAT-04` Overworld + Dungeon | `28,240` | `384` | `98.64%` |
| 5 | Đọc danh sách `19` resource `unityMCP` | `29,107` | `349` | `98.80%` |
| 6 | Tập trung `FEAT-05` Save/Crafting (`AC-01`) | **`31,982`** | **`638`** | **`98.01%`** |

Kết quả kiểm chứng tự động (`3/3 PASS`):
```text
[PASS] context:token-reduction-over-75pct: turn6 before=31982 vs after=638 (98.01% saved)
[PASS] context:old-tool-outputs-pruned: pruned_old=5/5, latest_active_kept=True
[PASS] memory:decisions-survive-session-reset: naive_chat_decisions=0/4 lost, engineered_file_decisions=4/4 recovered
```

### 3. Chỗ còn vướng & Mục chưa chắc
- **Công thức ước lượng token vs. Tokenizer của từng model:** Để script chạy offline stdlib không phụ thuộc `tiktoken`, số token được tính bằng `ceil(len(text) / 3.8)`. Con số tuyệt đối có thể chênh vài phần trăm so với tokenizer BPE của Gemini/Claude, nhưng **tỷ lệ giảm (`~98%`) và độ dài ký tự thực** hoàn toàn nhất quán.
- **Kích thước `project-decisions.json` về cuối dự án:** Khi dự án phát triển qua hàng chục tính năng lớn, tệp memory tổng hợp cũng cần chia nhỏ theo từng domain/pillar (`campfire`, `combat`, `mapgen`) để không bị phình to ngược trở lại.
