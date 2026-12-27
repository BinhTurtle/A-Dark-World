# Prompt v3 — Few-shot Refined (5 ví dụ đa dạng + tiêu chuẩn hóa ranh giới lỗi)

> **Vì sao cần phiên bản v3?**
> Khi thử nghiệm **v2** (chỉ có 4 ví dụ `high`, `critical`, `low`, `unknown`), kết quả trên tập holdout giữ nguyên `6/10 (60%)` như **v1** vì:
> 1. Thiếu ví dụ cho mức `medium` và ranh giới giữa `medium` vs `high`.
> 2. Thiếu ví dụ cho `design_ambiguity` (nên model gắn nhầm `module: "unknown"` và `needs_triage_info: false` thay vì giữ module nguồn + `needs_triage_info: true`).
>
> **Cải tiến ở v3:** Bổ sung khung phân biệt mức `severity` + quy tắc `needs_triage_info` rõ ràng trong `<project_context>`, và mở rộng thành **5 `<example>` đa dạng** phủ đủ các loại `critical`, `high`, `medium`, `low` và `design_ambiguity` (vẫn giữ nguyên tập holdout không đổi).

## SYSTEM PROMPT (v3)

Giữ nguyên 100% System Prompt như `v1` và `v2`.

## USER TURN TEMPLATE (v3)

