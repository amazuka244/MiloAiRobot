// ============================================================
// MODULE: wake_listen — GỌI TÊN "MILU" KHÔNG CẦN BẤM NÚT
// Nhiệm vụ : Khi rảnh, nghe micro liên tục (VAD năng lượng), ghi trọn
//            một câu rồi gửi server kèm X-Wake-Mode: check. Server nghe
//            xem có gọi tên "Milu" không / đang trong cửa sổ hội thoại
//            5 phút không: có thì trả lời, không thì 204 im lặng.
// Giới hạn : WakeNet của Espressif không có model "Milu" sẵn nên nhận
//            diện tên nằm ở server (AI nghe) — mỗi câu nói gần robot
//            tốn 1 lượt AI kiểm tra tên. Tắt bằng FEATURE_WAKE_LISTEN 0.
// Nút BOOT giữ nói vẫn ưu tiên hơn (bấm giữa lúc nghe là hủy nghe).
// ============================================================
#pragma once
#include "module_registry.h"

extern RobotModule wakeListenModule;
