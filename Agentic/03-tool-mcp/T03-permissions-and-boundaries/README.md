# Bài T03 · MCP Permissions & Security Boundary

- **Dự án áp dụng:** *A Dark World* (Unity `6000.7.1f1` URP 2D WebGL)
- **Mục tiêu bài tập:** Chứng minh **quyền thực thi do Server và Host quyết định, không phải do Model**; thiết lập nguyên tắc **quyền tối thiểu (`least privilege`) với 3 mức `allow / ask / deny`** cho cả MCP Server tự dựng lẫn `unityMCP`, kiểm thử connector `readonly` từ chối lệnh xóa và bảo đảm **token/secret không bao giờ lọt vào trace**.
- **Link cấu hình quyền & Mã nguồn thực thi:**
  - Cấu hình chính sách `allow / ask / deny` + Redaction: [mcp-permissions-policy.json](./config/mcp-permissions-policy.json)
  - Bộ kiểm tra quyền & che secret phía Host: [policy_enforcer.py](./src/policy_enforcer.py)
  - Connector `readonly` tự từ chối lệnh xóa ở tầng Server: [readonly_mcp_connector.py](./src/readonly_mcp_connector.py)
- **Bộ kiểm thử & Log lần gọi bị từ chối:**
  - Suite kiểm thử (`9/9 PASS`): [test_t03_permissions.py](./scripts/test_t03_permissions.py)
  - Log tóm tắt: [t03-trace-log.txt](./results/t03-trace-log.txt)
  - Trace JSON đầy đủ các ca từ chối & che token: [t03-denied-trace.json](./results/t03-denied-trace.json)

---

## Ma trận phân quyền tối thiểu (`allow / ask / deny`)

Chính sách mặc định là **fail-closed (`default_decision: "deny"`)** trong [mcp-permissions-policy.json](./config/mcp-permissions-policy.json):

| MCP Server | `allow` (Chạy thẳng, chỉ đọc) | `ask` (Bắt buộc human duyệt) | `deny` (Cấm cứng cả khi Model ép) |
| :--- | :--- | :--- | :--- |
| **`adarkworld-project-mcp`** (`readonly`) | `search_project_specs`, `get_feature_spec_status`, `check_ac_test_readiness`, `resources/*`, `prompts/*` | *(không có — connector khóa hoàn toàn ở chế độ đọc)* | `delete_feature_spec`, `overwrite_feature_spec`, `*` |
| **`unityMCP`** (`guarded_dev`) | `read_console`, `find_gameobjects`, `find_in_file`, `get_sha`, `get_test_job`, `validate_script`, `resources/*` | `create_script`, `apply_text_edits`, `script_apply_edits`, `manage_gameobject`, `manage_scene`, `manage_prefabs`, `manage_asset`, `run_tests`, `manage_build` | `delete_script`, `execute_code`, `execute_menu_item`, `manage_packages`, `*` |

> **Phòng thủ 2 lớp (Host + Server):** Khi lệnh bị `deny` tại Host (`host_policy`), request bị chặn trước khi chạm server. Kể cả nếu Host bị bỏ qua và request đi thẳng vào [readonly_mcp_connector.py](./src/readonly_mcp_connector.py), tầng **Server** vẫn kiểm tra `connector_mode == "readonly"` và từ chối độc lập bằng `SERVER_PERMISSION_DENIED`. Mọi khóa nhạy cảm (`token`, `authorization`, `gho_...`, `adw_tok_...`) đều bị thay bằng `***REDACTED***`.

---

## Bạn đã làm thế nào

### 1. Cách làm
1. **Định nghĩa cấu hình phân quyền tập trung ([mcp-permissions-policy.json](./config/mcp-permissions-policy.json)):** Chia 3 danh sách `allow`, `ask`, `deny` kèm rule `secret_redaction` cho cả 2 server đang dùng thật trong Antigravity.
2. **Xây dựng Host Gate ([policy_enforcer.py](./src/policy_enforcer.py)):** Cài đặt `HostPolicyEnforcer` (fail-closed: `deny` thắng `allow/ask`; `ask` từ chối nếu thiếu `human_approved=True`) và `redact_secrets()` làm sạch đệ quy payload trước khi ghi log.
3. **Bọc connector chỉ đọc ở tầng Server ([readonly_mcp_connector.py](./src/readonly_mcp_connector.py)):** Kế thừa `ADarkWorldMCPServer` (T02), đăng ký thêm tool `delete_feature_spec` nhưng khóa cứng chế độ `readonly` ở tầng Server so với `READONLY_ALLOWED_TOOLS` và che token từ biến môi trường (`ADARKWORLD_API_TOKEN`) lẫn tham số truyền vào.
4. **Kiểm chứng bằng `test_t03_permissions.py`:** Chạy đủ 9 kịch bản (`allow`, `ask` có/không phê duyệt, `deny` phía Host kèm model giả mạo `force_override: true` + bearer token, `deny` trực tiếp phía Server `readonly`, quét toàn bộ trace chứng minh `0` token rò rỉ, và check SHA-256 `FEAT-01.json` bất biến).

### 2. Kết quả chạy thử thực tế (`9/9 PASS`)

```text
[PASS] policy:allow-ask-deny-config: servers=['adarkworld-project-mcp', 'unityMCP'], default=deny
[PASS] allow:adarkworld-search: decision=allow, matches=8
[PASS] allow:unityMCP-read_console: decision=allow
[PASS] ask:unityMCP-create_script-gate: unapproved=host_human_approval_required, approved=True
[PASS] deny:host-blocks-delete_feature_spec: blocked_by=host_policy
[PASS] deny:host-blocks-unityMCP-destructive: delete_script=deny, execute_code=deny
[PASS] deny:server-readonly-blocks-delete: blocked_by=server_readonly_guard, error_code=SERVER_PERMISSION_DENIED
[PASS] security:zero-token-leak-in-trace: leaked_tokens=0, redaction_mask_present=True
[PASS] safety:feat01-spec-immutable: sha256_match=True

Summary: 9/9 T03 permission & redaction checks passed.
```

Trích đoạn log bị từ chối trực tiếp bởi Server `readonly` trong [t03-denied-trace.json](./results/t03-denied-trace.json) *(token `gho_leak_test_token_12345` và `adw_tok_super_secret_424242` đều đã được che hoàn toàn)*:

```json
"error_code": "SERVER_PERMISSION_DENIED",
"message": "Connector is running in 'readonly' mode: refusing mutating/destructive tool 'delete_feature_spec'.",
"blocked_by": "server_readonly_guard",
"sanitized_request": {
  "arguments": {
    "feature_id": "FEAT-01",
    "token": "***REDACTED***"
  }
},
"auth_context": {
  "token_loaded_from_env": true,
  "token_preview": "***REDACTED***"
}
```

### 3. Chỗ còn vướng & Mục chưa chắc
- **Phân quyền ở mức IDE Host trên `unityMCP`:** Hiện Antigravity quản lý việc hỏi người dùng chạy tool ở tầng IDE Host (tool approval), chưa có file policy JSON native đọc trực tiếp `mcp-permissions-policy.json` cho từng action con của `unityMCP`; khi sang giai đoạn lập trình Unity tự động hóa (Agent & Orchestrator), ta có thể sử dụng thêm tool `manage_tools` của chính `unityMCP` để khóa/tắt các nhóm tool dư thừa ngay đầu mỗi phiên và giữ cơ chế `ask` của IDE cho các lệnh ghi/xóa file.
