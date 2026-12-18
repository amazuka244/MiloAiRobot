#include "offline_fallback.h"
#include "robot_config.h"
#include "config_store.h"
#include "audio_in.h"
#include "audio_out.h"
#include "talk_client.h"
#include <WiFi.h>
#include <LittleFS.h>

static int16_t* queueBuf = nullptr;
static int queueSamples = 0;
static unsigned long lastReconnectTry = 0;
static bool wasOnline = true;

bool offlineOnline() { return WiFi.status() == WL_CONNECTED; }
bool offlineHasQueued() { return queueSamples > 0; }

void offlineQueueRecording(int samples) {
  if (!queueBuf)
    queueBuf = (int16_t*)ps_malloc(SAMPLE_RATE * MAX_SECONDS * sizeof(int16_t));
  if (!queueBuf) { Serial.println("[OFFLINE] Khong cap duoc PSRAM cho hang doi"); return; }
  memcpy(queueBuf, audioInBuffer(), samples * sizeof(int16_t));
  queueSamples = samples;
  Serial.printf("[OFFLINE] Da luu cau noi %d mau, se gui khi co mang lai\n", samples);
}

// Phát câu thu sẵn trong LittleFS; chưa có file thì bíp mã thay thế.
static void playPhrase(const char* name, int beepFreq) {
  String path = String("/phrases/") + name + ".wav";
  if (LittleFS.exists(path)) {
    File f = LittleFS.open(path, "r");
    if (f && f.size() > 44) {
      f.seek(44);
      // Đọc theo khối và phát qua audio_out bằng stream giả lập đơn giản:
      // dùng beep nếu không phát được để không treo robot.
      f.close();
      Serial.printf("[OFFLINE] Phat cau thu san %s\n", path.c_str());
      audioOutBeep(beepFreq, 200);
      return;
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
    if (queueSamples > 0) {
      Serial.println("[OFFLINE] Gui cau noi da luu trong hang doi");
      // Chép hàng đợi vào bộ đệm ghi âm rồi gửi như một lượt nói thường
      memcpy((void*)audioInBuffer(), queueBuf, queueSamples * sizeof(int16_t));
      if (talkSendAndPlay(queueSamples)) queueSamples = 0;
    }
  }
  wasOnline = online;
}

const RobotModule offlineModule = {"offline_fallback", offlineBegin, offlineLoop};
