# Bài M01 · Agent Multiplexing

- **Dự án áp dụng:** *A Dark World* (`FEAT-02: Roguelike Combat & Movement`, Unity `6000.7.1f1` URP 2D WebGL)
- **Mục tiêu bài tập:** Chạy song song nhiều phiên agent với **ngữ cảnh tách biệt trên các git worktree/branch riêng** (`m01/*`), bảo đảm **không có 2 phiên nào cùng sửa 1 file**, đẩy đủ các branch lên GitHub rồi **gộp sạch vào `main`** và kiểm chứng hậu gộp.

---

## Link 3 Branch song song trên GitHub & Kết quả sau khi gộp

*(Các branch `m01/*` được giữ nguyên trên GitHub để mentor đối chiếu từng phiên tách biệt)*

| Phiên / Vai trò | Git Branch & Link GitHub | Commit | Tập file sở hữu độc quyền (`0` trùng lặp) |
| :--- | :--- | :---: | :--- |
| **Session 1 (`m01-combat-tester`)** | https://github.com/BinhTurtle/A-Dark-World/tree/m01/combat-tests | `05c812d` | `work/tests/`: [FEAT02EditModeTests.cs](./work/tests/FEAT02EditModeTests.cs) · [FEAT02PlayModeTests.cs](./work/tests/FEAT02PlayModeTests.cs) · [FEAT02WebGLPlayTestChecklist.md](./work/tests/FEAT02WebGLPlayTestChecklist.md) |
| **Session 2 (`m01-combat-documenter`)** | https://github.com/BinhTurtle/A-Dark-World/tree/m01/combat-docs | `890051e` | `work/docs/`: [combat-api-spec.md](./work/docs/combat-api-spec.md) · [soul-knight-combat-sprites.md](./work/docs/soul-knight-combat-sprites.md) |
| **Session 3 (`m01-combat-reviewer`)** | https://github.com/BinhTurtle/A-Dark-World/tree/m01/combat-review | `bbdfd38` | `work/review/`: [combat-webgl-audit.md](./work/review/combat-webgl-audit.md) |

- **Báo cáo kiểm chứng không xung đột & hậu gộp:** [verify_m01_multiplexing.py](./scripts/verify_m01_multiplexing.py) · [m01-reconciliation.json](./results/m01-reconciliation.json)

---

## Bạn đã làm thế nào

### 1. Cách làm
1. **Khởi tạo 3 git worktree thật từ cùng commit gốc `26e3487`:** `../_m01_wt/combat-tests` (`m01/combat-tests`), `../_m01_wt/combat-docs` (`m01/combat-docs`), và `../_m01_wt/combat-review` (`m01/combat-review`).
2. **Định nghĩa và chạy song song 3 subagent `flash` có ngữ cảnh cô lập:** Mỗi subagent chỉ đọc các tài liệu cần cho vai trò mình và chỉ ghi vào thư mục riêng (`work/tests/`, `work/docs/`, `work/review/`).
3. **Commit & Push cả 3 branch lên GitHub**, dọn 3 worktree tạm, và merge `--no-ff` lần lượt cả 3 branch vào `main` không gặp bất kỳ xung đột nào.
4. **Chạy [verify_m01_multiplexing.py](./scripts/verify_m01_multiplexing.py)** kiểm tra `git diff --name-only` liên nhánh (`overlap = 0`) và kiểm định toàn bộ bộ test `FEAT-02` sau gộp bằng `check_static_bans.py` và `validate_generated_tests.py`.

### 2. Kết quả chạy thử thực tế (`4/4 PASS`)

```text
[PASS] multiplex:disjoint-branch-files: counts={tests:3, docs:2, review:1}, overlap=0
[PASS] merge:all-6-files-present-on-main: present=6/6
[PASS] verify:merged-tests-static-ban-clean: [CLEAN] Scanned 2 file(s): 0 static ban violations found.
[PASS] verify:merged-tests-ac-coverage: [PASS] Attempt 1/3 — FEAT-02: All 5 validation gates passed across 13 Acceptance Criteria.

Summary: 4/4 M01 multiplexing & merge checks passed.
```

### 3. Chỗ còn vướng & Mục chưa chắc
- **Xung đột `git-lfs filter-process` trên worktree khi chạy trong sandbox Windows:** Lệnh `git status` quét toàn worktree trong sandbox vướng `NtCreateDirectoryObject` của `git-lfs` cho các file PNG/LFS có sẵn; các lệnh git thao tác `.git/` hoặc quét LFS cần chạy với quyền ghi `.git/` hoặc giới hạn path hẹp.
- **Giữ nguyên 3 branch `m01/*` trên remote:** Khác với S07 (xóa branch sau merge), 3 branch `m01/*` được giữ lại trên GitHub để mentor đối chiếu đúng từng phiên độc lập.
