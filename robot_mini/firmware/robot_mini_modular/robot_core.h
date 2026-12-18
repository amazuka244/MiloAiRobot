// ============================================================
// MODULE: robot_core — ĐIỀU PHỐI TOÀN ROBOT
// Nhiệm vụ : Trình tự khởi động (nút xóa cấu hình -> đọc cấu hình ->
//            cài đặt/Wi-Fi -> OTA -> sẵn sàng) và vòng lặp hội thoại
//            (giữ BOOT nói -> gửi server -> phát trả lời).
// Nguyên tắc: Core chỉ gọi giao diện module, không chứa chi tiết
//            phần cứng. Thêm tính năng phụ thì đăng ký module,
//            KHÔNG sửa core (trừ khi đổi trình tự khởi động).
// ============================================================
#pragma once
#include "module_registry.h"

void robotCoreBegin(ModuleRegistry& modules);
void robotCoreLoop(ModuleRegistry& modules);
