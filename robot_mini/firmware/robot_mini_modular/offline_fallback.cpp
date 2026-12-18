#include "offline_fallback.h"
#include "robot_config.h"
#include "config_store.h"
#include "audio_in.h"
#include "audio_out.h"
#include "talk_client.h"
#include <WiFi.h>
#include <LittleFS.h>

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

// Phát câu thu sẵn trong LittleFS (/phrases/<ten>.wav, WAV mono 16-bit);
// chưa có file thì bíp mã thay thế.
static void playPhrase(const char* name, int beepFreq) {
  String path = String("/phrases/") + name + ".wav";
  if (LittleFS.exists(path)) {
    File f = LittleFS.open(path, "r");
    if (f && f.size() > 44 && f.size() <= 512 * 1024) {
      size_t size = f.size();
      uint8_t* wav = (uint8_t*)ps_malloc(size);
      if (wav && f.read(wav, size) == (int)size &&
          memcmp(wav, "RIFF", 4) == 0) {
        uint32_t rate = SAMPLE_RATE;
        memcpy(&rate, wav + 24, 4);
        Serial.printf("[OFFLINE] Phat cau thu san %s (%u Hz)\n", path.c_str(), rate);
        audioOutPlayPcm((int16_t*)(wav + 44), (size - 44) / 2, rate);
        free(wav);
        f.close();
        return;
      }
      if (wav) free(wav);
    }
    if (f) f.close();
  }
  Serial.printf("[OFFLINE] Chua co file %s, bip thay the\n", path.c_str());
  audioOutBeep(beepFreq, 200);
}

static void offlineBegin() {
  LittleFS.begin(true);  // format nếu chưa có, để chứa /phrases/*.wav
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
      if (!talkSendAndPlay(slot.samples)) {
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
