# Bài A01 · Agent Loop

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` URP 2D WebGL, Soul Knight Early-Era Pixel Art Placeholders)
- **Mục tiêu bài tập:** Cài đặt vòng lặp Agent hoàn chỉnh **Observe → Call Tool → Evaluate → Stop** với **3 giới hạn cứng (`max_turns`, `max_tokens`, `max_seconds`)**, mạch ngắt vòng lặp kẹt (`REPEATED_TOOL_LOOP`), và xử lý tường minh từng **`StopReason`** — không bao giờ nuốt lỗi âm thầm.
- **Link code vòng lặp & bộ kiểm thử:**
  - Vòng lặp Agent cốt lõi: [agent_loop.py](./src/agent_loop.py)
  - Bộ kiểm thử & trình điều khiển thực tế: [test_a01_loop.py](./scripts/test_a01_loop.py)
  - Log tóm tắt & trace JSON đầy đủ: [a01-test-log.txt](./results/a01-test-log.txt) · [a01-stop-traces.json](./results/a01-stop-traces.json)
- **Tích hợp Skill sinh Pixel Asset mới (đi kèm bài A01):**
  - Skill quy chuẩn pixel *Soul Knight* đời đầu (`24fps` stepped keyframes, không bloat hiệu ứng): [`adarkworld-pixel-asset-gen/SKILL.md`](../../../.agents/skills/adarkworld-pixel-asset-gen/SKILL.md)
  - Đặc tả Pixel & Subagent Role: [soul-knight-pixel-spec.md](../../../.agents/skills/adarkworld-pixel-asset-gen/references/soul-knight-pixel-spec.md) · [subagent-asset-role.md](../../../.agents/skills/adarkworld-pixel-asset-gen/references/subagent-asset-role.md)
  - Validator & Renderer PNG (stdlib): [validate_pixel_asset.py](../../../.agents/skills/adarkworld-pixel-asset-gen/scripts/validate_pixel_asset.py) · [render_sample_sprites.py](../../../.agents/skills/adarkworld-pixel-asset-gen/scripts/render_sample_sprites.py)
  - Kho ảnh & Sprite kiểm thử lưu trữ để quan sát trực quan: [outputs/sprites/](./outputs/sprites/)

---

## Kiến trúc Vòng lặp & Xử lý `StopReason` (`agent_loop.py`)

```text
  [Start / Clock] ──▶ Check elapsed >= max_seconds? ──Yes──▶ Stop(TIMEOUT_EXCEEDED)
                            │ No
                            ▼
                      Check turns >= max_turns? ─────Yes──▶ Stop(MAX_TURNS_REACHED)
                            │ No
                            ▼
                      Check tokens >= max_tokens? ───Yes──▶ Stop(MAX_TOKENS_EXCEEDED)
                            │ No
                            ▼
                 Model.next_step(history, goal)
                   ├── Exception / invalid action ────────▶ Stop(MODEL_MALFORMED_OUTPUT)
                   ├── tokens_used > max_tokens ──────────▶ Stop(MAX_TOKENS_EXCEEDED)
                   ├── action == "finish" ────────────────▶ Stop(COMPLETED)
                   └── action == "call_tool"
                            │
                            ▼
                 execute_tool(tool, args)
                   ├── Exception / result.fatal == True ──▶ Stop(TOOL_FATAL_ERROR)
                   ├── isError lặp >= 2 lần y hệt nhau ───▶ Stop(REPEATED_TOOL_LOOP)
                   └── Ghi observation vào history ───────▶ Lặp turn kế tiếp
```

---

## Bạn đã làm thế nào

### 1. Cách làm
1. **Đóng gói bộ Skill & Subagent `adarkworld-pixel-asset-gen`:** Thiết kế quy chuẩn pixel *Soul Knight* đời đầu (`16x16` / `24x24` / `32x32`, viền tối `1px`, bảng màu tối giản 2–3 sắc độ, đặt clip trên trục `24fps` nhưng giữ pose bước lớn `2–4` keyframes/nhịp thay vì 24 hình khác nhau/giây, tách qua `ScriptableObject` theo `CTX-04`) kèm script Python stdlib `validate_pixel_asset.py` kiểm tra header PNG, chia hết ô lưới và kênh alpha trong suốt.
2. **Xây dựng `run_agent_loop()` trong [agent_loop.py](./src/agent_loop.py):**
   - Áp đặt cả 3 ngân sách: `max_turns`, `max_tokens` (tổng input + output token cộng dồn, kiểm tra trước và ngay sau mỗi phản hồi model), và `max_seconds` (so khớp thời gian thực trước model và trước lúc gọi tool).
   - Bổ sung bộ đếm chữ ký lỗi liên tiếp (`_call_signature`) để cắt vòng lặp kẹt (`REPEATED_TOOL_LOOP`) khi model gọi lặp lại đúng 1 tham số lỗi.
   - Bọc toàn bộ `model.next_step()` và `execute_tool()` trong `try/except` rõ ràng để chuyển mọi ngoại lệ thành `StopReason.TOOL_FATAL_ERROR` / `MODEL_MALFORMED_OUTPUT` kèm `error_detail`, không nuốt lỗi âm thầm.
3. **Kiểm chứng trên tác vụ thật của *A Dark World* (`test_a01_loop.py`):** Chạy `ScriptedModel` kết nối thẳng với tool thật từ **T01** (`adarkworld_spec_tools.py`) và **`validate_pixel_asset.py`** trên sprite mẫu `64x16` RGBA (`4` frame `16px`) và sprite lỗi `30x30` không alpha.

### 2. Kết quả chạy thử thực tế (`7/7 PASS`)

```text
[PASS] pixel-validator:grid+alpha+boundary: good=PASS, bad_rejected=True, escape_denied=True
[PASS] a01:completed-with-self-correction: stop=completed, turns=4, tokens=720
[PASS] a01:stop-max-turns: stop=max_turns_reached, detail=Exhausted max_turns=3 without task completion.
[PASS] a01:stop-max-tokens: stop=max_tokens_exceeded, tokens=650/500
[PASS] a01:stop-timeout: stop=timeout_exceeded, detail=Timed out at 1.200s before executing 'get_feature_spec_status'.
[PASS] a01:stop-repeated-loop: stop=repeated_tool_loop, turns=2
[PASS] a01:stop-fatal-error-visible: stop=tool_fatal_error, detail=Unhandled tool exception in 'crash_tool': RuntimeError: Simulated unhandled Unity bridge crash

