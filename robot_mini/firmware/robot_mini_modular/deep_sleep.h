// ============================================================
// MODULE: deep_sleep — NGỦ SÂU TIẾT KIỆM PIN (2.9.5)
// Bảo "đi ngủ đi" -> chào xong tắt Wi-Fi/Bluetooth, ESP32-S3 vào
// deep sleep, micro không nghe nữa. Chỉ bấm nút BOOT mới dậy
// (khởi động lại, nối Wi-Fi lại).
// ĐÁNH ĐỔI: đang ngủ sâu KHÔNG gọi tên "Milu" dậy được — muốn gọi
// tên dậy thì tắt FEATURE_DEEP_SLEEP trong robot_config.h, robot
// quay lại nghe liên tục (tốn pin hơn nhiều).
// ============================================================
#pragma once
#include <Arduino.h>

// true neu lan khoi dong nay la do bam BOOT danh thuc tu ngu sau.
bool deepSleepWokeByButton();
// Vao ngu sau: cho tha nut BOOT, tat Wi-Fi/BT, hen BOOT danh thuc.
// Ham nay khong tra ve (chip ngu, day = khoi dong lai tu dau).
void deepSleepEnter();
