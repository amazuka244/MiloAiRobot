# MILO Desktop Pet — trợ lý ảo đứng trên màn hình

MILO không chỉ ở trong trình duyệt: bản **Desktop Pet** là một chú tắc kè
đứng ở góc màn hình (hoặc tự đi lang thang), lúc nào cũng ở trên cùng.

## Cách chạy (Windows)
- Cần MILO server đang chạy (chạy `MILO.exe` hoặc `run.bat` trước — pet tự
  khởi động server nếu thấy chưa chạy).
- Chạy `desktop\run_pet.bat`, hoặc `python desktop\milo_desktop.py`.
- Đóng gói exe riêng: `python -m PyInstaller desktop\MILODesktop.spec`
  → `dist\MILODesktop\MILODesktop.exe`.

## Cách chơi
- **Tự đi lang thang:** pet đứng yên vài giây rồi tự bước sang chỗ khác
  trên màn hình, chủ yếu ở nửa dưới; kéo thả để đặt nó chỗ khác.
- **Bấm vào pet:** mở khung trò chuyện — gõ câu, MILO trả lời bằng đúng
  bộ não (chat + trí nhớ + nhật ký) và **đọc to bằng giọng neural**.
- **Chuột phải:** mở giao diện đầy đủ trên trình duyệt, chuyển Đứng yên /
  Đi lang thang, hoặc cho MILO nghỉ (thoát).
- Nhân vật là ảnh tắc kè thám hiểm do chủ nhân chọn
  (`desktop/milo-chameleon.png`, đã tách nền trong suốt); thiếu ảnh thì
  pet tự vẽ mặt MILO dự phòng. Cùng ảnh này cũng là nhân vật mặc định
  trên giao diện web (nút 🦎 Tắc kè / 👦 Bạn MILO để đổi qua lại).

## Lưu ý
- Pet chỉ là "mặt tiền": não, trí nhớ, nhật ký đều nằm ở server MILO.
- Giọng nói dùng MP3 neural từ server, phát qua MediaPlayer của Windows.
