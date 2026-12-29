# Bài T02 · MCP Architecture

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` URP 2D WebGL)
- **Mục tiêu bài tập:** Hiểu rõ vai trò **Host ↔ Client ↔ Server**, phân biệt **`Tools` / `Resources` / `Prompts`**, nắm khi nào dùng **`stdio`** vs. **`Streamable HTTP`**, tự dựng một **MCP Server hoàn chỉnh** (`adarkworld-project-mcp`), đồng thời kiểm chứng kết nối thực tế với **`CoplayDev/unity-mcp`** (`unityMCP`).
- **Link code MCP Server tự dựng & Client kiểm thử:**
  - MCP Server hỗ trợ cả `stdio` & `Streamable HTTP`: [adarkworld_mcp_server.py](./server/adarkworld_mcp_server.py)
  - MCP Client test suite (`5/5 PASS`): [test_mcp_client.py](./scripts/test_mcp_client.py)
  - Trace JSON-RPC thực tế trên cả 2 transport: [t02-client-trace.json](./results/t02-client-trace.json)
  - Trace kết nối sống `unityMCP` với Unity Editor: [unity-mcp-live-trace.json](./results/unity-mcp-live-trace.json)

---

## 1. Kiến trúc Host ↔ Client ↔ Server trong *A Dark World*

```text
┌───────────────────────────── ANTIGRAVITY (MCP HOST) ─────────────────────────────┐
│  LLM Agent + Policy Engine + MCP Client Connections                              │
│     ├── Client 1 (stdio pipe) ──────────▶ [adarkworld-project-mcp] (Python)      │
│     │                                        • Tools: search / status / readiness │
│     │                                        • Resources: adarkworld://specs/*    │
│     │                                        • Prompts: webgl-review, test-plan   │
│     └── Client 2 (Streamable HTTP) ─────▶ [unityMCP @ 127.0.0.1:8080/mcp]         │
│                                              • 19 live Resources + ~45 Editor Tools│
│                                              • C# Bridge -> Unity Editor 6000.7.1 │
└──────────────────────────────────────────────────────────────────────────────────┘
```

- **Host (Antigravity IDE / CLI Runtime):** Ứng dụng chứa AI Model, quản lý danh sách server từ `mcp_config.json`, thực thi quyền phê duyệt/bảo mật và đưa danh sách tool/resource vào ngữ cảnh cho Model.
- **MCP Client:** Thành phần giao thức bên trong Host duy trì kết nối 1-1 với từng Server (`initialize`, gửi request `tools/call`, `resources/read`, `prompts/get` và nhận kết quả).
- **MCP Server:** Tiến trình hoặc dịch vụ cung cấp năng lực chuyên biệt qua chuẩn JSON-RPC 2.0:
  - Server tự dựng (`adarkworld-project-mcp`): phục vụ Spec P01, S05/S07 readiness và template review/test của dự án.
  - Server thực chiến (`unityMCP` từ `CoplayDev/unity-mcp`): cầu nối trực tiếp tới Unity Editor của *A Dark World*.

---

## 2. Phân biệt `Tools` vs. `Resources` vs. `Prompts`

| Khái niệm | Ai kiểm soát? | Mục đích & Đặc tính | Ví dụ trên `adarkworld-project-mcp` (Tự dựng) | Ví dụ trên `unityMCP` (Live Unity Editor) |
| :--- | :--- | :--- | :--- | :--- |
| **`Tools`** | **Model-controlled** | Hành động chủ động (truy vấn có tham số, lọc, tính toán, tạo/sửa file, chạy test). Bắt buộc qua schema validation & phân quyền Host. | `search_project_specs`, `get_feature_spec_status`, `check_ac_test_readiness` | `read_console`, `find_gameobjects`, `run_tests`, `manage_gameobject` |
| **`Resources`** | **Application / Client-controlled** | Dữ liệu **chỉ đọc (read-only)** định danh bằng URI để Host/User gắn vào ngữ cảnh mà không gây side-effect. | `adarkworld://project/constraints` (`CTX-01..04`), `adarkworld://specs/FEAT-01..05` | `mcpforunity://project/info`, `mcpforunity://editor/state`, `mcpforunity://tool-groups` (`19` resources) |
| **`Prompts`** | **User-triggered** | Khuôn mẫu hướng dẫn (slash-command / workflow template) nhận tham số đầu vào để chuẩn hóa tác vụ lặp lại. | `webgl-feature-review(feature_id)`, `unity-test-plan(feature_id)` | Không tập trung ở `Prompts`; thay bằng **Agent Skills** (`SKILL.md`) ở tầng Host |

---

## 3. Khi nào dùng `stdio` vs. Khi nào dùng `Streamable HTTP`?

| Tiêu chí | **`stdio`** (`--transport stdio`) | **`Streamable HTTP`** (`POST /mcp` trên HTTP/HTTPS) |
| :--- | :--- | :--- |
| **Cách chạy** | Host tự spawn tiến trình con (`python adarkworld_mcp_server.py`) và giao tiếp qua `stdin`/`stdout`. | Server chạy độc lập như một HTTP daemon; nhiều client kết nối tới `url` (ví dụ `http://127.0.0.1:8080/mcp`). |
| **Độ trễ & Cấu hình** | Độ trễ nội bộ cực thấp, không mở port mạng, không lo xung đột cổng. | Cần quản lý port/TLS/auth token nếu mở rộng ra mạng. |
| **Vòng đời tiến trình** | Gắn chặt với phiên làm việc của Host; đóng IDE là tiến trình tắt theo. | Tồn tại độc lập (rất phù hợp cho **Unity Editor**, vì Editor đã chạy sẵn và có main thread riêng). |
| **Khi nào nên chọn?** | Dùng cho server đọc spec local, CLI wrapper, hoặc script 1-1 trên máy cá nhân (`adarkworld-project-mcp`). | Dùng khi kết nối tới ứng dụng đang mở sẵn như **Unity Editor (`unityMCP`)**, dịch vụ dùng chung nhiều agent, hoặc remote cloud MCP. |

