// ============================================================
// MODULE: robot_config — CẤU HÌNH TRUNG TÂM (chân nối + hằng số)
// Nhiệm vụ : Nơi DUY NHẤT khai báo chân GPIO và hằng số toàn robot.
//            Đổi chân nối phần cứng chỉ sửa file này, không đụng module khác.
// Chân nối : xem từng dòng bên dưới (đã chốt với phần cứng thật, đừng đổi tùy tiện).
// Nâng cấp : Thêm phần cứng mới -> khai báo chân ở đây rồi viết module riêng.
// ============================================================
#pragma once

#define FIRMWARE_VERSION "2.2.0"   // tăng số này mỗi lần ra bản mới

// --- Micro INMP441 (cấp 3.3V, tuyệt đối không 5V) ---
#define PIN_MIC_WS   4    // WS  -> GPIO4
#define PIN_MIC_SCK  5    // SCK -> GPIO5
#define PIN_MIC_SD   6    // SD  -> GPIO6   (VDD->3V3, GND->GND, L/R->GND)

// --- Ampli MAX98357A (VIN->5Vin, SD->3V3, GAIN để trống, loa SPK+/SPK-) ---
#define PIN_AMP_DIN  7    // DIN  -> GPIO7
#define PIN_AMP_BCLK 15   // BCLK -> GPIO15
#define PIN_AMP_LRC  16   // LRC  -> GPIO16

// --- Nút nói: nút BOOT sẵn trên bo ---
#define PIN_TALK_BTN 0

// --- Mắt LED (chưa lắp vẫn chạy, module led_eye tự quản) ---
#define PIN_LED_LEFT  18  // LED trái  + điện trở 220 ohm
#define PIN_LED_RIGHT 21  // LED phải  + 220 ohm (KHÔNG dùng GPIO19, trùng USB)

// --- Motor DRV8833 (để sẵn giao diện, chưa bật) ---
#define PIN_MOTOR_AIN1 12
#define PIN_MOTOR_AIN2 13
#define PIN_MOTOR_BIN1 14
#define PIN_MOTOR_BIN2 17

// --- Âm thanh ---
#define SAMPLE_RATE 16000
#define MAX_SECONDS 15

// --- HTTPS tới server (rà soát bảo mật 18/12/2026) ---
// 0 = HTTP thường, CHỈ dùng test trong mạng nhà (token đi trần trên LAN).
// 1 = HTTPS: BẮT BUỘC khi bán/ra internet. Dán chứng chỉ gốc (root CA)
// của tên miền server vào SERVER_ROOT_CA bên dưới; để trống thì robot
// bỏ kiểm chứng chỉ (setInsecure) — chỉ để test, KHÔNG bán như vậy.
#define FEATURE_HTTPS 0
static const char* SERVER_ROOT_CA = "";  // vd "-----BEGIN CERTIFICATE-----\n..."

// --- Hàng đợi ghi âm khi mất mạng (PSRAM 8MB: 4 câu x 15s ~ 1,9MB) ---
#define OFFLINE_QUEUE_MAX 4

// --- Bật/tắt tính năng cắm thêm (1 = bật, 0 = tắt hẳn) ---
#define FEATURE_LED_EYE 1
#define FEATURE_MOTOR   0   // bật khi đã lắp DRV8833 + motor
