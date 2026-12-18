// ============================================================
// MODULE: ota_update — NÂNG CẤP FIRMWARE ONLINE
// Nhiệm vụ : (1) Lúc khởi động hỏi server /firmware/version, có bản
//            MỚI HƠN thì tự tải /firmware.bin, cài, khởi động lại.
//            (2) ArduinoOTA: nạp qua Wi-Fi từ Arduino IDE (cổng
//            mạng "robot-mini").
// Điều kiện: Partition Scheme có OTA khi nạp USB lần đầu.
// Thay thế : Đổi kênh cập nhật (vd HTTPS, server riêng) sửa module này.
// ============================================================
#pragma once
void otaBegin();          // bật ArduinoOTA (sau khi Wi-Fi nối xong)
void otaCheckUpdate();    // hỏi server có bản mới không
void otaLoop();           // gọi trong loop()
