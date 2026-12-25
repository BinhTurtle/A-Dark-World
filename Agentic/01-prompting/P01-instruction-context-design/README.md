# Bài P01 · Instruction & Context Design

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` WebGL, Pixelated 2D, Pure Agentic Dev)
- **Mục tiêu bài tập:** Ghép nhiệm vụ, bối cảnh, ràng buộc (có nêu lý do) và định dạng output thành một prompt kiểm được; bài mẫu: **trích Acceptance Criteria ra JSON** kèm **5 output mẫu đúng schema**.
- **Người nộp:** Nguyễn Khánh Bình
- **Mentor xem bài:** Lê Trần Trung Hiếu

---

## Cấu trúc thư mục bài P01

- [prompt.md](./prompt.md): System Prompt (prefix ổn định) + User Turn Template bọc XML (`<project_context>`, `<feature_spec>`, `<instructions>`, `<constraints>`, `<output_format>`).
- [acceptance-criteria.schema.json](./schema/acceptance-criteria.schema.json): JSON Schema kiểm chứng cấu trúc output.
- [inputs/](./inputs): 5 Feature Spec đại diện cho các trụ cột gameplay của *A Dark World* + 1 case thiếu ngữ cảnh để kiểm tra chống bịa:
  1. [FEAT-01-campfire-survival.md](./inputs/FEAT-01-campfire-survival.md) — Ngọn lửa & Trại sinh tồn (*A Dark Room* → Pixelated 2D + URP 2D light)
  2. [FEAT-02-roguelike-combat.md](./inputs/FEAT-02-roguelike-combat.md) — Chiến đấu Roguelike 2D Pixel (*Soul Knight / Enter the Gungeon*)
  3. [FEAT-03-active-gathering.md](./inputs/FEAT-03-active-gathering.md) — Thu thập tài nguyên chủ động (*Stardew Valley / Graveyard Keeper*)
  4. [FEAT-04-exploration-map-gen.md](./inputs/FEAT-04-exploration-map-gen.md) — Thám hiểm & Sinh bản đồ phức hợp (Overworld *A Dark Room* + Outpost/Đường mòn + Dungeon Crawler)
  5. [FEAT-05-webgl-save-and-crafting.md](./inputs/FEAT-05-webgl-save-and-crafting.md) — Lưu WebGL & Kho đồ/Chế tạo (khuyết thông số để test `"unknown"` + `missing_context`)
- [outputs/](./outputs): 5 JSON output chạy thử từ 5 subagent cô lập ngữ cảnh (`FEAT-01.json` .. `FEAT-05.json`).
- [validate_outputs.py](./scripts/validate_outputs.py): Script Python 3.12 thuần (stdlib only) kiểm tra schema và quy tắc semantic.

---

## Báo cáo tự kiểm (Bạn đã làm thế nào)

### 1. Cách làm
- Mình cùng mentor thiết kế prompt theo chuẩn P01:
  - Tách **System Prompt** (vai trò, quy tắc `SYS-01`..`SYS-04` có kèm `<reason>`, và `<output_schema>`) khỏi **User Turn** để giữ prefix ổn định.
  - Tách dữ liệu (`<project_context>`, `<feature_spec>`) khỏi chỉ dẫn (`<instructions>`, `<constraints>`, `<output_format>`) bằng thẻ XML, đặt dữ liệu dài lên trước và lệnh thực thi ở cuối.
  - Viết ràng buộc theo dạng positive instruction và quy định rõ hành vi khi thiếu thông số (`"unknown"` + `missing_context`) để ngăn AI Coding Agent tự bịa hằng số cân bằng game.
- **Cách chạy thử:** Dùng 5 sub-agent độc lập (`p01-ac-extractor`, không có tool ghi file, mỗi agent chỉ nhận System Prompt từ `prompt.md` + bổ sung `SYS-05` chặn gọi tool đọc file ngoài context + đúng 1 `<feature_spec>`) để mô phỏng 5 phiên gọi cô lập hoàn toàn ngữ cảnh, sau đó chạy `scripts/validate_outputs.py`.

### 2. Kết quả chạy thử thực tế
- Kết quả chạy `python Agentic/01-prompting/P01-instruction-context-design/scripts/validate_outputs.py`:
  - **Tổng kết:** **5/5 valid (100.0%)** ngay lần chạy đầu tiên (đạt ngưỡng Evaluation Gateway `>= 90.0%`, không cần retry).

| Output | Pillar | Inherited Constraints | Acceptance Criteria | Replaceable Assets | Missing Context | Out of Scope | Schema Check |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| [FEAT-01.json](./outputs/FEAT-01.json) | `campfire_survival` | 4 | 12 | 4 | 6 | 2 | **PASS** |
| [FEAT-02.json](./outputs/FEAT-02.json) | `roguelike_combat` | 4 | 13 | 3 | 7 | 3 | **PASS** |
| [FEAT-03.json](./outputs/FEAT-03.json) | `active_gathering` | 4 | 11 | 4 | 7 | 3 | **PASS** |
| [FEAT-04.json](./outputs/FEAT-04.json) | `exploration_map` | 4 | 13 | 4 | 9 | 4 | **PASS** |
| [FEAT-05.json](./outputs/FEAT-05.json) | `inventory_crafting` | 4 | 9 | 3 | 6 | 4 | **PASS** |

- **Điểm kiểm chứng nổi bật từ kết quả thật:**
  - Ở `FEAT-01.json`, extractor tự phát hiện được **mâu thuẫn nội tại ngay trong spec**: Mục 1 gọi trạng thái `10/100` là `Dying`, trong khi Mục 3 & 5 lại chỉ chia 4 trạng thái (`Dead`, `Flickering`, `Burning`, `Roaring`).
  - Ở `FEAT-04.json`, extractor tách đúng 2 tầng Overworld và Dungeon Crawler, và liệt kê đủ 9 `missing_context` cần con người chốt trước khi code (kích thước lưới, bán kính Fog of War, xác suất Random Encounter gốc & trên Đường Mòn cấp 1, chi phí nâng cấp Đường Mòn, số phòng Dungeon, quy tắc mất đồ khi thua, danh sách POI Outpost vs One-time, quy tắc tiếp tế Outpost, luồng xử lý Random Encounter).
  - Ở `FEAT-05.json`, extractor không tự bịa số slot/stack hay cơ chế WebGL (`PlayerPrefs`/`IndexedDB`) mà đưa 6 mục vào `missing_context`.

### 3. Chỗ còn vướng & Mục chưa chắc
- **Phát hiện cần cải thiện sau khi đọc kết quả `FEAT-05`:** Spec `FEAT-05` đang gộp cả **Kho đồ/Chế tạo (`inventory_crafting`)** lẫn **Lưu WebGL (`webgl_platform`)**, nên khi schema chỉ cho chọn 1 `pillar`, model chọn `inventory_crafting` dù `AC-05..AC-07` thuộc về WebGL save. Hướng xử lý dự kiến là tách `FEAT-05` thành 2 spec riêng (`1 Feature = 1 Pillar`), hoặc cho `pillar` là mảng nếu giữ spec tổng hợp.
- **Điểm chưa chắc 1 (nhờ Mentor góp ý):**
  Mức độ chi tiết của Given-When-Then hiện tại đã đủ để chuyển sang Unity EditMode-PlayMode Test ở giai đoạn sau chưa?
- **Cảm nhận tự học từ L1:**
  Prompting có cấu trúc mang lại kết quả đồng bộ và hiệu quả. Tuy nhiên cấu trúc prompt nâng cao và áp dụng xml formatting có xu hướng thiếu tự nhiên.
