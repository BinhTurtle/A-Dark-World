# FEAT-04: Thám Hiểm Thế Giới & Sinh Bản Đồ Phức Hợp (Overworld Exploration & Dungeon Crawler)

## Bối cảnh & Mục tiêu
Kết hợp cấu trúc thám hiểm thế giới lớn của *A Dark Room* với trải nghiệm chiến đấu dungeon hành động của *Soul Knight / Enter the Gungeon*:
- **Tầng 1 — Bản đồ thế giới (Overworld):** Một bản đồ thế giới lớn xung quanh trại/làng chính, bao phủ bởi sương mù chiến tranh (Fog of War), chứa nhiều địa điểm thám hiểm (ví dụ: `Abandoned Town`, `Iron Mine`, `Coal Mine`, `Sulfur Mine`, `Ruined City`).
- **Tầng 2 — Thám hiểm địa điểm (Dungeon Crawler):** Khi người chơi đi tới một địa điểm trên Overworld và chọn tiến vào, game sinh ra một màn chơi dạng **Dungeon Crawler** (các phòng nối nhau và khu vực chiến đấu/thu thập tài nguyên theo lối roguelike 2D pixel).

## Yêu cầu chức năng
1. **Bản đồ thế giới (Overworld):**
   - Sinh bản đồ thế giới theo `seed` (tách thuần dữ liệu C# khỏi Tilemap/UI để kiểm thử EditMode được), đặt làng/trại chính làm tâm xuất phát và rải các địa điểm (`POI`) theo vùng.
   - Áp dụng Fog of War: ô/vùng chưa đi qua bị che tối; khi nhân vật di chuyển qua trên Overworld, vùng xung quanh được mở sáng và lưu trạng thái đã khám phá.
   - Khi di chuyển trên Overworld bên ngoài đường an toàn, người chơi có xác suất gặp **Random Encounter** (giao tranh ngắn hoặc sự kiện nguy hiểm).
2. **Địa điểm Một Lần vs. Outpost & Đường Mòn (Trail):**
   - Các địa điểm được phân loại rõ:
     - **Địa điểm chuyển thành Outpost** (ví dụ `Abandoned Town`, `Ruined City`): sau khi thám hiểm/dọn xong sẽ biến thành **Outpost** và tự động thiết lập một **Đường Mòn (Trail)** nối về làng/trại chính.
     - **Địa điểm một lần (One-time Location)** (ví dụ các mỏ tài nguyên đặc thù hoặc phế tích nhỏ): thám hiểm xong là hoàn tất, không biến thành Outpost.
   - **Chức năng Outpost:** Cho phép người chơi nạp lại đồ ăn/nước uống (tiếp tế sinh tồn) khi dừng chân tại Outpost.
   - **Cơ chế Đường Mòn (Trail) cải tiến:** Mặc định khi vừa mở khóa, đi trên Đường Mòn **chỉ giảm xác suất gặp Random Encounter** (không loại bỏ hoàn toàn). Người chơi cần **nâng cấp Đường Mòn** thì mới loại bỏ hoàn toàn Random Encounter trên tuyến đường đó.
3. **Thám hiểm bên trong Địa điểm (Dungeon Crawler):**
   - Khi bước vào một địa điểm, thuật toán Dungeon Generator tạo cấu trúc các phòng nối nhau dựa trên `seed`, đảm bảo luôn có đường đi hợp lệ từ phòng vào đến phòng mục tiêu/boss/lối thoát.
   - Bên trong dungeon áp dụng cơ chế chiến đấu roguelike (`FEAT-02`) và có thể chứa node tài nguyên đặc thù (`FEAT-03`).

## Phần chưa chốt (cần làm rõ thêm trước khi Agent code)
- Chưa chốt kích thước lưới Overworld (ví dụ `41x41` hay `61x61` ô) và bán kính mở Fog of War.
- Chưa chốt con số xác suất Random Encounter cơ bản trên Overworld, mức giảm khi đi trên Đường Mòn cấp 1, và chi phí/tài nguyên để nâng cấp Đường Mòn lên cấp miễn nhiễm.
- Chưa chốt số phòng trung bình trong mỗi Dungeon (ví dụ `5–8` phòng) và quy tắc xử lý hành trang khi người chơi bị đánh bại trong Dungeon (mất toàn bộ đồ đang mang hay giữ một phần).
- Chưa chốt danh sách cụ thể địa điểm nào trở thành Outpost so với địa điểm một lần ở bản PoC.

## Asset dự kiến
- Tilemap pixel cho Overworld (vùng tối, sương mù, đường mòn, icon Outpost/POI) và Tilemap pixel cho Dungeon (sàn, tường, cửa phòng).
- UI tối giản phân biệt chế độ Overworld và Dungeon, SFX bước chân / mở cổng / cảnh báo Random Encounter (placeholder do Agent sinh, tách qua config asset).
