#include "audio_in.h"
#include "robot_config.h"
#include "button.h"
#include "perf_log.h"
#include <ESP_I2S.h>
#include <math.h>
#include <string.h>

static I2SClass i2sMic;
static bool micOpen = false;
static bool micTried = false;
// Mo I2S micro MOT LAN DUY NHAT, ngay dau boot (audioInBegin duoc
// robot_core goi truoc Wi-Fi/LittleFS/OTA), giu nguyen ca phien.
// Ly do 2.7.2: ban 2.7.1 mo I2S lan dau sau Wi-Fi+OTA, heap trong
// phan manh -> object kenh I2S cap phat roi vao PSRAM -> GDMA tu choi
// "user context not in internal RAM". Mo som khi heap con sach thi
// object kenh nam RAM trong. KHONG thu lai khi begin loi: thu vien
// ESP_I2S khong xoa kenh khi begin loi (end() dung o disable), moi
// lan thu lai ro mat 1 trong 2 bo dieu khien I2S cua ESP32-S3.
static bool ensureMicOpen() {
  if (micOpen) return true;
  if (micTried) return false;
  micTried = true;
  i2sMic.setPins(PIN_MIC_SCK, PIN_MIC_WS, -1, PIN_MIC_SD);
  if (!i2sMic.begin(I2S_MODE_STD, SAMPLE_RATE, I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO)) {
    Serial.println("[MIC] Loi khoi tao I2S (chi thu 1 lan/boot, tranh ro kenh)");
    return false;
  }
  micOpen = true;
  Serial.println("[MIC] I2S micro san sang");
  return true;
}
// Bo du lieu cu trong dem (tieng loa vua phat, tieng truoc khi bam nut)
static void flushMic() {
  // available() cua ESP_I2S luon tra hang so, khong dung de xet dem;
  // doc co dinh 4 cum (~64ms tieng) de bo du lieu cu.
  int32_t raw[256];
  for (int i = 0; i < 2; i++) i2sMic.readBytes((char*)raw, sizeof(raw));
}
static int16_t* recBuf = nullptr;
static const int MAX_SAMPLES = SAMPLE_RATE * MAX_SECONDS;

bool audioInBegin() {
  recBuf = (int16_t*)ps_malloc(MAX_SAMPLES * sizeof(int16_t));
  ensureMicOpen();  // mo som truoc Wi-Fi, xem ghi chu tren
  return recBuf != nullptr;
}

const int16_t* audioInBuffer() { return recBuf; }

// 2.9.0: day doan 0,5s cho task gui trong luc ghi (xem audio_in.h).
static AudioChunkCallback chunkCallback = nullptr;
void audioInSetChunkCallback(AudioChunkCallback cb) { chunkCallback = cb; }
static void notifyChunks(int count, int& nextAt) {
  while (chunkCallback && count >= nextAt) {
    chunkCallback(nextAt);
    nextAt += STREAM_CHUNK_SAMPLES;
  }
}

int audioInPollRms() {
  if (!ensureMicOpen()) return 0;
  int32_t raw[256];
  size_t got = i2sMic.readBytes((char*)raw, sizeof(raw));
  int n = got / sizeof(int32_t);
  if (n == 0) return 0;
  double sumSq = 0;
  for (int i = 0; i < n; i++) {
    int32_t v = raw[i] >> 14;
    if (v > 32767) v = 32767;
    if (v < -32768) v = -32768;
    sumSq += (double)v * v;
  }
  return (int)sqrtf((float)(sumSq / n));
}

int audioInRecordWhileHeld() {
  if (!ensureMicOpen()) return 0;
  flushMic();
  perfVoiceDetected(0, 0, 0, 0);  // moc bat dau giu nut
  int count = 0;
  double sumSqAll = 0;
  int peakAll = 0;
  int nextChunkAt = STREAM_CHUNK_SAMPLES;
  int32_t raw[256];
  while (buttonHeld() && count < MAX_SAMPLES) {
    size_t got = i2sMic.readBytes((char*)raw, sizeof(raw));
    int n = got / sizeof(int32_t);
    for (int i = 0; i < n && count < MAX_SAMPLES; i++) {
      int32_t v = (raw[i] >> 14);            // INMP441 24-bit trong khung 32-bit
      if (v > 32767) v = 32767;
      if (v < -32768) v = -32768;
      recBuf[count++] = (int16_t)v;
      sumSqAll += (double)v * v;
      int a = v < 0 ? -v : v;
      if (a > peakAll) peakAll = a;
    }
    notifyChunks(count, nextChunkAt);
  }
  int rmsAll = count ? (int)sqrtf((float)(sumSqAll / count)) : 0;
  perfSentenceClosed(count, rmsAll, 0, 0);
  return count;
}

