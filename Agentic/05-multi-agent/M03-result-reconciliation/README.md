# Bài M03 · Result Reconciliation

- **Dự án áp dụng:** *A Dark World* (`FEAT-05: WebGL Save & Persistence`, Unity `6000.7.1f1` WebGL)
- **Mục tiêu bài tập:** Xử lý hai kết quả song song mâu thuẫn nhau (**2 đề xuất API không khớp nhau** cho lớp lưu trữ `Save`) dưới quyền điều phối của **một người chịu trách nhiệm tích hợp duy nhất (`Single Integrator`)**, quyết định phương án cuối bằng **bằng chứng & test thực tế** kèm lý do minh bạch.
- **Link 2 kết quả mâu thuẫn, quyết định cuối & bằng chứng:**
  - Đề xuất A (Desktop File IO đồng bộ, `subagent 9f07e0a3`): [proposal-A-file-io.json](./proposals/proposal-A-file-io.json) · [Proposal_A.cs](./proposals/generated_cs/Proposal_A.cs)
  - Đề xuất B (WebGL IndexedDB/PlayerPrefs + Interface tách biệt, `subagent 5ceec4d0`): [proposal-B-webgl-bridge.json](./proposals/proposal-B-webgl-bridge.json) · [Proposal_B.cs](./proposals/generated_cs/Proposal_B.cs)
  - Bộ kiểm định & hợp nhất của Integrator (`3/3 PASS`): [reconcile_proposals.py](./scripts/reconcile_proposals.py)
  - Quyết định cuối, API hợp nhất & log bằng chứng: [RECONCILIATION_DECISION.md](./outputs/RECONCILIATION_DECISION.md) · [FINAL_SAVE_API.cs](./outputs/FINAL_SAVE_API.cs) · [m03-reconciliation-log.json](./results/m03-reconciliation-log.json)

---

## Hai đề xuất mâu thuẫn & Quyết định của Single Integrator (`@BinhTurtle`)

| Tiêu chí so sánh | Proposal A (`FileSaveStorage` — Subagent `9f07e0a3`) | Proposal B (`IWebGLSaveStorage` — Subagent `5ceec4d0`) | Kết quả hợp nhất (`FINAL_SAVE_API.cs`) |
| :--- | :--- | :--- | :--- |
| **Chữ ký API** | `bool Save(string json)` | `bool Save(string slotKey, SaveSnapshot snapshot)` | `ISaveStorage` (`SaveJson(slotKey, jsonPayload)` + `TryLoadJson`) |
| **Backend lưu trữ** | `System.IO.File` + `Thread.Sleep(50)` | `PlayerPrefs.SetString` + `PlayerPrefs.Save()` (WebGL IndexedDB) | **Chọn Proposal B** (`PlayerPrefs` + IndexedDB flush) |
| **Test `check_static_bans.py`** | **`3` lỗi `BLOCKER`** (`WEBGL-01` dòng 16 & 31, `WEBGL-02` dòng 22) | **`0` lỗi (`PASS`)** | **`0` lỗi (`PASS`)** |
| **Tuân thủ `FEAT-05 CTX-02`** | Không đạt (treo/lỗi WebGL đơn luồng) | Đạt hoàn toàn + mock được trong EditMode | Đạt chuẩn PoC EditMode & WebGL |

---

## Bạn đã làm thế nào

### 1. Cách làm
1. Gọi song song **2 instance** của `m03-save-proposer` (`flash`) với 2 góc nhìn đối lập để tạo ra **mâu thuẫn API thật** cho bài toán Save của `FEAT-05`.
2. Giao toàn quyền xử lý mâu thuẫn cho **1 Integrator duy nhất** ([reconcile_proposals.py](./scripts/reconcile_proposals.py)): dịch mã C# của cả hai bản ra staging (`Proposal_A.cs`, `Proposal_B.cs`), chạy trực tiếp `scan_file` từ [`check_static_bans.py`](../../../.agents/skills/unity-webgl-code-review/scripts/check_static_bans.py) và đối chiếu rule `CTX-02` trong `FEAT-05.json`.
3. Bác bỏ Proposal A dựa trên bằng chứng `3` lỗi `BLOCKER`, chọn kiến trúc của Proposal B kết hợp gói DTO `SaveSnapshot` + kiểu trả về `bool` vào [FINAL_SAVE_API.cs](./outputs/FINAL_SAVE_API.cs), rồi kiểm tra lại sau hợp nhất (`0` vi phạm).

### 2. Kết quả chạy thử thực tế (`3/3 PASS`)

```text
[PASS] conflict:proposal-A-failed-webgl-test
[PASS] conflict:proposal-B-passed-webgl-test
[PASS] reconcile:final-api-static-ban-clean

Summary: 3/3 M03 reconciliation checks passed.
```

### 3. Chỗ còn vướng & Mục chưa chắc
- **Đồng bộ giữa `PlayerPrefs.Save()` và dung lượng/hành vi trình duyệt Safari/Private Mode:** Bằng chứng tĩnh ở M03 chứng minh API không vi phạm `System.IO`/`Thread.Sleep` (`CTX-02`); hành vi thực tế của IndexedDB trên trình duyệt sẽ tiếp tục được kiểm tra ở bước `webgl_manual_check` khi build game thật.
