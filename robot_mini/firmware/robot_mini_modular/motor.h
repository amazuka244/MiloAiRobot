// ============================================================
// MODULE CẮM THÊM: motor — DI CHUYỂN (DRV8833 + 2 motor N20)
// Nhiệm vụ : Điều khiển 2 bánh: tiến/lùi/rẽ/dừng bằng PWM.
// Chân nối : AIN1 GPIO12, AIN2 GPIO13, BIN1 GPIO14, BIN2 GPIO17;
//            VM nối pin sau công tắc, nSLEEP->3V3, GND chung.
// Trạng thái: GIAO DIỆN SẴN, mặc định TẮT (FEATURE_MOTOR=0) vì chưa
//            lắp motor. Lắp xong: bật cờ + đăng ký trong file .ino.
// Lưu ý   : Thêm 4G (ML307) dùng GPIO11/12 sẽ trùng AIN1 — khi đó
//            dời chân motor trong robot_config.h.
// ============================================================
#pragma once
#include "module_registry.h"

void motorDrive(int leftSpeed, int rightSpeed);  // -255..255, 0 = dừng
void motorStop();
extern const RobotModule motorModule;
