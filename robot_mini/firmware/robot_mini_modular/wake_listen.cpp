#include "wake_listen.h"
#include "robot_config.h"
#include "audio_in.h"
#include "audio_out.h"
#include "talk_client.h"
#include "led_eye.h"
#include "offline_fallback.h"
#include "button.h"
#include "perf_log.h"
#include <Arduino.h>

static unsigned long cooldownUntil = 0;  // tranh nghe lai tieng loa vua phat

static void wakeBegin() {
  Serial.println("[MILU] Goi ten Milu de noi chuyen, khong can bam nut");
}

static void wakeLoop() {
#if FEATURE_WAKE_LISTEN
  if (talkDeepSleepPending()) return;  // 2.9.6: cho ngu sau, khong nghe nua
  if (buttonHeld()) return;              // nut BOOT uu tien
  if (!offlineOnline()) return;          // mat mang thi khong gui kiem tra duoc
  if (millis() < cooldownUntil) return;
  // 2.9.0: mo phien gui theo doan truoc khi nghe; doan 0,5s chi
  // duoc gui khi VAD da bat dau cau (tieng on luc ranh khong gui).
  perfBegin("wake");
  talkStreamBegin(true);
  // Dang ngu: van nghe de bat goi ten, nhung nguong cao hon (noi
  // ro/gan moi gui kiem tra ten); server im lang neu khong co ten.
  int samples = audioInListenSentence(
      talkRobotSleeping() ? WAKE_VAD_THRESHOLD * 2 : WAKE_VAD_THRESHOLD,
      WAKE_SILENCE_MS);
  if (samples == -2) {  // ranh 20 giay: hoi server nhac viec toi gio
    perfAbort("idle_timeout");
    talkStreamAbort();
    if (reminderPollAndPlay() == 1) cooldownUntil = millis() + 400;
    return;
  }
  if (samples <= 0) {  // nhieu ngan/nut BOOT/I2S loi
    perfAbort(samples == -1 ? "button_preempt" : "noise_short");
    talkStreamAbort();
    delay(20);
    return;
  }
  if (talkDeepSleepPending()) {  // 2.9.7: dang ngu, khong finish
    perfAbort("deep_sleep_pending");
    talkStreamAbort();
    return;
  }
  ledEyeSetState(LED_THINKING);
  int result = talkStreamFinish(samples, true);
  if (result == -2) result = talkSendAndPlay(samples, true);  // lui tron cau
  perfDone(result);
  ledEyeSetState(LED_READY);
  // Ke ca ngat loi (2): cho tieng loa tat han; nut BOOT dang giu thi
  // robot_core xu ly ghi cau moi ngay sau do.
  if (result == 1 || result == 2 || talkRobotSleeping()) cooldownUntil = millis() + 400;
#endif
}

RobotModule wakeListenModule = {"wake_listen", wakeBegin, wakeLoop};
