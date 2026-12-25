# FEAT-02: Chiến Đấu Roguelike 2D Pixel (Roguelike Combat)

## Bối cảnh & Mục tiêu
Thay thế cơ chế bấm nút đánh/bắn dạng idle của *A Dark Room* bằng chiến đấu hành động góc nhìn top-down 2D pixel lấy cảm hứng từ *Soul Knight* và *Enter the Gungeon*.

## Yêu cầu chức năng
1. **Di chuyển & Ngắm bắn:**
   - Nhân vật di chuyển 8 hướng bằng `WASD` hoặc phím mũi tên với tốc độ cơ bản `5.0` units/giây (chuẩn hóa vector chéo để không đi nhanh hơn khi bấm chéo).
   - Vũ khí xoay hướng theo vị trí con trỏ chuột trong không gian thế giới 2D.
2. **Bắn / Tấn công có kiểm soát (chống spam nút):**
   - Nhấn hoặc giữ chuột trái để bắn theo tốc độ bắn (`fire_rate`) định sẵn trong cấu hình vũ khí (ví dụ vũ khí khởi đầu `Rusty Pistol`: `2` phát/giây, băng đạn `6` viên, thời gian nạp đạn `1.2` giây).
   - Nếu băng đạn bằng `0` và người chơi tiếp tục bấm bắn, tự động kích hoạt nạp đạn thay vì bắn không giới hạn; không rút ngắn thời gian hồi chiêu bằng cách click chuột liên tục.
3. **Né đòn (Dodge Roll):**
   - Nhấn `Space` để lướt nhanh theo hướng đang di chuyển (nếu đứng yên thì lướt theo hướng ngắm) trong `0.25` giây.
   - Trong `0.20` giây đầu của cú lướt, nhân vật có bất tử tạm thời (i-frames), bỏ qua sát thương từ đạn hoặc va chạm kẻ địch.
   - Cú lướt có cooldown `1.0` giây và hiển thị trạng thái sẵn sàng trên HUD.
4. **Va chạm & Máu:**
   - Nhân vật có `5` điểm máu (HP); mỗi lần trúng đòn khi không có i-frame trừ `1` HP và kích hoạt `0.5` giây nhấp nháy miễn nhiễm sát thương tiếp theo. Khi HP về `0`, chuyển trạng thái `Defeated`.
5. **Asset placeholder:** Sprite nhân vật, đạn, kẻ địch cơ bản (Slime/Shadow Stalker), hiệu ứng trúng đòn và SFX bắn/né đòn được phép sinh bằng Agent và tách qua ScriptableObject cấu hình vũ khí.

## Ngoài phạm vi (Out of Scope)
- Hệ thống nhiều tầng vũ khí hiếm (rarity) và buff/perk thụ động phức tạp.
- Chế độ co-op nhiều người chơi.
