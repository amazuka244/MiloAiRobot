#include "robot_core.h"
#include "robot_config.h"
#include "config_store.h"
#include "button.h"
#include "provisioning.h"
#include "wifi_manager.h"
#include "audio_in.h"
#include "audio_out.h"
#include "talk_client.h"
#include "ota_update.h"
#include "led_eye.h"
#include "offline_fallback.h"

void robotCoreBegin(ModuleRegistry& modules) {
  Serial.begin(115200);
  buttonBegin();
  Serial.printf("\n=== ROBOT MINI v%s (module) - ma robot %s ===\n",
                FIRMWARE_VERSION, deviceId().c_str());
  if (!audioInBegin())
    Serial.println("[LOI] Khong cap duoc PSRAM - bat PSRAM: OPI PSRAM trong Tools");

  modules.beginAll();

  // Giữ BOOT ngay lúc bật nguồn đủ 3 giây = xóa cấu hình, vào chế độ cài đặt
  if (buttonWipeRequested()) {
    Serial.println("[CAI DAT] Da xoa cau hinh cu");
    configWipe();
    provisioningRun();
  }

  configLoad();
  if (cfg.ssid.length() == 0 || cfg.host.length() == 0) {
    Serial.println("[CAI DAT] Chua co cau hinh");
    provisioningRun();
  }

  if (!wifiConnect()) {
    Serial.println("[CAI DAT] Vao che do cai dat");
    provisioningRun();
  }

  otaBegin();
  otaCheckUpdate();
  audioOutBeep(1000, 200);
  // Khởi động tới đây = Wi-Fi + module ổn định: xác nhận bản firmware
  // hiện tại chạy tốt (hủy rollback nếu đang chờ xác nhận sau OTA).
  otaMarkValidIfPending();
  ledEyeSetState(LED_READY);
  Serial.println("[SAN SANG] Giu nut BOOT tren bo va noi, tha ra de gui");
}

void robotCoreLoop(ModuleRegistry& modules) {
  otaLoop();
  modules.loopAll();
  if (buttonHeld()) {
    delay(50);  // chống dội nút
    if (buttonHeld()) {
      audioOutBeep(1400, 120);
      ledEyeSetState(LED_LISTENING);
      Serial.println("[GHI AM] Dang nghe... tha nut de gui");
      int samples = audioInRecordWhileHeld();
      if (samples > SAMPLE_RATE / 2) {
        ledEyeSetState(LED_THINKING);
        if (!offlineOnline() || !talkSendAndPlay(samples)) {
          offlineQueueRecording(samples);  // mất mạng: lưu, tự gửi khi có mạng lại
          audioOutBeep(500, 200);
        }
      } else {
        Serial.println("[GHI AM] Qua ngan, bo qua");
      }
      ledEyeSetState(LED_READY);
      delay(300);
    }
  }
  delay(20);
}
