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
#include "perf_log.h"
#include "deep_sleep.h"
#include <esp_heap_caps.h>

void robotCoreBegin(ModuleRegistry& modules) {
  Serial.begin(115200);
  // 2.8.7: KHONG danh dau hop le ngay dau setup nua. Chi khi boot
  // toi moc san sang (cuoi ham nay) moi xac nhan hop le + xoa dem
  // rollback (otaMarkReady). Ban moi crash truoc moc do se bi
  // bootloader rollback va bi dem; dem 2 lan moi chan tai lai.
  buttonBegin();
  Serial.printf("\n=== ROBOT MINI v%s (module) - ma robot %s ===\n",
                FIRMWARE_VERSION, deviceId().c_str());
  Serial.printf("[HEAP] RAM trong trong: %u byte, khoi lon nhat: %u byte\n",
                (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL),
                (unsigned)heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL));
  if (!audioInBegin())
    Serial.println("[LOI] Khong cap duoc PSRAM - bat PSRAM: OPI PSRAM trong Tools");
  audioOutBegin();  // mo I2S loa som, truoc Wi-Fi/LittleFS/OTA (2.7.2)

  modules.beginAll();

  if (deepSleepWokeByButton())
    Serial.println("[NGU SAU] Bam BOOT danh thuc - goi Milu hoac giu BOOT noi");
  // Giữ BOOT ngay lúc bật nguồn đủ 3 giây = xóa cấu hình, vào chế độ cài đặt
  // (tru khi vua day tu ngu sau bang BOOT: giu nut khong duoc xoa cau hinh)
  if (!deepSleepWokeByButton() && buttonWipeRequested()) {
    Serial.println("[CAI DAT] Da xoa cau hinh cu");
    configWipe();
    otaMarkValidIfPending();  // loi cau hinh khong phai loi firmware
    provisioningRun();
  }

  configLoad();
  if (cfg.ssid.length() == 0 || cfg.host.length() == 0) {
    Serial.println("[CAI DAT] Chua co cau hinh");
    otaMarkValidIfPending();  // loi cau hinh khong phai loi firmware
    provisioningRun();
  }

  if (!wifiConnect()) {
    Serial.println("[CAI DAT] Vao che do cai dat");
    otaMarkValidIfPending();  // loi cau hinh khong phai loi firmware
    provisioningRun();
  }

  otaBegin();
  otaCheckUpdate();
  audioOutBeep(1000, 200);
  otaAnnounceAfterIfPending();  // vua OTA xong thi bao tinh nang moi
  ledEyeSetState(LED_READY);
  otaMarkReady();  // moc san sang: boot tot, xoa dem rollback
  Serial.println("[SAN SANG] Goi Milu hoac giu nut BOOT va noi");
}

// Một lượt giữ BOOT nói (2.9.0): ghi + gửi đoạn song song, thả nút
// chốt câu. Trả true nếu bị ngắt lời mà nút vẫn đang giữ (người dùng
// muốn nói tiếp ngay) để vòng lặp ghi câu mới không chờ.
static bool buttonTalkOnce() {
  perfBegin("button");
  audioOutBeep(1400, 60);  // 2.9.3: beep ngan, vao thu nhanh
  ledEyeSetState(LED_LISTENING);
  Serial.println("[GHI AM] Dang nghe... tha nut de gui");
  bool online = offlineOnline();
  if (online) talkStreamBegin(false);
  int samples = audioInRecordWhileHeld();
  bool talkAgain = false;
  if (samples > SAMPLE_RATE / 2) {
    ledEyeSetState(LED_THINKING);
    int result = -1;
    if (online) {
      result = talkStreamFinish(samples, false);
      if (result == -2) result = talkSendAndPlay(samples);  // lui tron cau
    }
    if (result == 2) {
      // Ngat loi: van giu nut sau 200ms = muon noi tiep ngay;
      // tha ra = chi dung phat.
      unsigned long start = millis();
      while (buttonHeld() && millis() - start < 200) vTaskDelay(pdMS_TO_TICKS(5));
      talkAgain = buttonHeld();
      Serial.println(talkAgain ? "[NGAT LOI] Noi tiep ngay"
                               : "[NGAT LOI] Da dung phat");
    } else if (!online || result < 0) {
      perfError(online ? "talk_failed" : "offline_queue", result);
      offlineQueueRecording(samples);  // mất mạng: lưu, tự gửi khi có mạng lại
      audioOutBeep(500, 200);
    }
    perfDone(result);
  } else {
    perfAbort("button_too_short");
    if (online) talkStreamAbort();
    // Bam nhanh 2 lan lien tiep = phat bai hat test loa
    static unsigned long lastTap = 0;
    unsigned long now = millis();
    if (now - lastTap < 1500) { lastTap = 0; audioOutTestSong(); }
    else { lastTap = now; Serial.println("[GHI AM] Qua ngan - bam nhanh lan nua de test loa"); }
  }
  ledEyeSetState(LED_READY);
  return talkAgain;
}

void robotCoreLoop(ModuleRegistry& modules) {
#if FEATURE_DEEP_SLEEP
  if (talkDeepSleepPending() && !buttonHeld()) deepSleepEnter();
#endif
  otaLoop();
  modules.loopAll();
#if FEATURE_DEEP_SLEEP
  if (talkDeepSleepPending() && !buttonHeld()) deepSleepEnter();
#endif
  if (buttonHeld()) {
    delay(20);  // chống dội nút (2.9.3: 50->20ms)
    if (buttonHeld()) {
      while (buttonTalkOnce()) {
        // ngat loi + van giu nut: ghi cau moi ngay, khong delay thua
      }
      delay(100);  // cho tieng loa tat han truoc khi nghe goi ten lai
    }
  }
  delay(5);
}
