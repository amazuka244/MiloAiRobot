#include "offline_fallback.h"
#include "robot_config.h"
#include "config_store.h"
#include "audio_in.h"
#include "audio_out.h"
#include "talk_client.h"
#include <WiFi.h>
#include "phrases_embedded.h"

// Hàng đợi FIFO tối đa OFFLINE_QUEUE_MAX câu (mặc định 4 câu x 15s,
// mỗi câu 480KB PSRAM, tổng ~1,9MB trong 8MB PSRAM). Đầy thì bỏ câu
// cũ nhất để giữ câu mới. Mất điện là mất hàng đợi (PSRAM không lưu
// bền) — giới hạn thật, ghi rõ trong tài liệu.
struct QueuedClip {
  int16_t* buf = nullptr;
  int samples = 0;
};
static QueuedClip queue[OFFLINE_QUEUE_MAX];
static int queueHead = 0;   // vị trí câu cũ nhất
static int queueCount = 0;
static unsigned long lastReconnectTry = 0;
static bool wasOnline = true;

bool offlineOnline() { return WiFi.status() == WL_CONNECTED; }
bool offlineHasQueued() { return queueCount > 0; }

void offlineQueueRecording(int samples) {
  if (samples <= 0) return;
  if (queueCount == OFFLINE_QUEUE_MAX) {
    // Đầy: bỏ câu cũ nhất
    QueuedClip& old = queue[queueHead];
    old.samples = 0;
    queueHead = (queueHead + 1) % OFFLINE_QUEUE_MAX;
    queueCount--;
    Serial.println("[OFFLINE] Hang doi day, bo cau cu nhat");
  }
  QueuedClip& slot = queue[(queueHead + queueCount) % OFFLINE_QUEUE_MAX];
  if (!slot.buf)
    slot.buf = (int16_t*)ps_malloc(SAMPLE_RATE * MAX_SECONDS * sizeof(int16_t));
  if (!slot.buf) { Serial.println("[OFFLINE] Khong cap duoc PSRAM cho hang doi"); return; }
  memcpy(slot.buf, audioInBuffer(), samples * sizeof(int16_t));
  slot.samples = samples;
  queueCount++;
  Serial.printf("[OFFLINE] Da luu cau noi %d mau (hang doi %d/%d), se gui khi co mang lai\n",
                samples, queueCount, OFFLINE_QUEUE_MAX);
}

// Phát câu thu sẵn đóng trong firmware (phrases_embedded.h, 2.8.3).
// Trước đây đọc LittleFS /phrases/*.wav nhưng partition app3M_fat9M
// không có spiffs nên không bao giờ nạp được -> luôn bíp thay thế.
static void playPhrase(const char* name, int beepFreq) {
  const uint8_t* data = nullptr;
  size_t size = 0;
  if (!strcmp(name, "chao")) { data = PHRASE_CHAO; size = PHRASE_CHAO_LEN; }
  else if (!strcmp(name, "cho_noi_lai")) { data = PHRASE_CHO_NOI_LAI; size = PHRASE_CHO_NOI_LAI_LEN; }
  else if (!strcmp(name, "chua_hieu")) { data = PHRASE_CHUA_HIEU; size = PHRASE_CHUA_HIEU_LEN; }
  else if (!strcmp(name, "da_luu")) { data = PHRASE_DA_LUU; size = PHRASE_DA_LUU_LEN; }
  else if (!strcmp(name, "mat_mang")) { data = PHRASE_MAT_MANG; size = PHRASE_MAT_MANG_LEN; }
  else if (!strcmp(name, "nghe_day")) { data = PHRASE_NGHE_DAY; size = PHRASE_NGHE_DAY_LEN; }
  if (data && size > 44 && memcmp(data, "RIFF", 4) == 0) {
    uint8_t* wav = (uint8_t*)ps_malloc(size);
    if (wav) {
      memcpy(wav, data, size);
      uint32_t rate = SAMPLE_RATE;
      memcpy(&rate, wav + 24, 4);
      Serial.printf("[OFFLINE] Phat cau dong san %s (%u Hz)\n", name, rate);
      audioOutPlayPcm((int16_t*)(wav + 44), (size - 44) / 2, rate);
      free(wav);
      return;
    }
  }
  Serial.printf("[OFFLINE] Khong phat duoc cau %s, bip thay the\n", name);
  audioOutBeep(beepFreq, 200);
}

static void offlineBegin() {
  // Câu thoại đã đóng trong firmware, không cần LittleFS nữa.
  Serial.println("[OFFLINE] Cau thoai dong san trong firmware san sang");
}

static void offlineLoop() {
  bool online = offlineOnline();
  if (!online) {
    if (wasOnline) {
      Serial.println("[OFFLINE] Mat mang, vao che do du phong");
      playPhrase("mat_mang", 500);
    }
    if (millis() - lastReconnectTry > 10000) {
      lastReconnectTry = millis();
      Serial.println("[OFFLINE] Thu noi lai Wi-Fi...");
      WiFi.reconnect();
    }
  } else if (!wasOnline) {
    Serial.println("[OFFLINE] Co mang lai");
    playPhrase("cho_noi_lai", 1200);
    while (queueCount > 0) {
      QueuedClip& slot = queue[queueHead];
      Serial.printf("[OFFLINE] Gui cau noi da luu (%d mau), con %d cau trong hang doi\n",
                    slot.samples, queueCount);
      memcpy((void*)audioInBuffer(), slot.buf, slot.samples * sizeof(int16_t));
      if (talkSendAndPlay(slot.samples) < 0) {
        Serial.println("[OFFLINE] Gui that bai, giu hang doi thu lai sau");
        break;
      }
      slot.samples = 0;
      queueHead = (queueHead + 1) % OFFLINE_QUEUE_MAX;
      queueCount--;
    }
  }
  wasOnline = online;
}

const RobotModule offlineModule = {"offline_fallback", offlineBegin, offlineLoop};
