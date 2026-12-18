// ============================================================
// MODULE: module_registry — CƠ CHẾ TÍNH NĂNG CẮM THÊM
// Nhiệm vụ : Mỗi tính năng phụ (mắt LED, motor, cảm biến...) là một
//            RobotModule có begin() (chạy 1 lần lúc khởi động) và
//            loop() (chạy lặp). robot_core gọi tất cả module đã đăng ký.
// Thêm tính năng mới: tạo file .h/.cpp theo mẫu led_eye, rồi thêm
//            MỘT dòng đăng ký trong robot_mini_modular.ino. Không sửa core.
// ============================================================
#pragma once

struct RobotModule {
  const char* name;
  void (*begin)();
  void (*loop)();
};

#define MAX_MODULES 16

class ModuleRegistry {
 public:
  void add(const RobotModule& m) {
    if (count_ < MAX_MODULES) modules_[count_++] = m;
  }
  void beginAll() {
    for (int i = 0; i < count_; i++) if (modules_[i].begin) modules_[i].begin();
  }
  void loopAll() {
    for (int i = 0; i < count_; i++) if (modules_[i].loop) modules_[i].loop();
  }
 private:
  RobotModule modules_[MAX_MODULES];
  int count_ = 0;
};