int audioInListenSentence(int threshold, int silenceMs, int idleTimeoutMs) {
  if (!ensureMicOpen()) return 0;
  flushMic();
  int count = 0;
  unsigned long lastLoud = millis();
  unsigned long idleStart = millis();
  unsigned long sentenceStart = 0;
  // VAD RMS thich ung (2.9.2, sua tai nhay khong on dinh):
  // Log that 20/12: nen bi TV keo len 623-2142, nguong cu nen x2 =
  // 1246-4284, giong RMS 1343-5266 luc vuot luc khong -> "lai khong
  // nhay nhu luc nay". Goc loi: nen on hoc theo TV (len 3%/cum) roi
  // nguong x2 vuot ca giong noi gan.
  // Ban nay: (1) hieu chuan nen LIEN TUC kieu bam muc thap: xuong
  // nhanh khi yen, len rat cham khi on, tran nen WAKE_FLOOR_MAX=900
  // nen nguong bat dau khong bao gio vuot ~1300; (2) nguong bat dau
  // max(350, nen x1.45) thay vi x2; (3) chong TV/nhieu bang pho
  // giong: ti le qua diem 0 (ZCR) trong dai giong noi + xac nhan
  // 3/6 cum lien tiep + cau toi thieu 0,4s, server van kiem tra ten
  // goi nen TV noi khong goi ten thi im lang; (4) dem truoc 0,58s
  // giu dau cau; (5) log RMS/nen/nguong moi giay khi cho (tat bang
  // FEATURE_PERF_LOG=0).
  static float noiseFloor = WAKE_FLOOR_MAX;
  static int calibChunks = 0;  // 50 cum dau sau boot: nen = muc thap nhat
  float speechPeak = 0;
  float lastEndAt = 0;
  const int MAX_WAKE_SAMPLES = SAMPLE_RATE * 8;  // cau thuong toi da 8s
  // Dem truoc (pre-roll) 36 cum x 16ms ~ 0,58s
  static int16_t preRoll[36][256];
  static int preRollLen[36];
  int preHead = 0, preCount = 0;
  unsigned int candMask = 0;  // 6 cum gan nhat: cum nao giong giong noi
  unsigned long lastIdleLog = millis();
  int nextChunkAt = STREAM_CHUNK_SAMPLES;
  int32_t raw[256];
  while (count < MAX_WAKE_SAMPLES) {
    if (buttonHeld()) return -1;
    size_t got = i2sMic.readBytes((char*)raw, sizeof(raw));
    int n = got / sizeof(int32_t);
    if (n == 0) continue;
    int peak = 0;
    double sumSq = 0;
    int zeroCross = 0;
    int16_t chunk[256];
    for (int i = 0; i < n; i++) {
      int32_t v = (raw[i] >> 14);
      if (v > 32767) v = 32767;
      if (v < -32768) v = -32768;
      chunk[i] = (int16_t)v;
      int a = v < 0 ? -v : v;
      if (a > peak) peak = a;
      sumSq += (double)v * v;
      if (i > 0 && ((chunk[i - 1] < 0) != (chunk[i] < 0))) zeroCross++;
    }
    float rms = sqrtf((float)(sumSq / n));
    float zcr = n > 1 ? zeroCross / (float)(n - 1) : 0;
    if (count == 0) {
      if (calibChunks < 50) {
        // Hieu chuan 0,8s dau sau boot: nen bam muc thap nhat nghe
        // duoc (noi chen vao van con khoang yen), tran 900.
        if (rms < noiseFloor) noiseFloor = rms;
        if (++calibChunks == 50) {
          if (noiseFloor < 80) noiseFloor = 80;
          Serial.printf("[MILU] Hieu chuan nen on RMS %.0f, nguong %.0f\n",
                        noiseFloor,
                        noiseFloor * WAKE_START_MULT > threshold
                            ? noiseFloor * WAKE_START_MULT : (float)threshold);
        }
        memcpy(preRoll[preHead], chunk, n * sizeof(int16_t));
        preRollLen[preHead] = n;
        preHead = (preHead + 1) % 36;
        if (preCount < 36) preCount++;
        continue;
      }
      float startAt = threshold;
      if (noiseFloor * WAKE_START_MULT > startAt) startAt = noiseFloor * WAKE_START_MULT;
      // Pho giong noi: ZCR vua phai. U/u tram ZCR rat thap, xi/xao
      // cao tan ZCR rat cao -> khong tinh la cum giong noi.
      bool voiceLike = rms > startAt && zcr > 0.02f && zcr < 0.45f;
      candMask = ((candMask << 1) | (voiceLike ? 1u : 0u)) & 0x3Fu;
      int candCount = 0;
      for (int b = 0; b < 6; b++) if (candMask & (1u << b)) candCount++;
      // Dem truoc: luu MOI cum luc cho (ke cum ung vien) giu dau cau
      memcpy(preRoll[preHead], chunk, n * sizeof(int16_t));
      preRollLen[preHead] = n;
      preHead = (preHead + 1) % 36;
      if (preCount < 36) preCount++;
      // Hieu chuan nen lien tuc, bam muc thap: yen thi xuong nhanh,
      // on thi len rat cham (TV khong keo nen duoc), tran 900.
      if (rms < noiseFloor) noiseFloor += (rms - noiseFloor) * 0.08f;
      else if (rms < startAt * 1.6f) noiseFloor += (rms - noiseFloor) * 0.0015f;
      if (noiseFloor > WAKE_FLOOR_MAX) noiseFloor = WAKE_FLOOR_MAX;
      if (noiseFloor < 80) noiseFloor = 80;
#if FEATURE_PERF_LOG
      if (millis() - lastIdleLog >= 1000) {
        lastIdleLog = millis();
        Serial.printf("[MILU] Cho: RMS %.0f nen %.0f nguong %.0f\n",
                      rms, noiseFloor, startAt);
      }
#endif
      if (candCount >= 3) {
        // Chep dem truoc (da gom cum hien tai): khong mat dau cau
        int first = (preHead - preCount + 36) % 36;
        for (int k = 0; k < preCount; k++) {
          int idx = (first + k) % 36;
          for (int i = 0; i < preRollLen[idx] && count < MAX_WAKE_SAMPLES; i++)
            recBuf[count++] = preRoll[idx][i];
        }
        notifyChunks(count, nextChunkAt);
        lastLoud = millis();
        sentenceStart = millis();
        speechPeak = rms;
        Serial.printf("[MILU] Nghe giong noi RMS %.0f dinh %d (nen %.0f, nguong %.0f), dang ghi...\n",
                      rms, peak, noiseFloor, startAt);
        perfVoiceDetected((int)rms, peak, (int)noiseFloor, (int)startAt);
      } else if (millis() - idleStart >= (unsigned long)idleTimeoutMs) {
        return -2;
      }
      continue;
    }
    for (int i = 0; i < n && count < MAX_WAKE_SAMPLES; i++) recBuf[count++] = chunk[i];
    notifyChunks(count, nextChunkAt);
    if (rms > speechPeak) speechPeak = rms;
    float endAt = threshold * 0.55f;
    if (noiseFloor * 1.2f > endAt) endAt = noiseFloor * 1.2f;
    if (speechPeak * 0.18f > endAt) endAt = speechPeak * 0.18f;
    lastEndAt = endAt;
    if (rms > endAt) lastLoud = millis();
    else if (millis() - sentenceStart >= 300 &&
             millis() - lastLoud >= (unsigned long)(
                 rms <= noiseFloor * 1.25f ? WAKE_SILENCE_FAST_MS
                                           : silenceMs)) {
      Serial.printf("[MILU] Dut tieng RMS %.0f (nen %.0f, nguong chot %.0f)\n",
                    rms, noiseFloor, endAt);
      break;
    }
  }
  if (count < SAMPLE_RATE * WAKE_MIN_MS / 1000) return 0;
  Serial.printf("[MILU] Chot cau %.1f giay (dinh RMS %.0f, nen %.0f)\n",
                count / (float)SAMPLE_RATE, speechPeak, noiseFloor);
  perfSentenceClosed(count, (int)speechPeak, (int)noiseFloor, (int)lastEndAt);
  return count;
}
