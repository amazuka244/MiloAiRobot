// ============================================================
// MODULE: button — NÚT BOOT (nút nói + xóa cấu hình)
// Nhiệm vụ : Đọc nút BOOT trên bo (GPIO0). Giữ để nói; giữ 3 giây
//            ngay lúc bật nguồn = xóa cấu hình.
// Thay thế : Lắp nút ngoài (GPIO10) thì đổi PIN_TALK_BTN trong
//            robot_config.h, không sửa module này.
// ============================================================
#pragma once
void buttonBegin();
bool buttonHeld();               // true khi đang giữ nút
bool buttonWipeRequested();      // giữ đủ 3s lúc khởi động
