# FEAT-03: Thu Thập Tài Nguyên Chủ Động (Active Resource Gathering)

## Bối cảnh & Mục tiêu
Thay thế cơ chế thu thập tài nguyên thụ động theo thời gian của *A Dark Room* bằng lối chơi tương tác chủ động kiểu *Stardew Valley* / *Graveyard Keeper*: người chơi trực tiếp điều khiển nhân vật đến gần cây, đá hoặc bụi thảo mộc và dùng công cụ để khai thác.

## Yêu cầu chức năng
1. **Tương tác Node tài nguyên:**
   - Mỗi node tài nguyên (ví dụ: `Dead Tree` cho `Wood`, `Iron Vein` cho `Stone/Ore`) có độ bền (`node_hp = 3`).
   - Khi người chơi đứng trong tầm tương tác (`<= 1.5` units), hướng mặt về node và nhấn chuột phải hoặc phím `F`, nhân vật thực hiện động tác vung công cụ (thời gian `0.4` giây khóa spam động tác).
2. **Stamina:**
   - Nhân vật có thanh thể lực (`max_stamina = 50`). Mỗi lần vung công cụ trúng hoặc dùng công cụ tiêu hao `2` stamina.
   - Khi `stamina < 2`, nhân vật không thể thực hiện hành động khai thác và UI hiển thị cảnh báo ngắn `"Exhausted"`.
   - Nghỉ gần đống lửa ở trại (khi lửa đang cháy) hồi `5` stamina/giây.
3. **Rơi vật phẩm & Nhặt đồ:**
   - Khi `node_hp` giảm về `0`, node biến mất (hoặc chuyển sang gốc cây chờ hồi sinh ở ngày/chu kỳ sau), đồng thời sinh ra `2–3` vật phẩm pixel rơi trên mặt đất với lực nảy nhẹ.
   - Khi nhân vật đi vào bán kính nam châm (`1.2` units), vật phẩm tự động bay về nhân vật và cộng vào kho đồ (kèm SFX nhặt đồ).
4. **Asset placeholder:** Tile/sprite node tài nguyên (nguyên vẹn & bị phá), icon vật phẩm rơi, SFX chặt/đào và nhặt đồ dùng placeholder có thể thay thế qua Resource Node Data (`ScriptableObject`).

## Ngoài phạm vi (Out of Scope)
- Hệ thống tự động hóa bằng công nhân/zombie như cuối game *Graveyard Keeper*.
- Canh tác trồng trọt theo mùa (farming seasons).
