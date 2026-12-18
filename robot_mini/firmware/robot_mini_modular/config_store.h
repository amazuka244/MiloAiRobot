// ============================================================
// MODULE: config_store — LƯU CẤU HÌNH TRONG NVS
// Nhiệm vụ : Đọc/ghi/xóa cấu hình khách nhập (Wi-Fi, server, token)
//            trong bộ nhớ NVS của robot. Không ghi cứng trong code.
// Thay thế : Muốn lưu nơi khác (SPIFFS, EEPROM...) chỉ sửa file .cpp này,
//            giữ nguyên giao diện bên dưới thì module khác không ảnh hưởng.
// ============================================================
#pragma once
#include <Arduino.h>

struct RobotConfig {
  String ssid, pass, host, token;
  int port = 8766;
};

extern RobotConfig cfg;          // cấu hình dùng chung toàn robot
String deviceId();               // mã robot từ MAC, vd "robot-a1b2c3"
void configLoad();
void configSave();
void configWipe();
