#include "audio_out.h"
#include "robot_config.h"
#include "config_store.h"
#include "button.h"
#include <ESP_I2S.h>

static I2SClass i2sAmp;
static bool ampOpen = false;
static bool ampTried = false;
// Mo I2S loa MOT LAN DUY NHAT ngay dau boot (audioOutBegin, truoc
// Wi-Fi/LittleFS/OTA) nhu micro - xem ly do GDMA/PSRAM o audio_in.cpp.
// Doi sample rate bang configureTX, khong end/begin. Begin loi thi
// khong thu lai trong boot nay (thu lai ro kenh I2S).
static bool ensureAmpOpen(uint32_t sampleRate) {
  if (ampOpen)
    return i2sAmp.configureTX(sampleRate, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO);
  if (ampTried) return false;
  ampTried = true;
  i2sAmp.setPins(PIN_AMP_BCLK, PIN_AMP_LRC, PIN_AMP_DIN);
  if (!i2sAmp.begin(I2S_MODE_STD, sampleRate, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO)) {
    Serial.println("[LOA] Loi khoi tao I2S (chi thu 1 lan/boot, tranh ro kenh)");
    return false;
  }
  ampOpen = true;
  Serial.println("[LOA] I2S loa san sang");
  return true;
}

static int volumeLevel = 5;
static float volumeGain() { return volumeLevel / 5.0f; }  // 5=1.0, 10=2.0
void audioOutSetVolume(int level) {
  volumeLevel = level < 1 ? 1 : (level > 10 ? 10 : level);
  volumeSave(volumeLevel);
  Serial.printf("[AM LUONG] Muc %d\n", volumeLevel);
}
int audioOutVolume() { return volumeLevel; }
// Nen mem: gan nguong thi uon cong, khong cat phang gay re vo tieng.
static int16_t applyGain(int16_t sample) {
  float v = sample * volumeGain() / 32768.0f;
  if (v > 0.85f) v = 0.85f + (v - 0.85f) * 0.25f;
  if (v < -0.85f) v = -0.85f + (v + 0.85f) * 0.25f;
  if (v > 1.0f) v = 1.0f;
  if (v < -1.0f) v = -1.0f;
  return (int16_t)(v * 32767.0f);
}
static void writeGained(const uint8_t* data, int bytes) {
  static int16_t out[1024];
  int samples = bytes / 2;
  for (int i = 0; i < samples; i += 1024) {
    int n = min(samples - i, 1024);
    for (int j = 0; j < n; j++) {
      int16_t s;
      memcpy(&s, data + (i + j) * 2, 2);
      out[j] = applyGain(s);
    }
    i2sAmp.write((uint8_t*)out, n * 2);
  }
}

bool audioOutBegin() {
  volumeLevel = volumeLoad();
  Serial.printf("[AM LUONG] Muc %d (tu NVS)\n", volumeLevel);
  return ensureAmpOpen(SAMPLE_RATE);
}

void audioOutBeep(int freq, int ms) {
  if (!ensureAmpOpen(SAMPLE_RATE)) return;
  int total = SAMPLE_RATE * ms / 1000;
  int16_t buf[256];
  for (int n = 0; n < total; n += 256) {
    for (int i = 0; i < 256; i++)
      buf[i] = applyGain((int16_t)(12000 * sin(2 * PI * freq * (n + i) / SAMPLE_RATE)));
    i2sAmp.write((uint8_t*)buf, sizeof(buf));
  }
}

void audioOutPlayStream(WiFiClient* stream, int totalLen, uint32_t sampleRate) {
  if (!ensureAmpOpen(sampleRate)) return;
  // Gom du lieu thanh cum chan byte: ghi le byte vao I2S lam lech mau -> tieng re
  static uint8_t buf[2048];  // nho lai de bot BSS RAM trong
  int filled = 0;
  int remaining = (totalLen > 44) ? totalLen - 44 : 0;
  unsigned long lastData = millis();  // chong treo khi mang dut giua chung
  while (stream->connected() && (remaining > 0 || totalLen < 0) &&
         millis() - lastData < 5000) {
    int avail = stream->available();
    if (avail <= 0) {
      if (filled >= 2) { int w = filled & ~1; writeGained(buf, w); memmove(buf, buf + w, filled - w); filled -= w; }
      delay(5); continue;
    }
    int want = min(avail, (int)sizeof(buf) - filled);
    if (remaining > 0) want = min(want, remaining);
    int r = stream->read(buf + filled, want);
    if (r > 0) {
      lastData = millis();
      filled += r;
      if (remaining > 0) remaining -= r;
      if (filled >= 1024 || remaining == 0) {
        int w = filled & ~1;
        writeGained(buf, w);
        memmove(buf, buf + w, filled - w);
        filled -= w;
      }
    }
  }
  if (filled >= 2) writeGained(buf, filled & ~1);
}

void audioOutPlayPcm(const int16_t* pcm, int samples, uint32_t sampleRate) {
  if (!ensureAmpOpen(sampleRate)) return;
  writeGained((const uint8_t*)pcm, samples * sizeof(int16_t));
}

bool audioOutPlayPcmInterruptible(const int16_t* pcm, int samples,
                                  uint32_t sampleRate,
                                  volatile bool* stopFlag,
                                  bool checkButton) {
  if (!ensureAmpOpen(sampleRate)) return false;
  unsigned long pressedSince = 0;
  const int STEP = 1024;  // ~64ms o 16kHz, ~43ms o 24kHz
  for (int i = 0; i < samples; i += STEP) {
    if (stopFlag && *stopFlag) return false;
    if (checkButton) {
      if (buttonHeld()) {
        if (!pressedSince) pressedSince = millis();
        else if (millis() - pressedSince >= 60) {
          if (stopFlag) *stopFlag = true;
          Serial.println("[NGAT LOI] Bam BOOT - dung phat");
          return false;
        }
      } else pressedSince = 0;
    }
    int n = min(samples - i, STEP);
    writeGained((const uint8_t*)(pcm + i), n * sizeof(int16_t));
  }
  return !(stopFlag && *stopFlag);
}

// Bai hat test loa: thang am + giai dieu "Twinkle Twinkle" - nghe do trong,
// am tram/bong, re o not nao. Am luong vua phai de khong vo tieng loa nho.
void audioOutTestSong() {
  struct Note { int freq; int ms; };
  static const Note song[] = {
    {262,300},{294,300},{330,300},{349,300},{392,300},{440,300},{494,300},{523,500}, // thang am len
    {523,300},{494,300},{440,300},{392,300},{349,300},{330,300},{294,300},{262,500}, // thang am xuong
    {262,400},{262,400},{392,400},{392,400},{440,400},{440,400},{392,800},           // Twinkle
    {349,400},{349,400},{330,400},{330,400},{294,400},{294,400},{262,800},
    {392,400},{392,400},{349,400},{349,400},{330,400},{330,400},{294,800},
    {392,400},{392,400},{349,400},{349,400},{330,400},{330,400},{294,800},
    {262,400},{262,400},{392,400},{392,400},{440,400},{440,400},{392,800},
    {349,400},{349,400},{330,400},{330,400},{294,400},{294,400},{262,1000},
  };
  Serial.println("[TEST LOA] Dang phat bai hat test...");
  for (auto n : song) { audioOutBeep(n.freq, n.ms); delay(40); }
  Serial.println("[TEST LOA] Xong");
}
