// ============================================================
// MODULE CẮM THÊM: led_eye — MẮT LED
// Nhiệm vụ : Hai mắt LED trắng thể hiện trạng thái: sẵn sàng (sáng),
//            đang nghe (nhấp nháy nhanh), đang nghĩ/nói (nhấp nháy chậm).
// Chân nối : LED trái GPIO18 + 220 ohm, LED phải GPIO21 + 220 ohm
//            (không GPIO19, trùng USB). Chưa lắp LED vẫn chạy bình thường.
// Bật/tắt  : FEATURE_LED_EYE trong robot_config.h.
// Đây là MẪU module cắm thêm: module mới chép cấu trúc này.
// ============================================================
#pragma once
#include "module_registry.h"

enum LedState { LED_READY, LED_LISTENING, LED_THINKING, LED_OFF };
void ledEyeSetState(LedState s);
extern const RobotModule ledEyeModule;
