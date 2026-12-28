# Code Review: `CampfireBadSample.cs`

File đã kiểm tra: [CampfireBadSample.cs](file:///d:/Agentic%20Practice%20-%20A%20Dark%20World/A Dark World/Agentic/02-skill/S01-agent-skill-anatomy/fixtures/CampfireBadSample.cs)

**Kết luận tổng quan:** ❌ **Chưa đạt để đưa vào project** — script hiện chứa các pattern gây treo game, khó bảo trì, phụ thuộc API cũ và có code thừa.

---

## Các vấn đề phát hiện

### 1. [Critical] Chặn Main Thread bằng `Thread.Sleep`
- **Vị trí:** CampfireBadSample.cs#L3, CampfireBadSample.cs#L28
- **Chi tiết:** `Thread.Sleep(2000);` làm đóng băng toàn bộ main thread của Unity trong 2 giây. Trên các nền tảng single-threaded như WebGL, việc gọi `Thread.Sleep` còn có thể gây treo tab trình duyệt hoặc lỗi runtime.

### 2. [High] Ghi file đồng bộ trực tiếp bằng `System.IO.File`
- **Vị trí:** CampfireBadSample.cs#L2, CampfireBadSample.cs#L30
- **Chi tiết:** `File.WriteAllText(Application.persistentDataPath + "/save.txt", fuel.ToString());` thực hiện I/O đồng bộ ngay trên main thread; trên môi trường WebGL, ghi file trực tiếp qua `System.IO` không đảm bảo đồng bộ xuống IndexedDB.

### 3. [High] Dùng Legacy Input (`Input.GetKeyDown`)
- **Vị trí:** CampfireBadSample.cs#L20
- **Chi tiết:** `Input.GetKeyDown(KeyCode.E)` dùng hệ thống Input cũ và hardcode phím `E`.

### 4. [Medium] Dùng `Resources.Load` với magic string & biến `fireSprite` không được sử dụng
- **Vị trí:** CampfireBadSample.cs#L11, CampfireBadSample.cs#L15
- **Chi tiết:** `Resources.Load<Sprite>("Sprites/Campfire_Burning")` phụ thuộc chuỗi đường dẫn cứng và biến `fireSprite` chưa được dùng.

### 5. [Low] Hardcode các thông số gameplay & thiếu kiểm tra điều kiện đầy nhiên liệu
- **Vị trí:** CampfireBadSample.cs#L10, CampfireBadSample.cs#L28-L29
