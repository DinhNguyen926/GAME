# THE LAST MAGE – Pháp Sư Cuối Cùng

Game hành động nhập vai pixel-art điều khiển bằng **bàn tay 21 điểm ảnh** (`hand_landmarker.task` của MediaPipe) và **Pygame**, xây dựng trọn vẹn theo cốt truyện trong `build.txt`.

## 1. Chuẩn bị & Chạy game

1. Đặt file model **`hand_landmarker.task`** vào thư mục gốc `F:\Nguyen_Lo\hand_landmarker.task` (hoặc `F:\Nguyen_Lo\models\hand_landmarker.task`, hoặc truyền qua `--model <đường_dẫn>`).
2. Cài đặt thư viện (nếu chưa có):
   ```powershell
   pip install -r requirements.txt
   ```
3. Khởi chạy game:
   ```powershell
   python main.py
   ```
   *(Nếu muốn chơi không cần webcam: `python main.py --no-camera`, hoặc chỉ định đường dẫn model: `python main.py --model D:\path\hand_landmarker.task`)*

## 2. Điều khiển bằng Bàn Tay 21 Điểm Ảnh

Game hỗ trợ **1 tay** (vừa di chuyển theo tâm lòng bàn tay vừa tung chiêu bằng cử chỉ) hoặc **2 tay** (tay trái di chuyển Aether, tay phải chọn cử chỉ tung phép):

| Cử chỉ bàn tay (21 điểm ảnh) | Phép thuật / Tác dụng | Mở khóa | Phím dự phòng |
| :--- | :--- | :--- | :--- |
| **Di chuyển lòng bàn tay** | Di chuyển Aether né đòn | Ngay từ đầu | `WASD` / Phím mũi tên |
| **1 Ngón (Chỉ trỏ)** | **Tia Ma Pháp** (*Arcane Bolt*) | Có sẵn (Chương 1) | Chuột trái / Phím `1` |
| **Nắm Đấm (0 ngón)** | **Cầu Lửa** (*Fireball*) — nổ lớn, thiêu đạn nhỏ | Sau Chương 1 (**Arthas**) | Chuột phải / Phím `2` |
| **2 Ngón (Chữ V)** | **Mũi Tên Băng** (*Ice Arrow*) — 3 tia, làm chậm trùm | Sau Chương 2 (**Sylva**) | Phím `3` |
| **3 Ngón Tay** | **Sấm Sét** (*Thunder*) — sét giáng sát thương cực đại | Sau Chương 3 (**Ignar**) | Phím `4` |
| **Xòe Bàn Tay (5 ngón)** | **Khiên Ma Pháp** (*Magical Shield*) — chặn & phản đòn! *(Trước Ch4: hồi Mana nhanh)* | Sau Chương 4 (**Veleria**) | Giữ `Space` / Phím `5` |
| **Chụm Ngón Cái + Trỏ** | Bấm nút Menu / Qua hội thoại / Chọn Kết cục | Luôn bật | `Enter` / `Space` / Click |

- Nhấn **`C`** trong trận để Bật/Tắt khung Camera PiP 21 điểm ảnh.
- Nhấn **`ESC`** trong trận để Tạm dừng.

## 3. Cốt truyện 5 Chương & 2 Kết Cục

- **Chương 1 – Vương Quốc Sụp Đổ**: Trùm **ARTHAS** (*Kỵ Sĩ Sa Ngã*) — Hy sinh • Thưởng: Cầu Lửa
- **Chương 2 – Khu Rừng Bị Lãng Quên**: Trùm **SYLVA** (*Nữ Thần Rừng Xanh*) — Thiên nhiên & thù hận • Thưởng: Mũi Tên Băng
- **Chương 3 – Thành Phố Tro Tàn**: Trùm **IGNAR** (*Thần Lửa*) — Phản bội • Thưởng: Sấm Sét
- **Chương 4 – Thư Viện Đóng Băng**: Trùm **VELERIA** (*Nữ Hoàng Băng Giá*) — Sự thật & nỗi ám ảnh • Thưởng: Khiên Ma Pháp
- **Chương 5 – Ngai Vàng Hư Vô**: Trùm **NOX** (*Vị Vua Vĩnh Hằng*) — Tình yêu, mất mát & bất tử • Thưởng: Mảnh Trái Tim Cuối Cùng
- **2 Kết cục sau Chương 5**:
  1. **Bình Minh Mới (The New Dawn)** — Phá hủy Trái Tim, giải phóng mọi linh hồn.
  2. **Vương Quốc Vĩnh Hằng (The Eternal Kingdom)** — Khôi phục Trái Tim và đối mặt nguy cơ trở thành Nox tiếp theo.
