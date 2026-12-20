// ============================================================
// MODULE: ota_update — NÂNG CẤP FIRMWARE ONLINE
// Nhiệm vụ : (1) Lúc khởi động hỏi server /firmware/manifest, có bản
//            MỚI HƠN thì tải /firmware.bin theo luồng ghi flash +
//            tính SHA-256 tăng dần (không cần PSRAM); sai hash hủy, giữ bản cũ.
//            (2) ArduinoOTA: nạp qua Wi-Fi từ Arduino IDE (cổng
//            mạng "robot-mini").
// Điều kiện: Partition Scheme có OTA khi nạp USB lần đầu.
// Thay thế : Đổi kênh cập nhật (vd HTTPS, server riêng) sửa module này.
// ============================================================
#pragma once
void otaBegin();          // bật ArduinoOTA (sau khi Wi-Fi nối xong)
void otaCheckUpdate();    // hỏi server có bản mới không
void otaLoop();           // gọi trong loop()
// Bản mới khởi động ổn định thì gọi để xác nhận hợp lệ, hủy rollback.
// Chỉ có tác dụng khi bootloader bật CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE.
void otaMarkValidIfPending();
// Moc san sang: boot tot toi SAN SANG thi xoa dem rollback + xac nhan hop le.
void otaMarkReady();
// Sau reboot OTA xong: doc to "cap nhat xong + tinh nang moi" mot lan.
void otaAnnounceAfterIfPending();
