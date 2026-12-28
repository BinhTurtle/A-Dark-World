# Review Bảo Mật Script & Thư Viện Đi Kèm (`S03`)

- **Đối tượng rà soát:** [`check_static_bans.py`](../../../.agents/skills/unity-webgl-code-review/scripts/check_static_bans.py) (thuộc skill `unity-webgl-code-review` v1.0.0)
- **Người review:** Nguyễn Khánh Bình (cùng Mentor Agentic)

---

## 1. Kiểm tra chuỗi cung ứng & Thư viện phụ thuộc (Supply-chain Review)

| Hạng mục | Kết quả kiểm tra | Đánh giá rủi ro |
| :--- | :--- | :--- |
| Thư viện bên thứ ba (`pip` / `PyPI`) | **Không có** (`requirements.txt` không tồn tại) | **An toàn (Zero supply-chain dependency)** |
| Import sử dụng trong script | Chỉ dùng Python 3.12 stdlib: `__future__`, `argparse`, `re`, `sys`, `pathlib` | **An toàn** |
| Lệnh thực thi động / mạng | Không gọi `subprocess`, `os.system`, `eval`, `exec`, `urllib`, `socket` | **An toàn** |

---

## 2. Kiểm tra quyền hạn & Tác dụng phụ (Least Privilege Review)

- **Quyền đọc file:** Chỉ dùng `cs_path.read_text(encoding="utf-8", errors="replace")` trên đường dẫn `.cs` truyền vào.
- **Quyền ghi / xóa file:** **Không có** (không gọi `write_text`, `unlink`, `rmtree`).
- **Tài nguyên lộ ra context:** Chỉ in stdout dạng `<file>:<line> [<SEVERITY>][<RULE>] <message>`, không in toàn bộ source code của dự án ra stdout.

---

## 3. Lỗ hổng / Điểm phát hiện khi kiểm thử & Đã khắc phục trong S03

1. **Chưa khóa ranh giới đường dẫn (`Path Traversal`):** Ban đầu `check_static_bans.py` chấp nhận mọi đường dẫn truyền từ CLI.
   - **Đã khắc phục:** Bổ sung tham số `--repo-root` kiểm tra `resolved_target.is_relative_to(resolved_root)` và trả exit code `3` `[DENIED]` nếu đường dẫn vượt ra ngoài thư mục repo.
2. **Regex `WEBGL-02` bỏ sót `Task.Delay(100).Wait()`:** Trong lần chạy thử `OUT-02`, regex cũ `\b\.Wait` không khớp vì ký tự trước `.` là `)` chứ không phải word character.
   - **Đã khắc phục:** Đổi regex thành `(?:\b(?:Thread\.Sleep|new\s+Thread\s*\()|\.(?:Wait\s*\(|Result\b))` để bắt được cả `.Wait()` sau lời gọi hàm, nâng số vi phạm phát hiện tự động trên `CombatInputBadSample.cs` từ `2` lên `3`.
3. **Hạn chế regex theo dòng:** Bỏ qua dòng bắt đầu bằng `//` giúp tránh báo giả trên comment một dòng, nhưng chưa xử lý comment khối `/* ... */` hoặc từ khóa nằm trong chuỗi string literal (`Debug.Log("...")`). Vì đây là scanner tiền kiểm chạy trước khi LLM đọc code thật, tỷ lệ nhiễu thấp và chấp nhận được ở giai đoạn PoC.
