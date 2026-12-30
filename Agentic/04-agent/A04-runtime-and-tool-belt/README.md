# Bài A04 · Agent Runtime & Tool Belt

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` URP 2D WebGL, `adarkworld-project-mcp` + `unityMCP` + `.agents/skills/`)
- **Mục tiêu bài tập:** Đưa ra quyết định kiến trúc có cơ sở giữa **tự viết vòng lặp** vs. **dùng harness có sẵn**, thiết kế **cấu hình runtime mặc định chỉ đọc (`plan` mode)** với **bộ tool nhỏ nhất đủ dùng**, và tách rạch ròi chế độ lập kế hoạch (`plan`) vs. thực thi rủi ro (`act`).
- **Link cấu hình runtime, danh sách tool & kiểm thử:**
  - Cấu hình Runtime & Danh sách Tool theo chế độ: [runtime-config.json](./config/runtime-config.json)
  - Bộ điều phối chế độ `plan` / `act` (`RuntimeController`): [tool_belt_runtime.py](./src/tool_belt_runtime.py)
  - Suite kiểm thử (`5/5 PASS`): [test_a04_runtime.py](./scripts/test_a04_runtime.py) · [a04-runtime-eval.json](./results/a04-runtime-eval.json)

---

## 1. Chọn giữa Tự viết vòng lặp vs. Dùng Harness có sẵn (Quyết định: **Hybrid**)

| Tiêu chí | Tự viết vòng lặp (`A01 agent_loop.py`, `A02 planned_agent.py`) | Harness có sẵn (**Antigravity IDE + Skills + MCP**) | Vai trò được chọn trong *A Dark World* |
| :--- | :--- | :--- | :--- |
| **Kiểm soát ngân sách & Dừng cứng** | Tuyệt đối (`max_turns`, `max_tokens`, `max_seconds`, chống treo subprocess con) | Phụ thuộc vòng đời phiên IDE & phê duyệt host | Dùng **vòng lặp/script tự viết** cho eval offline (`A03`), validation PNG (`adarkworld-pixel-asset-gen`) & kiểm định bounded (`S06`) |
| **Điều khiển Unity Editor & Subagent** | Phải tự viết lại MCP client, sandbox, progressive disclosure, subagent pool | Có sẵn `unityMCP` (HTTP), `adarkworld-project-mcp` (stdio), lazy loading schema, approval UI & `image-generator` | Dùng **Antigravity Harness** cho luồng lập trình Unity, giao tiếp người dùng & điều phối subagent |
| **Tái lập CI/CD & Checkpoint** | 100% deterministic, chạy headless trong < 1 giây | Khó chạy headless trong CI chuẩn | Kết hợp: Antigravity điều phối ở ngoài, gọi các skill/validator tự viết ở trong |

---

## 2. Bộ Tool nhỏ nhất mặc định chỉ đọc & Tách `plan` vs. `act`

Dù `unityMCP` có tới **10 nhóm (~45 tool)** cộng thêm 3 tool của `adarkworld-project-mcp`, nếu nạp toàn bộ vào mọi lượt chạy sẽ vừa **tốn token**, vừa **tăng nguy cơ gọi nhầm tool phá hoại** (như `probuilder`, `delete_script`, `execute_code`). Vì vậy [runtime-config.json](./config/runtime-config.json) khóa theo **2 chế độ**:

| Chế độ | Trạng thái mặc định | Danh sách Tool được phép (Tool Belt tối giản) | Rào chắn & Tool bị loại bỏ |
| :--- | :---: | :--- | :--- |
| **`plan`** *(Read-only)* | **Mặc định khi khởi tạo** | **7 tool chỉ đọc:**<br>• `adarkworld-project-mcp`: `search_project_specs`, `get_feature_spec_status`, `check_ac_test_readiness`<br>• `unityMCP`: `read_console`, `find_gameobjects`<br>• `skill`: `validate_pixel_asset`, `check_static_bans` | `write_allowed: false`. Chặn mọi tool ghi (`create_script`, `manage_gameobject`) bằng `mode_plan_guard`; loại bỏ toàn bộ nhóm thừa (`probuilder`, `vfx`, `asset_gen`, `animation`). |
| **`act`** *(Execution)* | Chỉ mở khi có **kế hoạch ≥ 10 ký tự + `human_approved = true`** | Kế thừa 7 tool đọc + mở thêm **5 tool ghi/kiểm thử có kiểm soát:** `record_decision`, `create_script`, `script_apply_edits`, `manage_gameobject`, `run_tests` (**tổng 12 tool**) | Các tool sửa code/scene/decision đều bắt buộc qua `act_human_approval_gate` theo từng lần gọi; giới hạn timeout `15s/tool`. |
| **`denied` vĩnh viễn** | Khóa ở mọi chế độ | *(Không bao giờ mở)*: `delete_feature_spec`, `delete_script`, `execute_code`, `execute_menu_item`, `manage_packages` | Chặn cứng bằng `permanent_deny_list` bất kể model yêu cầu gì. |

---

## Bạn đã làm thế nào

### 1. Cách làm
1. Đóng gói cấu hình tối giản tại [runtime-config.json](./config/runtime-config.json) dựa trên đúng các tool đang dùng thực tế trong *A Dark World*.
2. Xây dựng `RuntimeController` ([tool_belt_runtime.py](./src/tool_belt_runtime.py)) nối thẳng tới handler T01, `inspect_png` (gọi in-process để tránh spawn subprocess thừa gây treo trên Windows), bộ che secret T03, và rào chắn `plan` → `act`.
3. Chạy [test_a04_runtime.py](./scripts/test_a04_runtime.py) kiểm chứng đủ vòng đời chế độ mặc định chỉ đọc, từ chối tool ghi/thừa, bắt buộc duyệt khi chuyển mode, cổng duyệt từng lệnh trong `act`, và cấm vĩnh viễn lệnh xóa.

### 2. Kết quả chạy thử (`5/5 PASS`)

```text
[PASS] default:plan-readonly-minimal-belt: default_mode=plan, tool_count=7
[PASS] plan:readonly-tools-succeed: spec_ok=True, png_dims=64x16
[PASS] plan:blocks-mutating-and-bloated-tools: create_script=mode_plan_guard, probuilder=mode_plan_guard
[PASS] transition:requires-plan-and-human-approval: act_visible_tools=12
[PASS] act:enforces-approval-gate-and-permanent-deny: unapproved=act_human_approval_gate, approved=ok, delete_script=permanent_deny_list

Summary: 5/5 A04 runtime & tool-belt checks passed.
```

### 3. Chỗ còn vướng & Mục chưa chắc
- **Đồng bộ tắt/bật tool group trên `unityMCP` thực tế:** Trên cấu hình runtime logic tự viết (`tool_belt_runtime.py`) danh sách tool được lọc cứng theo `plan`/`act`; còn khi chạy trực tiếp trên Antigravity IDE với `unityMCP`, cần nhớ không kích hoạt các group thừa qua `manage_tools(action='activate')` (hiện `unityMCP` đã mặc định tắt 9/10 group nâng cao, chỉ bật `core`).