Summary: 7/7 A01 checks passed.
```

- **Log một lần dừng đúng giới hạn (trích [a01-stop-traces.json](./results/a01-stop-traces.json)):**
  - Khi giới hạn `max_tokens = 500`, lượt 1 dùng `450` token (`get_feature_spec_status` `FEAT-01`); sang lượt 2 model đề xuất tiếp `200` token đẩy tổng lên `650 > 500` → vòng lặp lập tức ngắt **trước khi thực thi tool lượt 2**, trả `stop_reason: "max_tokens_exceeded"` và ghi rõ lý do trong `error_detail`.
  - Khi model gọi lặp lại ảnh lỗi `30x30` không alpha 2 lần liên tiếp → ngắt tại lượt 2 với `stop_reason: "repeated_tool_loop"`.

### 3. Ảnh & Sprite kiểm thử sinh ra để con người quan sát trực quan ([`outputs/sprites/`](./outputs/sprites/))

#### A. Concept từ `image-generator` Subagent (*Pixel Asset Designer Campfire*)
- File: [campfire_4frame_concept_ai.jpg](./outputs/sprites/campfire_4frame_concept_ai.jpg)
- **Đánh giá trực quan & kỹ thuật:** Đạt đúng chất tối giản *Soul Knight* đời đầu (viền đậm, lửa tăng dần từ `Dead` → `Flickering` → `Burning` → `Roaring`, không bloom hay particle rườm rà). Tuy nhiên công cụ sinh ảnh AI xuất `.jpg` `16:9` có nền `#2c2730` nên `validate_pixel_asset.py` trả `[FAIL] File is not a valid PNG` (nhắc ta cần bước cắt khung 4:1 và tách nền thành PNG có kênh alpha trước khi đưa vào Unity). *(Subagent thứ hai cho `Survivor` gặp lỗi `HTTP 503 UNAVAILABLE` từ server model sinh ảnh và dừng theo quy tắc không retry vô hạn.)*

![Campfire 4 trạng thái sinh bởi image-generator](./outputs/sprites/campfire_4frame_concept_ai.jpg)

#### B. Sprite chuẩn lưới `16x16` RGBA sẵn sàng cho Unity (`1:1` + Preview `8x` Nearest-Neighbor)
Được tạo bởi [render_sample_sprites.py](../../../.agents/skills/adarkworld-pixel-asset-gen/scripts/render_sample_sprites.py) và đều đạt **`[PASS]`** trên [validate_pixel_asset.py](../../../.agents/skills/adarkworld-pixel-asset-gen/scripts/validate_pixel_asset.py) (`alpha=True`, `bit_depth=8`, chia hết ô `16px`):

- **Campfire 4 trạng thái (`Dead`, `Flickering`, `Burning`, `Roaring`):** [campfire_4states_64x16.png](./outputs/sprites/campfire_4states_64x16.png) (`64x16`)

![Preview 8x Campfire 4 states](./outputs/sprites/campfire_4states_preview_8x.png)

- **Survivor 4 keyframe tối giản trên timeline `24fps` (`Idle 1`, `Idle 2`, `Walk 1`, `Walk 2`):** [survivor_4keyframes_64x16.png](./outputs/sprites/survivor_4keyframes_64x16.png) (`64x16`) *(Trong quá trình soi preview `8x` bằng mắt, mình đã sửa lại mắt/mũ trùm cho cân đối trước khi chốt file cuối)*

![Preview 8x Survivor 4 keyframes](./outputs/sprites/survivor_4keyframes_preview_8x.png)

- **Wood Resource Item (`16x16`):** [wood_item_16x16.png](./outputs/sprites/wood_item_16x16.png) (`16x16`)

![Preview 8x Wood item](./outputs/sprites/wood_item_preview_8x.png)

### 4. Chỗ còn vướng & Mục chưa chắc
- **Áp dụng `ScriptedModel` vs LLM trực tiếp trong regression test:** Ở bài A01 dùng `ScriptedModel` (cùng đồng hồ mô phỏng `fake_clock` cho ca timeout) để tái lập được chính xác và tức thời tất cả `6` `StopReason` trong CI; khi chuyển sang **A03 (Agent Evaluation)** ta sẽ bổ sung thêm bộ chạy đối chiếu với LLM thật (`flash` subagent / model driver) trên tập task đại diện.
- **Định mức pixel `PPU = 16` và `cell_size` cho từng nhân vật/boss lớn:** Hiện tạm chuẩn hóa `16 / 24 / 32px` cho PoC *Soul Knight* đời đầu; nếu sang giai đoạn code game có Boss lớn (`48x48` hoặc `64x64`), có thể mở rộng tham số `--cell-size` trong `validate_pixel_asset.py`.
