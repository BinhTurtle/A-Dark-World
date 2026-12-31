# Bài M02 · Delegation Contracts

- **Dự án áp dụng:** *A Dark World* (`FEAT-03: Active Gathering`, kết hợp chuẩn pixel *Soul Knight* đời đầu)
- **Mục tiêu bài tập:** Giao việc cho agent con chỉ thông qua một **bản hợp đồng giao việc tự đủ (`Delegation Contract`)** có đủ **Mục tiêu (`Goal`), Phạm vi (`Scope`), Đầu vào (`Inputs`), Công cụ (`Tools`), Định dạng đầu ra (`Output Schema`) và Điều kiện dừng (`Stop Conditions`)**; agent con tự hoàn thành không cần hỏi lại và trả kết quả **kèm bằng chứng trích dẫn xác minh được**.
- **Link bản giao việc, kết quả agent con trả về & bộ kiểm chứng:**
  - Bản giao việc tự đủ (Markdown & JSON): [DELEGATE-M02-FEAT03.md](./contracts/DELEGATE-M02-FEAT03.md) · [DELEGATE-M02-FEAT03.json](./contracts/DELEGATE-M02-FEAT03.json)
  - Kết quả agent con (`m02-contract-worker`, model `flash`) trả về: [m02-worker-result.json](./results/m02-worker-result.json)
  - Script kiểm chứng độ chính xác & bằng chứng nguyên văn: [verify_m02_contract.py](./scripts/verify_m02_contract.py)

---

## Cấu trúc 6 phần của Bản giao việc ([`DELEGATE-M02-FEAT03.md`](./contracts/DELEGATE-M02-FEAT03.md))

| Thành phần | Quy định trong hợp đồng `DELEGATE-M02-FEAT03` |
| :--- | :--- |
| **1. Goal** | Audit `FEAT-03` (thu thập tài nguyên kiểu *Stardew Valley*) lấy bảng phân loại AC, danh sách `missing_context` và ánh xạ chuẩn pixel *Soul Knight* đời đầu kèm bằng chứng nguyên văn. |
| **2. Scope** | Chỉ đọc 2 file được cấp; **cấm** đọc `FEAT-01/02/04/05`, cấm sửa file, cấm chạy shell hoặc gọi MCP tool. |
| **3. Inputs** | Chỉ rõ 2 đường dẫn cố định: `outputs/FEAT-03.json` và `references/soul-knight-pixel-spec.md`. |
| **4. Tools** | Chỉ mở **`read_file`** (`EnableWriteTools=false`, `EnableMCPTools=false`, `EnableSubagentTools=false`). |
| **5. Output** | Raw JSON có `contract_id`, `feature_id`, `ac_summary`, `missing_context_topics`, `pixel_asset_mapping`, tối thiểu `3` mục `evidence` kèm `source_quote` nguyên văn, và `stop_reason`. |
| **6. Stop Conditions** | Dừng ở `completed` khi xong đủ schema + bằng chứng; dừng ngay ở `blocked` nếu thiếu/hỏng file đầu vào (tuyệt đối không tự bịa số liệu hay hỏi lại parent). |

---

## Bạn đã làm thế nào

### 1. Cách làm
1. Soạn bản hợp đồng 6 phần tại [DELEGATE-M02-FEAT03.md](./contracts/DELEGATE-M02-FEAT03.md) và đăng ký subagent `m02-contract-worker` (`EnableWriteTools=false`).
2. Giao việc cho subagent (`conversationId: 3da01c43-61cd-4cda-b221-f6ae1d2447e1`) **chỉ bằng đường dẫn tới file hợp đồng** — yêu cầu không hỏi lại.
3. Dùng [verify_m02_contract.py](./scripts/verify_m02_contract.py) đối chiếu toàn bộ con số và từng câu trích dẫn `source_quote` trong [m02-worker-result.json](./results/m02-worker-result.json) ngược lại với 2 file gốc trên đĩa.

### 2. Kết quả chạy thử thực tế (`4/4 PASS`)

Subagent hoàn thành trong 1 lượt (`follow_up_questions_asked: 0`, `stop_reason: "completed"`), trả về đúng `11` AC (`6` EditMode, `5` PlayMode, `0` WebGL), `7` topic `missing_context`, bảng map `16x16` / `24x24` (`24fps` stepped keyframes), và `6` bằng chứng nguyên văn:

```text
[PASS] contract:has-all-6-sections: sections=['goal', 'scope', 'inputs', 'tools', 'output', 'stop_conditions']
[PASS] worker:exact-ac-counts: total=11/11, by_method={'unity_editmode_test': 6, 'unity_playmode_test': 5, 'webgl_manual_check': 0}
[PASS] worker:exact-missing-context-topics: topics=7/7
[PASS] worker:verbatim-evidence-verified: verified=6/6 verbatim quotes

Summary: 4/4 M02 delegation contract checks passed.
```

### 3. Chỗ còn vướng & Mục chưa chắc
- **Chi phí bảo trì hợp đồng khi đường dẫn file thay đổi:** Vì phần `Inputs` trong hợp đồng ghi đường dẫn tuyệt đối/tương đối cố định, nếu cấu trúc thư mục tái cấu trúc sau này thì cần đồng bộ lại hợp đồng hoặc truyền `repo_root` làm biến môi trường/tham số chuẩn.
