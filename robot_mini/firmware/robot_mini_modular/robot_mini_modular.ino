// ============================================================
// ROBOT MINI ESP32-S3 — FIRMWARE DẠNG MODULE v2.2.0
// Mỗi chức năng một module riêng (xem KIEN_TRUC_MODULE.md):
//   robot_config   chân nối + hằng số (nơi duy nhất đổi chân)
//   config_store   cấu hình trong NVS    provisioning  trang cài đặt khách
//   wifi_manager   nối Wi-Fi nhà         button        nút BOOT
//   audio_in       micro INMP441         audio_out     ampli + loa
//   talk_client    hội thoại với server  ota_update    nâng cấp online
//   led_eye        mắt LED (cắm thêm)    motor         bánh xe (để sẵn)
//   robot_core     điều phối khởi động + vòng lặp
//
// THÊM TÍNH NĂNG MỚI: tạo cặp file .h/.cpp theo mẫu led_eye,
// rồi thêm MỘT dòng modules.add(...) bên dưới. Không sửa core.
//
// Board: ESP32S3 Dev Module | PSRAM: OPI PSRAM | Flash: 16MB
// Partition: bản CÓ OTA (vd "16M Flash (3MB APP/9.9MB FATFS)")
// Cần Arduino core esp32 >= 3.0. Mở file này bằng Arduino IDE, nạp như thường
// (IDE tự biên dịch mọi file .cpp cùng thư mục).
// ============================================================
#include "robot_config.h"
#include "module_registry.h"
#include "robot_core.h"
#include "led_eye.h"
#include "motor.h"
#include "offline_fallback.h"
#include "wake_listen.h"

static ModuleRegistry modules;

void setup() {
#if FEATURE_LED_EYE
  modules.add(ledEyeModule);
#endif
#if FEATURE_MOTOR
  modules.add(motorModule);
#endif
  modules.add(offlineModule);   // mất mạng vẫn dùng được (dự phòng)
  modules.add(wakeListenModule); // gọi tên Milu, không cần bấm nút
  // <-- Đăng ký module tính năng mới tại đây (một dòng mỗi module)

  robotCoreBegin(modules);
}

void loop() {
  robotCoreLoop(modules);
}
