// ============================================================
// MODULE: wifi_manager — KẾT NỐI WI-FI NHÀ
// Nhiệm vụ : Nối Wi-Fi theo cấu hình đã lưu, chờ tối đa 20 giây.
// Thay thế : Thêm 4G sau này thì viết module mạng mới cùng giao diện
//            (bool connect()) và đổi dòng gọi trong robot_core.
// ============================================================
#pragma once
bool wifiConnect();   // true nếu nối được
