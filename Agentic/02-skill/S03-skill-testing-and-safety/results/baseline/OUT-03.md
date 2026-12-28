### Code Review: [CleanInventoryLogic.cs](file:///d:/Agentic%20Practice%20-%20A%20Dark%20World/A%20Dark%20World/Agentic/02-skill/S03-skill-testing-and-safety/fixtures/CleanInventoryLogic.cs)

#### Tổng quan
File là pure C# (`using System;`), tách biệt khỏi `MonoBehaviour`, không dùng API phụ thuộc platform/WebGL hay legacy Input, rất dễ viết unit test (EditMode). Tuy nhiên, trước khi đưa vào project Unity thực tế, cần lưu ý một số điểm về logic cấu hình, phạm vi tính năng và tổ chức namespace.

---

#### Các điểm cần lưu ý / cải thiện

1. **Biến `_config` được lưu nhưng chưa sử dụng (CleanInventoryLogic.cs#L15-L21)**
   - `CleanInventoryLogic` nhận `InventoryRulesConfig config` (`maxSlots`, `maxStackPerSlot` ở L6-L11) và gán vào `_config`, nhưng `_config` không được đọc ở bất kỳ đâu trong class.
   - `initialWood` chỉ được clamp `>= 0` (`Math.Max(0, initialWood)` ở L21), chưa kiểm tra giới hạn sức chứa theo `maxSlots * maxStackPerSlot`, cũng chưa validate trường hợp `maxSlots <= 0` hoặc `maxStackPerSlot <= 0`.

2. **Thiếu thao tác thêm tài nguyên và event/feedback (nếu dùng cho gameplay thật)**
   - Class hiện chỉ có `WoodCount` (L24) và `TryConsumeWood(int amount)` (L26-L35). Nếu đưa vào gameplay chính, thường sẽ cần thêm `TryAddWood` và cơ chế thông báo thay đổi.

3. **Validation giá trị đầu vào nhất quán (L18-L35)**
   - `TryConsumeWood(int amount)` chặn tốt `amount <= 0` và `_woodCount < amount`.

4. **Namespace và vị trí file khi đưa vào project (L1, L4)**
   - File đang mang comment fixture kiểm thử và `namespace ADarkWorld.Fixtures`.

---

#### Kết luận
- **Trạng thái hiện tại:** Code sạch, an toàn cho WebGL và dễ unit test, nhưng mới ở mức **stub/fixture tối giản**.
- **Đề xuất trước khi merge vào project:** Đổi `namespace ADarkWorld.Fixtures`, hoàn thiện việc sử dụng & validate `_config` (hoặc bỏ nếu chưa cần), và bổ sung `TryAddWood` / capacity check nếu dùng cho inventory thật.
