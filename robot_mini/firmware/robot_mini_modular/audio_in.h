// ============================================================
// MODULE: audio_in — MICRO (INMP441)
// Nhiệm vụ : Ghi âm 16kHz mono 16-bit vào PSRAM trong lúc giữ nút nói.
// Chân nối : WS GPIO4, SCK GPIO5, SD GPIO6; VDD->3V3 (không 5V),
//            GND->GND, L/R->GND.
// Thay thế : Đổi micro khác chỉ sửa module này, giữ giao diện dưới.
// ============================================================
#pragma once
#include <Arduino.h>

bool audioInBegin();                    // cấp bộ đệm PSRAM, false nếu lỗi
// Ghi tới khi thả nút hoặc đủ MAX_SECONDS. Trả số mẫu đã ghi.
int audioInRecordWhileHeld();
const int16_t* audioInBuffer();