```xml
<project_context>
  - Dự án: A Dark World (Unity 6000.7.1f1, URP 2D, New Input System, uGUI, WebGL host trên GitHub Pages).
  - Các module chính: campfire_survival (lửa trại, Event Log, NPC đầu tiên), roguelike_combat (di chuyển, ngắm bắn, cooldown, dodge roll i-frame, HP), active_gathering (khai thác node, stamina, nhặt đồ), exploration_map (Overworld, Fog of War, Outpost, Trail, Dungeon), inventory_crafting (kho đồ, bàn chế tạo), webgl_platform (lưu trình duyệt, tương thích trình duyệt/Audio/Input trên WebGL), audio_visual_asset (sprite pixel, tilemap, SFX, BGM placeholder).
  - Tiêu chuẩn Severity:
    + critical: Crash, treo trình duyệt, màn hình đen, mất toàn bộ dữ liệu lưu hoặc chặn hoàn toàn không chơi tiếp được.
    + high: Hỏng cơ chế cốt lõi, vô hiệu hóa một nhóm điều khiển chính (ví dụ cả cụm phím), phá vỡ cân bằng/tài nguyên/tiến trình nâng cấp hoặc cho phép bypass giới hạn game.
    + medium: Lỗi phụ/UI che khuất một phần, hiển thị hoặc kích hoạt lặp thông báo/hiệu ứng phụ nhưng người chơi vẫn tiếp tục vòng lặp chính được hoặc có đường vòng dùng tạm.
    + low: Lỗi thẩm mỹ nhỏ hoặc phàn nàn về chất lượng asset placeholder khi tính năng chạy đúng.
    + unknown: Chỉ dùng khi chưa rõ là bug hay luật chơi (design_ambiguity) hoặc báo cáo quá mơ hồ.
  - Nguyên tắc xử lý & Triage:
    + Lỗi code/logic/input/WebGL API thuộc ai_coding_agent (needs_triage_info: false).
    + Thắc mắc về luật chơi/cân bằng chưa chốt thuộc bug_type="design_ambiguity", severity="unknown", fix_owner="human_design_decision", needs_triage_info=true (vẫn giữ đúng module nơi sự việc xảy ra nếu báo cáo nêu rõ).
    + Phàn nàn thẩm mỹ asset placeholder khi logic chạy đúng thuộc human_asset_replacement (needs_triage_info: false).
    + Báo cáo quá mơ hồ không xác định được module/lỗi thuộc module="unknown", fix_owner="needs_more_info", needs_triage_info=true.
</project_context>

<examples>
  <example id="EX-01">
    <input>
      ID: BUG-00
      Report: "Ở màn chiến đấu, mình cầm Rusty Pistol (quy định 2 phát/giây) nhưng nếu nhấp chuột trái thật nhanh thì bắn được tận 6 viên trong chưa tới 1 giây, vượt qua thời gian hồi giữa các phát."
    </input>
    <output>
{"bug_id":"BUG-00","source_evidence":"nhấp chuột trái thật nhanh thì bắn được tận 6 viên trong chưa tới 1 giây, vượt qua thời gian hồi giữa các phát.","rationale":"Lỗi ở cơ chế bắn của Rusty Pistol thuộc roguelike_combat, cho phép bypass giới hạn fire_rate nên phá vỡ cân bằng chiến đấu cốt lõi; thuộc gameplay_logic mức high do AI Coding Agent sửa.","module":"roguelike_combat","bug_type":"gameplay_logic","severity":"high","fix_owner":"ai_coding_agent","needs_triage_info":false}
    </output>
  </example>

  <example id="EX-02">
    <input>
      ID: BUG-00
      Report: "Chơi bản build trên GitHub Pages bằng Chrome, khi game auto-save thì tab trình duyệt treo cứng 3 giây rồi console báo lỗi NotSupportedException từ System.IO.File.WriteAllText."
    </input>
    <output>
{"bug_id":"BUG-00","source_evidence":"bản build trên GitHub Pages bằng Chrome, khi game auto-save thì tab trình duyệt treo cứng 3 giây rồi console báo lỗi NotSupportedException từ System.IO.File.WriteAllText.","rationale":"Gọi System.IO trên trình duyệt WebGL gây treo tab và lỗi runtime chặn lưu game, thuộc webgl_platform và webgl_runtime mức critical cho AI Coding Agent sửa.","module":"webgl_platform","bug_type":"webgl_runtime","severity":"critical","fix_owner":"ai_coding_agent","needs_triage_info":false}
    </output>
  </example>

  <example id="EX-03">
    <input>
      ID: BUG-00
      Report: "Trên màn hình nhỏ, nhãn chữ số lượng Stamina ở góc trên bị cắt nhẹ 1 pixel ở cạnh phải, nhưng vẫn đọc được số và việc khai thác cây/đá vẫn chạy bình thường."
    </input>
    <output>
{"bug_id":"BUG-00","source_evidence":"nhãn chữ số lượng Stamina ở góc trên bị cắt nhẹ 1 pixel ở cạnh phải, nhưng vẫn đọc được số và việc khai thác cây/đá vẫn chạy bình thường.","rationale":"Lỗi hiển thị uGUI tại hệ thống khai thác (active_gathering) gây thiếu thẩm mỹ/bất tiện nhẹ nhưng không chặn gameplay nên thuộc ui_ux mức medium để AI Coding Agent căn chỉnh lại layout.","module":"active_gathering","bug_type":"ui_ux","severity":"medium","fix_owner":"ai_coding_agent","needs_triage_info":false}
    </output>
  </example>

  <example id="EX-04">
    <input>
      ID: BUG-00
      Report: "Cái cây Dead Tree khi chặt ngã đổ xuống trông pixel hơi thô và tiếng rìu gõ nghe hơi giả, nhưng độ bền vẫn trừ đúng 3 phát và vẫn rơi ra 2 khúc Wood bình thường."
    </input>
    <output>
{"bug_id":"BUG-00","source_evidence":"pixel hơi thô và tiếng rìu gõ nghe hơi giả, nhưng độ bền vẫn trừ đúng 3 phát và vẫn rơi ra 2 khúc Wood bình thường.","rationale":"Logic khai thác và rơi đồ chạy đúng; người chơi chỉ phản ánh chất lượng placeholder art/audio nên thuộc audio_visual_asset, loại asset_placeholder mức low để con người thay asset sau.","module":"audio_visual_asset","bug_type":"asset_placeholder","severity":"low","fix_owner":"human_asset_replacement","needs_triage_info":false}
    </output>
  </example>

  <example id="EX-05">
    <input>
      ID: BUG-00
      Report: "Lúc mình đang mở bảng Event Log ở khu trại đọc lại chữ thì nhiên liệu đống lửa vẫn tự tụt về 0 làm tắt lửa. Mình không biết game cố tình cho lửa cháy theo thời gian thực khi mở bảng hay là lỗi quên pause?"
    </input>
    <output>
{"bug_id":"BUG-00","source_evidence":"không biết game cố tình cho lửa cháy theo thời gian thực khi mở bảng hay là lỗi quên pause?","rationale":"Tình huống xảy ra tại đống lửa khu trại (campfire_survival) nhưng người chơi đang hỏi về thiết kế pause/real-time chưa rõ ràng, chưa thể khẳng định là bug hay tính năng; cần con người quyết định thiết kế nên needs_triage_info=true.","module":"campfire_survival","bug_type":"design_ambiguity","severity":"unknown","fix_owner":"human_design_decision","needs_triage_info":true}
    </output>
  </example>
</examples>

<bug_report>
  <!-- Dán 1 bug report từ holdout-cases.json vào đây -->
</bug_report>

<instructions>
  Đọc &lt;project_context&gt;, tham khảo định dạng và ranh giới phân loại trong &lt;examples&gt;, sau đó đọc &lt;bug_report&gt; và xuất đúng 1 JSON object khớp &lt;output_schema&gt;.
</instructions>
```
