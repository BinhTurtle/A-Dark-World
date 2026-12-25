# FEAT-01: Ngọn Lửa & Trại Sinh Tồn (Campfire Survival Core Loop)

## Bối cảnh & Mục tiêu
Lấy cảm hứng từ giai đoạn mở đầu của *A Dark Room*, người chơi bắt đầu tại một khu trại pixel 2D tối tăm chỉ có đống lửa sắp tàn. Khác với bản gốc chỉ có chữ, khu trại được hiển thị bằng pixel art 2D với vòng sáng xung quanh đống lửa và một bảng nhật ký (event log) gọn ở góc màn hình.

## Yêu cầu chức năng
1. Khi bắt đầu lượt chơi mới, đống lửa ở trạng thái `Dying` (mức nhiên liệu `10 / 100`), bán kính ánh sáng 2D quanh lửa thu nhỏ chỉ đủ nhìn thấy nhân vật và đống củi cạnh bên.
2. Người chơi di chuyển đến gần đống lửa và nhấn phím tương tác (`E` hoặc click nút `Stoke Fire` trên UI) để bỏ `1` đơn vị `Wood` vào lửa:
   - Mức nhiên liệu tăng thêm `25` (tối đa `100`).
   - Đống lửa có thời gian hồi giữa hai lần nhóm là `2.0` giây để tránh spam vô nghĩa.
3. Mỗi `1.0` giây trôi qua, đống lửa tiêu hao `1` đơn vị nhiên liệu. Khi nhiên liệu ở mức:
   - `0`: trạng thái `Dead` (tối hoàn toàn trừ vùng sáng tối thiểu quanh nhân vật).
   - `1–30`: trạng thái `Flickering` (ánh sáng nhỏ).
   - `31–70`: trạng thái `Burning` (ánh sáng trung bình).
   - `71–100`: trạng thái `Roaring` (ánh sáng lớn, mở rộng tầm nhìn toàn khu trại).
4. Khi lần đầu đống lửa đạt trạng thái `Burning` hoặc `Roaring`, một dòng nhật ký xuất hiện trong Event Log và một NPC thợ xây/người lạ đầu tiên xuất hiện ở rìa trại để mở khóa bàn chế tạo.
5. Cần sprite pixel cho đống lửa ở 4 trạng thái + hiệu ứng ánh sáng URP 2D + âm thanh tiếng lửa cháy (có thể dùng asset placeholder do Agent tạo).

## Ngoài phạm vi (Out of Scope)
- Hệ thống thời tiết (mưa làm tắt lửa nhanh hơn) chưa làm ở bản PoC.
- Hệ thống xây nhiều công trình phức tạp ngoài bàn chế tạo đầu tiên.
