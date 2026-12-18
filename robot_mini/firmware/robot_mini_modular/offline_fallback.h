// ============================================================
// MODULE CẮM THÊM: offline_fallback — MẤT MẠNG VẪN DÙNG ĐƯỢC (dự phòng)
// Nhiệm vụ khi mất Wi-Fi / server không tới được:
//   1. Vẫn phản hồi nút BOOT: bíp + mắt LED (robot_core lo phần này).
//   2. Phát câu thoại thu sẵn trong flash (LittleFS /phrases/<ten>.wav,
//      WAV 16kHz mono 16-bit). Chưa nạp file thì phát mã bíp thay thế.
//      Câu cần thu: chao.wav, mat_mang.wav, cho_noi_lai.wav, da_luu.wav
//   3. Ghi âm câu nói vào hàng đợi PSRAM (tối đa OFFLINE_QUEUE_MAX=4 câu, mỗi câu 15 giây) và
//      TỰ GỬI lên server khi có mạng lại (store-and-forward).
//   4. Tự nối lại Wi-Fi theo chu kỳ 10 giây.
// GIỚI HẠN THẬT: ESP32-S3 KHÔNG chạy được AI hội thoại offline.
// Offline chỉ là dự phòng: câu thu sẵn + ghi âm chờ gửi, không trò
// chuyện thông minh như khi có mạng. Server trong mạng nhà (LAN)
// không cần internet vẫn chạy echo + trí nhớ; chỉ AI cloud cần mạng.
// ============================================================
#pragma once
#include "module_registry.h"

bool offlineOnline();                    // Wi-Fi đang nối?
void offlineQueueRecording(int samples); // lưu câu vừa ghi vào hàng đợi
bool offlineHasQueued();
extern const RobotModule offlineModule;