---

## Bạn đã làm thế nào

### 1. Cách làm
1. **Dựng `adarkworld_mcp_server.py` (Python `3.12` stdlib, JSON-RPC 2.0):**
   - Hỗ trợ đồng thời cả `--transport stdio` lẫn `--transport http` tại `POST /mcp`, tái sử dụng handler & schema validation từ **T01** (`adarkworld_spec_tools.py`, `host_validator.py`).
   - Đăng ký đủ 3 nhóm: `3` Tools (`search_project_specs`, `get_feature_spec_status`, `check_ac_test_readiness`), `6` Resources (`adarkworld://project/constraints` + `FEAT-01..05`), và `2` Prompts (`webgl-feature-review`, `unity-test-plan`).
2. **Viết `test_mcp_client.py` đóng vai MCP Client gọi thật cả 2 transport:**
   - Mở subprocess `stdio`, gửi đủ chuỗi handshake `initialize` → `notifications/initialized` → `tools/list` → `tools/call` → `resources/list` → `resources/read` → `prompts/list` → `prompts/get`.
   - Khởi chạy `ThreadingHTTPServer` cục bộ (port động loopback) và gửi request `POST /mcp` qua `urllib` với `ProxyHandler({})` để xác minh **Streamable HTTP**.
3. **Kiểm chứng thực tế kết nối `unityMCP` với Unity Editor đang mở:** Gọi trực tiếp `list_resources`, `read_resource` và `call_mcp_tool` trên *A Dark World*.

### 2. Kết quả chạy thử thực tế

#### A. Kết quả Client test server tự dựng (`test_mcp_client.py` → `5/5 PASS`)
```text
[PASS] stdio:initialize: protocol=2025-03-26
[PASS] stdio:tools/list+call: tools=['get_feature_spec_status', 'check_ac_test_readiness', 'search_project_specs'], URP_2D_matches=6
[PASS] stdio:resources/list+read: resources=6, constraints=CTX-01..04
[PASS] stdio:prompts/list+get: prompts=['webgl-feature-review', 'unity-test-plan']
[PASS] streamable_http:POST /mcp: endpoint=http://127.0.0.1:60206/mcp, feature=FEAT-04

Summary: 5/5 T02 dual-transport MCP client checks passed.
```

#### B. Kết quả gọi sống `unityMCP` (`http://127.0.0.1:8080/mcp`) từ Antigravity Host
- `list_resources(ServerName="unityMCP")`: Trả về **`19` live resources**.
- `read_resource("mcpforunity://project/info")`:
  - `projectName`: `"A Dark World"` · `unityVersion`: `"6000.7.1f1"` · `platform`: `"StandaloneWindows64"`
- `read_resource("mcpforunity://editor/state")`:
  - `instance_id`: `"A Dark World@85ee46e2fb1dfb94"` · `active_scene`: `"Assets/Scenes/SampleScene.unity"` · `ready_for_tools`: `true`
- `read_resource("mcpforunity://tool-groups")`: Liệt kê `10` nhóm tool (`core` bật mặc định `25` tools; `9` nhóm chuyên biệt khác tắt mặc định để tiết kiệm ngữ cảnh).
- `call_mcp_tool("unityMCP", "read_console", {"action": "get", "count": "5"})`: Trả về `5` log thật từ Unity Console (`success: true`).
- `call_mcp_tool("unityMCP", "find_gameobjects", {"search_method": "by_name", "search_term": "Main Camera"})`: Trả về GameObject thật `instanceIDs: [32695]`.

#### C. Ảnh chụp Antigravity Client gọi trực tiếp `adarkworld-project-mcp` (`stdio`)
- **Kiểm tra trạng thái kết nối trong Antigravity (tab `Plugins > Installed`):** xác nhận cả `adarkworld-project-mcp` (`stdio`) lẫn `unityMCP` (`HTTP`) đều sáng xanh.

![Kết nối MCP Servers trong Antigravity](./screenshots/MCP_Server_Connection.png)

- **Gọi thật `adarkworld-project-mcp/search_project_specs` (`query: "URP 2D"`) và đọc resource `adarkworld://project/constraints` trong New Chat:** trả về đúng `6` kết quả (`FEAT-01` & `FEAT-04`) cùng `CTX-01..04`.

![Antigravity gọi adarkworld-project-mcp/search_project_specs](./screenshots/MCP_Server_Tool_call_test.png)

### 3. Chỗ còn vướng & Mục chưa chắc
- **Build Target trong Unity Editor hiện đang là `StandaloneWindows64`:** Kết quả `mcpforunity://project/info` cho thấy Unity Editor đang để platform mặc định là `StandaloneWindows64`; khi bước vào giai đoạn dựng PoC thực tế cần chuyển sang `WebGL` để kiểm thử build trên trình duyệt.
