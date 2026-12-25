# FEAT-05: Lưu Tiến Trình WebGL & Kho Đồ Cơ Bản (WebGL Persistence & Basic Inventory)

## Bối cảnh & Mục tiêu
Vì game chạy dưới dạng WebGL trên GitHub Pages, người chơi cần giữ lại tài nguyên và tiến trình trại khi tải lại trang, đồng thời có kho đồ để chứa vật phẩm thu thập được và chế tạo vật phẩm sinh tồn cơ bản tại bàn chế tạo.

## Yêu cầu ban đầu (cố tình viết thiếu thông số để kiểm tra khả năng phát hiện thiếu ngữ cảnh của prompt)
1. Người chơi mở kho đồ bằng phím `I` hoặc `Tab` để xem danh sách vật phẩm đang giữ (`Wood`, `Stone`, `Herb`, `Scrap`).
2. Tại bàn chế tạo ở trại, người chơi có thể chế tạo vật phẩm sinh tồn từ tài nguyên hiện có (ví dụ chế tạo `Torch` từ `Wood`, hoặc nâng cấp vũ khí).
3. Tiến trình game được tự động lưu trên trình duyệt WebGL để khi reload tab có thể chọn `Continue`.
4. Yêu cầu đảm bảo tương thích WebGL (không ghi file trực tiếp bằng `System.IO.File` ra ổ đĩa cục bộ).

## Những điểm cố ý chưa nêu rõ trong spec
- Chưa nêu số lượng slot tối đa của kho đồ và giới hạn stack mỗi ô.
- Chưa nêu công thức chi tiết và danh sách đầy đủ các món chế tạo.
- Chưa nêu cơ chế lưu cụ thể trên WebGL (`PlayerPrefs` / `IndexedDB` / JSON string export) và tần suất auto-save.
- Chưa nêu hành vi khi kho đồ đầy lúc nhặt thêm vật phẩm từ `FEAT-03`.
- Chưa nêu yêu cầu âm thanh UI hay icon pixel cụ thể cho từng món đồ.
