#include "talk_client.h"
#include "robot_config.h"
#include "config_store.h"
#include "audio_in.h"
#include "audio_out.h"
#include "button.h"
#include "offline_fallback.h"
#include "perf_log.h"
#include <HTTPClient.h>
#include <WiFiClientSecure.h>

// ============================================================
// Kiến trúc bất đồng bộ 2.9.0 — ba chủ sở hữu, không khóa nhau:
//   vòng lặp chính : micro (audio_in) + nút BOOT + tải câu TTS
//   task gửi core 0 : POST /talk/chunk theo queue trong lúc ghi
//   task phát core 1: I2S loa, phát câu trong queue phát
// Mỗi kênh I2S chỉ một task chạm vào (micro: chính, loa: task
// phát) nên không tranh chấp driver. Hủy tác vụ cũ: tăng số thế
// hệ (generation), việc cũ trong queue bị bỏ qua khi tới lượt.
// Không delay() dài: chờ bằng vTaskDelay 5ms + kiểm tra nút.
// ============================================================

static unsigned long lastReplyMs = 0;  // cua so hoi thoai phia robot
static bool robotSleeping = false;     // server bao dang ngu (X-Sleeping)
static bool deepSleepPending = false;  // chao ngu phat tron, cho ngu sau

// --- HTTP context: giu WiFiClientSecure song cung HTTPClient ---
struct HttpCtx {
  HTTPClient http;
  WiFiClientSecure secure;
  bool begin(const char* path, int timeoutMs) {
    http.setTimeout(timeoutMs);
    http.setReuse(true);  // 2.9.3: keep-alive, khoi handshake moi chunk
#if FEATURE_HTTPS
    if (strlen(SERVER_ROOT_CA) > 0) secure.setCACert(SERVER_ROOT_CA);
    else secure.setInsecure();
    return http.begin(secure, String("https://") + cfg.host + ":" + cfg.port + path);
#else
    return http.begin(String("http://") + cfg.host + ":" + cfg.port + path);
#endif
  }
  void authHeaders() {
    http.addHeader("X-Device-Id", deviceId());
    http.addHeader("X-Device-Token", cfg.token);
  }
};

// ============================================================
// TASK PHÁT + QUEUE CÂU (Streaming TTS: phát ngay câu đầu,
// vòng lặp chính tải câu sau song song)
// ============================================================
struct PlayJob {
  uint8_t* base;      // bo dem PSRAM chua WAV, task phat giai phong
  int16_t* pcm;       // base + 44
  int samples;
  uint32_t rate;
  uint32_t gen;
  bool bargeIn;
};
static QueueHandle_t playQueue = nullptr;
static TaskHandle_t playTaskHandle = nullptr;
static volatile uint32_t playGen = 0;
static volatile bool playStop = false;
static volatile int playEnqueued = 0;
static volatile int playCompleted = 0;
static volatile unsigned long playTotalMs = 0;  // tong thoi luong da day queue

static void playTask(void*) {
  PlayJob job;
  for (;;) {
    if (xQueueReceive(playQueue, &job, portMAX_DELAY) != pdTRUE) continue;
    if (job.gen == playGen && !playStop) {
      perfFirstPlay();
      audioOutPlayPcmInterruptible(job.pcm, job.samples, job.rate,
                                   &playStop, job.bargeIn);
    }
    free(job.base);
    playCompleted++;
  }
}

static bool ensurePlayTask() {
  if (playTaskHandle) return true;
  if (!playQueue) playQueue = xQueueCreate(12, sizeof(PlayJob));
  if (!playQueue) return false;
  // Core 1 cung vong lap chinh: I2S loa + ghi DMA nhe, khong tranh
  // core 0 cua Wi-Fi/task gui. Stack 6KB du cho writeGained.
  bool ok = xTaskCreatePinnedToCore(playTask, "milu_play", 6144, nullptr,
                                    2, &playTaskHandle, 1) == pdPASS;
  if (ok) Serial.printf("[RAM] Task phat OK, heap trong %u, PSRAM trong %u\n",
                        ESP.getFreeHeap(), ESP.getFreePsram());
  return ok;
}

// Bat dau mot luot phat moi: huy hang cau cua luot cu (the he moi).
static void playSessionBegin() {
  playGen++;
  playStop = false;
  playEnqueued = 0;
  playCompleted = 0;
  playTotalMs = 0;
}

static bool playEnqueue(uint8_t* base, int totalBytes, uint32_t rate,
                        bool bargeIn) {
  if (!ensurePlayTask()) return false;
  PlayJob job{base, (int16_t*)(base + 44), (totalBytes - 44) / 2,
              rate, playGen, bargeIn};
  // Queue day (4 cau dang cho): cho task phat xu ly bot, kiem tra
  // ngat loi trong luc cho de khong khoa vong lap chinh.
  unsigned long queueStart = millis();
  unsigned long pressedSince = 0;
  while (xQueueSend(playQueue, &job, pdMS_TO_TICKS(50)) != pdTRUE) {
    if (playStop) return false;
    if (millis() - queueStart > 20000) {  // chong treo: task phat ket
      Serial.println("[LOA] Queue phat ket qua 20 giay, bo cau");
      playStop = true;
      return false;
    }
    if (bargeIn && buttonHeld()) {
      if (!pressedSince) pressedSince = millis();
      else if (millis() - pressedSince >= 60) { playStop = true; return false; }
    } else pressedSince = 0;
  }
  playEnqueued++;
  if (rate) playTotalMs += (unsigned long)job.samples * 1000 / rate;
  return true;
}

// 2.9.3: day mot khoi PCM tho (khong header WAV) vao queue phat.
static bool playEnqueueBlock(uint8_t* base, int bytes, uint32_t rate,
                             bool bargeIn) {
  if (!ensurePlayTask()) return false;
  PlayJob job{base, (int16_t*)base, bytes / 2, rate, playGen, bargeIn};
  unsigned long queueStart = millis();
  while (xQueueSend(playQueue, &job, pdMS_TO_TICKS(50)) != pdTRUE) {
    if (playStop || millis() - queueStart > 20000) { playStop = true; return false; }
    if (bargeIn && buttonHeld()) { playStop = true; return false; }
  }
  playEnqueued++;
  if (rate) playTotalMs += (unsigned long)job.samples * 1000 / rate;
  return true;
}

// Cho phat xong (hoac bi ngat). Kiem tra nut BOOT + (neu bat) giong
// noi to trong luc cho. Tra true neu bi ngat loi.
static bool playWaitDone(bool bargeIn) {
  unsigned long pressedSince = 0;
  unsigned long loudSince = 0;
  // Chong treo: han cho = tong thoi luong tieng + 15 giay du phong.
  unsigned long deadline = millis() + playTotalMs + 15000;
  while (playCompleted < playEnqueued) {
    if (millis() > deadline) {
      Serial.println("[LOA] Phat qua han, dung de khong treo he thong");
      playStop = true;
      break;
    }
    if (playStop) break;
    if (bargeIn && buttonHeld()) {
      if (!pressedSince) pressedSince = millis();
      else if (millis() - pressedSince >= 60) {
        playStop = true;
        Serial.println("[NGAT LOI] Bam BOOT - dung phat");
        break;
      }
    } else pressedSince = 0;
#if FEATURE_VOICE_BARGE_IN
    if (bargeIn) {
      int rms = audioInPollRms();  // ~16ms/cum, thay cho delay
      if (rms > BARGE_VOICE_RMS) {
        if (!loudSince) loudSince = millis();
        else if (millis() - loudSince >= BARGE_VOICE_MS) {
          playStop = true;
          Serial.printf("[NGAT LOI] Giong noi to RMS %d - dung phat\n", rms);
          break;
        }
      } else loudSince = 0;
      continue;
    }
#endif
    vTaskDelay(pdMS_TO_TICKS(5));
  }
  // Cho task phat bo not cac cau con lai (nhanh, khong phat)
  unsigned long start = millis();
  while (playCompleted < playEnqueued && millis() - start < 2000)
    vTaskDelay(pdMS_TO_TICKS(5));
  return playStop;
}

// Tai tron mot WAV vao PSRAM. Tra base (caller giai phong hoac day
// vao queue phat) + tong byte + sample rate; nullptr neu loi/ngat.
// Tai tron mot cau roi moi phat: cau TTS server da tao xong truoc
// khi gui, tai qua LAN nhanh; doi lai duoc tai cau sau song song
// luc phat cau truoc + ngat loi sach.
static uint8_t* downloadWav(HttpCtx& ctx, int& totalBytes,
                            uint32_t& rate, bool bargeIn) {
  int len = ctx.http.getSize();
  WiFiClient* stream = ctx.http.getStreamPtr();
  const int CAP = 2 * 1024 * 1024;
  int capacity = (len > 0) ? len : 65536;
  if (capacity > CAP) return nullptr;
  uint8_t* buf = (uint8_t*)ps_malloc(capacity);
  if (!buf) return nullptr;
  int got = 0;
  unsigned long lastData = millis();
  unsigned long pressedSince = 0;
  unsigned long downloadStart = millis();
  while ((len < 0 || got < len) && millis() - lastData < 15000 &&
         millis() - downloadStart < 60000) {
    if (bargeIn && buttonHeld()) {
      if (!pressedSince) pressedSince = millis();
      else if (millis() - pressedSince >= 60) {
        playStop = true;
        Serial.println("[NGAT LOI] Bam BOOT luc tai cau - dung");
        free(buf);
        return nullptr;
      }
    } else pressedSince = 0;
    int avail = stream->available();
    if (avail <= 0) {
      if (!ctx.http.connected()) break;
      vTaskDelay(pdMS_TO_TICKS(2));
      continue;
    }
    if (got + avail > capacity) {
      int next = capacity * 2;
      if (next > CAP) { free(buf); return nullptr; }
      uint8_t* bigger = (uint8_t*)ps_realloc(buf, next);
      if (!bigger) { free(buf); return nullptr; }
      buf = bigger;
      capacity = next;
    }
    int r = stream->read(buf + got, min(avail, capacity - got));
    if (r > 0) { got += r; lastData = millis(); }
  }
  if (got <= 44 || memcmp(buf, "RIFF", 4) != 0) { free(buf); return nullptr; }
  rate = SAMPLE_RATE;
  memcpy(&rate, buf + 24, 4);
  totalBytes = got;
  return buf;
}

// 2.9.3: phat luong PCM ngay tu khoi dau, khong tai tron WAV.
// Doc header 44 byte, sau do day tung khoi 16KB vao queue phat khi
// nhan du; task phat keu trong luc mang tai tiep. Tra tong byte
// PCM da day queue, -1 neu loi/ngat.
static int streamWavToQueue(HttpCtx& ctx, uint32_t& rate, bool bargeIn) {
  WiFiClient* stream = ctx.http.getStreamPtr();
  int len = ctx.http.getSize();
  uint8_t header[44];
  int hgot = 0;
  unsigned long lastData = millis();
  while (hgot < 44 && millis() - lastData < 15000) {
    int avail = stream->available();
    if (avail <= 0) {
      if (!ctx.http.connected()) break;
      vTaskDelay(pdMS_TO_TICKS(2)); continue;
    }
    int r = stream->read(header + hgot, min(avail, 44 - hgot));
    if (r > 0) { hgot += r; lastData = millis(); }
  }
  if (hgot < 44 || memcmp(header, "RIFF", 4) != 0) return -1;
  rate = SAMPLE_RATE;
  memcpy(&rate, header + 24, 4);
  int remaining = (len > 44) ? len - 44 : -1;
  int totalPcm = 0;
  int carry = -1;  // byte le giu sang khoi sau, giu thang mau PCM16
  while (remaining != 0 && millis() - lastData < 15000) {
    if (bargeIn && buttonHeld()) { playStop = true; return -1; }
    const int BLOCK = 16384;
    uint8_t* buf = (uint8_t*)ps_malloc(BLOCK);
    if (!buf) return -1;
    int got = 0;
    if (carry >= 0) { buf[got++] = (uint8_t)carry; carry = -1; }
    while (got < BLOCK && remaining != 0 &&
           millis() - lastData < 15000) {
      int avail = stream->available();
      if (avail <= 0) {
        if (!ctx.http.connected()) { remaining = 0; break; }
        // Khoi da co du lieu thi day phat ngay, khong cho day khoi
        if (got >= 4096) break;
        vTaskDelay(pdMS_TO_TICKS(2)); continue;
      }
      int want = min(avail, BLOCK - got);
      if (remaining > 0) want = min(want, remaining);
      int r = stream->read(buf + got, want);
      if (r > 0) {
        got += r; lastData = millis();
        if (remaining > 0) remaining -= r;
      }
    }
    if (got == 0) { free(buf); break; }
    if (got % 2 == 1 && remaining != 0) { carry = buf[got - 1]; got--; }
    if (got == 0) { free(buf); continue; }
    totalPcm += got;
    if (!playEnqueueBlock(buf, got, rate, bargeIn)) { free(buf); return -1; }
  }
  return totalPcm;
}

// Tai cau tiep theo trong dong TTS va day vao queue phat.
// Tra 1 = da day queue; 0 = het cau (204); -1 = loi; 2 = ngat loi.
static int fetchNextSentence(const String& streamId, int index) {
  char path[96];
  snprintf(path, sizeof(path), "/talk/next?stream=%s&index=%d",
           streamId.c_str(), index);
  HttpCtx ctx;
  if (!ctx.begin(path, 30000)) return -1;
  ctx.authHeaders();
  int code = ctx.http.GET();
  if (code == 204) { ctx.http.end(); return 0; }
  if (code != 200) {
    Serial.printf("[NET] GET %s loi HTTP %d\n", path, code);
    ctx.http.end();
    return -1;
  }
  uint32_t rate = SAMPLE_RATE;
  int total = streamWavToQueue(ctx, rate, true);  // prefetch phat luong
  ctx.http.end();
  if (total < 0) return playStop ? 2 : -1;
  return 1;
}

// Phat tra loi tu mot HTTP 200 da mo (cau dau trong body, cac cau
// sau qua /talk/next). Tra 1 = phat tron; 2 = ngat loi; -1 = loi.
static int playReply(HttpCtx& ctx) {
  String vol = ctx.http.header("X-Volume-Level");
  if (vol.length() > 0) audioOutSetVolume(vol.toInt());
  String streamId = ctx.http.header("X-Stream-Id");
  int streamTotal = ctx.http.header("X-Stream-Total").toInt();

  playSessionBegin();
  uint32_t rate = SAMPLE_RATE;
  int total = streamWavToQueue(ctx, rate, true);  // keu tu khoi dau
  ctx.http.end();
  if (total < 0) {
    perfError("download_reply", playStop ? 2 : -1);
    if (robotSleeping) deepSleepPending = true;  // 2.9.6: loi tai van ngu sau
    return playStop ? 2 : -1;
  }
  perfReplyDownloaded(total + 44, max(streamTotal, 1));
  Serial.printf("[NET] Nhan tra loi %d byte PCM, %u Hz, %d cau\n",
                total, rate, max(streamTotal, 1));
  // Tai cac cau sau trong luc cau dau dang phat (chong cheo)
  for (int i = 1; i < streamTotal && !playStop; i++) {
    if (fetchNextSentence(streamId, i) != 1) break;
  }
  bool interrupted = playWaitDone(true);
  lastReplyMs = millis();
  if (interrupted) {
    perfError("barge_in", 2);
    talkCancelServerAsync();  // huy hang TTS phia server
    if (robotSleeping) deepSleepPending = true;  // 2.9.6: ngat loi van ngu sau
    return 2;
  }
  Serial.println("[XONG] Giu nut BOOT hoac goi Milu de noi tiep");
  if (robotSleeping) deepSleepPending = true;  // chao ngu phat tron
  return 1;
}

static int handleTalkHttpCode(int code, const char* what) {
  perfReplyHeaders(code);
  // Tra 0 neu code la 200/204 (caller xu ly tiep), else ma loi am.
  if (code == 200 || code == 204) return 0;
  perfError(what, code);
  if (code == 401)
    Serial.println("[NET] Server tu choi (401): robot chua dang ky hoac sai token - giu BOOT luc bat nguon de cai lai");
  else if (code == 429)
    Serial.println("[NET] Vuot gioi han luot noi trong gio (429)");
  else
    Serial.printf("[NET] %s loi HTTP %d - kiem tra dia chi server\n", what, code);
  audioOutBeep(300, 300);
  return -1;
}

// ============================================================
// TASK GỬI + QUEUE CHUNK (gửi đoạn 0,5s trong lúc ghi)
// ============================================================
struct ChunkJob {
  uint32_t gen;
  int startSample;  // vi tri trong bo dem ghi am (on dinh, chi ghi them)
  int samples;
  int seq;          // -1 = lenh cancel server
  bool wakeCheck;
};
bool talkRobotSleeping() { return robotSleeping; }
bool talkDeepSleepPending() { return deepSleepPending; }
static void noteSleepingHeader(HttpCtx& ctx) {
  String v = ctx.http.header("X-Sleeping");
  Serial.printf("[NGU] X-Sleeping=%s\n", v.length() ? v.c_str() : "(thieu)");
  if (v.length()) {
    bool nowSleeping = v == "1";
    bool robotSleepingWas = robotSleeping;
    if (nowSleeping != robotSleeping)
      Serial.println(nowSleeping ? "[NGU] Lenh ngu - chao xong vao ngu sau, bam BOOT moi day" : "[NGU] Da thuc day");
    robotSleeping = nowSleeping;
    // 2.9.6: dat co ngu sau NGAY khi server bao ngu, khong cho
    // playReply di het duong thanh cong (ngat loi/loi tai tung lam
    // mat co, robot thuc nghe tiep). Vong lap chinh chi vao ngu
    // sau khi cau chao phat xong vi playReply chay dong bo truoc.
    // Chi dat co khi vua chuyen thuc->ngu (lenh ngu). Dang ngu
    // san ma nghe lom 204 thi khong dat lai, tranh vua day bang
    // BOOT da ngu tiep.
    // 2.9.7: MOI luot X-Sleeping=1 deu dat co ngu sau, khong chi
    // chuyen thuc->ngu. Robot vua day gia (deep sleep loi) ma
    // server van bao ngu thi ngu lai ngay sau luot 204, khong
    // nghe/gui chunk tiep. Day that bang BOOT: server xoa trang
    // thai ngu, header tra 0, co bi xoa o dong duoi.
    if (nowSleeping) deepSleepPending = true;
    if (!nowSleeping) deepSleepPending = false;
  }
}
static QueueHandle_t sendQueue = nullptr;
static TaskHandle_t sendTaskHandle = nullptr;
static volatile uint32_t streamGen = 0;
static volatile int streamSentChunks = 0;
static volatile bool streamFailed = false;
static bool streamWakeCheck = false;
static int streamNextStart = 0;
static int streamNextSeq = 0;

static bool postCancelNow() {
  HttpCtx ctx;
  if (!ctx.begin("/talk/cancel", 3000)) return false;
  ctx.authHeaders();
  int code = ctx.http.POST((uint8_t*)"", 0);
  ctx.http.end();
  return code == 200;
}

static void sendTask(void*) {
  ChunkJob job;
  for (;;) {
    if (xQueueReceive(sendQueue, &job, portMAX_DELAY) != pdTRUE) continue;
    if (job.seq < 0) {  // cancel: luon chay, giu thu tu FIFO
      postCancelNow();
      continue;
    }
    if (job.gen != streamGen || streamFailed) continue;  // tac vu cu
    static HttpCtx ctx;  // 2.9.3: giu ket noi keep-alive giua cac chunk
    bool ok = false;
    int code = 0;
    unsigned long sendStarted = millis();
    for (int attempt = 0; attempt < 2 && !ok; attempt++) {
    if (ctx.begin("/talk/chunk", 4000)) {
      ctx.authHeaders();
      ctx.http.addHeader("Content-Type", "application/octet-stream");
      ctx.http.addHeader("X-Chunk-Seq", String(job.seq));
      ctx.http.addHeader("X-Stream-Session", String(job.gen));
      ctx.http.addHeader("X-Talk-Source", job.wakeCheck ? "wake" : "button");
      if (job.wakeCheck) ctx.http.addHeader("X-Wake-Mode", "check");
      const char* collect[] = {"X-Sleeping"};
      ctx.http.collectHeaders(collect, 1);
      code = ctx.http.POST(
          (uint8_t*)(audioInBuffer() + job.startSample), job.samples * 2);
      ok = (code == 200);
      // 2.9.7: server bao dang ngu ngay tu chunk dau -> dat co
      // ngu sau + dung gui cac doan sau, khong spam chunk 8 giay.
      if (ok && job.wakeCheck && ctx.http.header("X-Sleeping") == "1") {
        robotSleeping = true;
        deepSleepPending = true;
        streamFailed = true;
        Serial.println("[NGU] Chunk bao dang ngu - dung gui, vao ngu sau");
      }
      ctx.http.end();
    }
    // Loi tam thoi (mang/5xx) thu lai nhanh 1 lan; loi fatal
    // 401/404/409 thi fallback ngay, khong thu lai.
    if (!ok && (code == 401 || code == 404 || code == 409)) break;
    }
    if (!ok)
      Serial.printf("[CHUNK] Gui doan %d loi HTTP %d - se lui /talk tron cau\n",
                    job.seq, code);
    perfChunkSent(job.seq, ok, code, millis() - sendStarted);
    if (job.gen != streamGen) continue;
    if (ok) streamSentChunks++;
    else streamFailed = true;
  }
}

static bool ensureSendTask() {
  if (sendTaskHandle) return true;
  if (!sendQueue) sendQueue = xQueueCreate(32, sizeof(ChunkJob));
  if (!sendQueue) return false;
  // Core 0 (cung Wi-Fi), stack 12KB cho HTTPClient (+TLS khi bat).
  bool ok = xTaskCreatePinnedToCore(sendTask, "milu_send", 12288, nullptr,
                                    1, &sendTaskHandle, 0) == pdPASS;
  if (ok) Serial.printf("[RAM] Task gui OK, heap trong %u, PSRAM trong %u\n",
                        ESP.getFreeHeap(), ESP.getFreePsram());
  return ok;
}

void talkCancelServerAsync() {
  if (!ensureSendTask()) return;
  ChunkJob job{streamGen, 0, 0, -1, false};
  xQueueSend(sendQueue, &job, 0);  // day thi bo, server tu het han phien
}

// Callback tu audio_in moi khi du 0,5s tieng: chi ghi queue, rat nhe,
// khong khoa viec ghi am. Doan tham chieu bo dem ghi (chi ghi them
// trong mot cau, khong bi ghi de cho toi khi finish xong).
static void streamFeed(int totalSamples) {
  while (streamNextStart + STREAM_CHUNK_SAMPLES <= totalSamples) {
    ChunkJob job{streamGen, streamNextStart, STREAM_CHUNK_SAMPLES,
                 streamNextSeq, streamWakeCheck};
    perfChunkQueued(job.seq);
    if (!sendQueue || xQueueSend(sendQueue, &job, 0) != pdTRUE) {
      perfError("chunk_queue_full", job.seq);
      streamFailed = true;
      Serial.println("[CHUNK] Queue gui day - se lui /talk tron cau");
      return;
    }
    streamNextStart += STREAM_CHUNK_SAMPLES;
    streamNextSeq++;
  }
}

void talkStreamBegin(bool wakeCheck) {
  streamGen++;  // huy tac vu gui cua luot cu con trong queue
  streamSentChunks = 0;
  streamFailed = !ensureSendTask();
  streamWakeCheck = wakeCheck;
  streamNextStart = 0;
  streamNextSeq = 0;
  audioInSetChunkCallback(streamFeed);
}

void talkStreamAbort() {
  audioInSetChunkCallback(nullptr);
  bool sentAny = streamSentChunks > 0 || streamNextSeq > 0;
  streamGen++;
  if (sentAny) talkCancelServerAsync();
}

int talkStreamFinish(int samples, bool wakeCheck) {
  audioInSetChunkCallback(nullptr);
  int fullChunks = samples / STREAM_CHUNK_SAMPLES;
  // Cho task gui day not cac doan tron (thuong da xong trong luc noi)
  unsigned long start = millis();
  while (!streamFailed && streamSentChunks < fullChunks &&
         millis() - start < 4000)
    vTaskDelay(pdMS_TO_TICKS(5));
  if (streamFailed || streamSentChunks < fullChunks) {
    perfError("chunk_wait_timeout", streamSentChunks);
    // Khong gui cancel o day: cancel bat dong bo co the toi server
    // giua luc /talk du phong dang xu ly va huy nham luot do. Phien
    // do dang tu het han 30s hoac bi seq 0 cua cau sau thay the.
    Serial.println("[CHUNK] Gui theo doan loi, lui /talk tron cau");
    return -2;
  }
  // Doan cuoi (<0,5s) di kem body finish: tiet kiem mot vong mang.
  int tailStart = fullChunks * STREAM_CHUNK_SAMPLES;
  int tailSamples = samples - tailStart;
  perfFinishStart("/talk/finish");
  HttpCtx ctx;
  if (!ctx.begin("/talk/finish", 60000)) return -2;
  ctx.authHeaders();
  ctx.http.addHeader("Content-Type", "application/octet-stream");
  ctx.http.addHeader("X-Chunk-Seq", String(fullChunks));
  ctx.http.addHeader("X-Stream-Session", String(streamGen));
  ctx.http.addHeader("X-Stream", "1");
  ctx.http.addHeader("X-Talk-Source", wakeCheck ? "wake" : "button");
  if (wakeCheck) ctx.http.addHeader("X-Wake-Mode", "check");
  const char* collect[] = {"X-Volume-Level", "X-Stream-Id", "X-Stream-Total", "X-Sleeping"};
  ctx.http.collectHeaders(collect, 4);
  Serial.printf("[NET] Chot cau %.1f giay (%d doan da gui truoc, duoi %d mau)\n",
                samples / (float)SAMPLE_RATE, fullChunks, tailSamples);
  int code = ctx.http.POST((uint8_t*)(audioInBuffer() + tailStart),
                           tailSamples * 2);
  perfReplyHeaders(code);
  noteSleepingHeader(ctx);
  if (code == 204) {
    ctx.http.end();
    Serial.println("[MILU] Server im lang - khong goi ten, nghe tiep");
    return 0;
  }
  if (code == 404 || code == 409) {  // server cu / thieu doan
    perfError("finish_fallback", code);
    ctx.http.end();
    Serial.println("[CHUNK] Server khong nhan finish, lui /talk tron cau");
    return -2;
  }
  int err = handleTalkHttpCode(code, "/talk/finish");
  if (err) { ctx.http.end(); return err; }
  return playReply(ctx);
}

// ============================================================
// ĐƯỜNG CŨ /talk TRỌN CÂU (tương thích + dự phòng)
// ============================================================
int talkSendAndPlay(int samples, bool wakeCheck) {
  // 2.8.8: bo cau dem "Da, em nghe day" theo lenh Richard -
  // gui thang len server, phan hoi luon bang cau tra loi that.
  int dataBytes = samples * 2;
  uint8_t header[44];
  memcpy(header, "RIFF", 4);
  uint32_t riffSize = 36 + dataBytes;
  memcpy(header + 4, &riffSize, 4);
  memcpy(header + 8, "WAVEfmt ", 8);
  uint32_t fmtSize = 16;   memcpy(header + 16, &fmtSize, 4);
  uint16_t fmt = 1;        memcpy(header + 20, &fmt, 2);
  uint16_t ch = 1;         memcpy(header + 22, &ch, 2);
  uint32_t sr = SAMPLE_RATE; memcpy(header + 24, &sr, 4);
  uint32_t byteRate = sr * 2; memcpy(header + 28, &byteRate, 4);
  uint16_t blockAlign = 2; memcpy(header + 32, &blockAlign, 2);
  uint16_t bits = 16;      memcpy(header + 34, &bits, 2);
  memcpy(header + 36, "data", 4);
  memcpy(header + 40, &dataBytes, 4);

  uint8_t* wav = (uint8_t*)ps_malloc(44 + dataBytes);
  if (!wav) { Serial.println("[NET] Het bo nho"); return -1; }
  memcpy(wav, header, 44);
  memcpy(wav + 44, audioInBuffer(), dataBytes);

  HttpCtx ctx;
  if (!ctx.begin("/talk", 60000)) { free(wav); return -1; }
  ctx.http.addHeader("Content-Type", "audio/wav");
  ctx.authHeaders();
  ctx.http.addHeader("X-Talk-Source", wakeCheck ? "wake" : "button");
  if (wakeCheck) ctx.http.addHeader("X-Wake-Mode", "check");
  ctx.http.addHeader("X-Stream", "1");  // phat theo dong tung cau
  const char* collect[] = {"X-Volume-Level", "X-Stream-Id", "X-Stream-Total", "X-Sleeping"};
  ctx.http.collectHeaders(collect, 4);
  perfFinishStart("/talk");
  Serial.printf("[NET] Gui %d mau (%.1f giay) len server...\n",
                samples, samples / (float)SAMPLE_RATE);
  int code = ctx.http.POST(wav, 44 + dataBytes);
  free(wav);
  noteSleepingHeader(ctx);
  if (code == 204) {
    ctx.http.end();
    Serial.println("[MILU] Server im lang - khong goi ten, nghe tiep");
    return 0;
  }
  int err = handleTalkHttpCode(code, "/talk");
  if (err) { ctx.http.end(); return err; }
  return playReply(ctx);
}

int serverWavFetchAndPlay(const char* path, bool bargeIn) {
  HttpCtx ctx;
  if (!ctx.begin(path, 30000)) return -1;
  ctx.authHeaders();
  int code = ctx.http.GET();
  if (code == 204) { ctx.http.end(); return 0; }
  if (code != 200) {
    Serial.printf("[NET] GET %s loi HTTP %d\n", path, code);
    ctx.http.end();
    return -1;
  }
  playSessionBegin();
  uint32_t rate = SAMPLE_RATE;
  int total = streamWavToQueue(ctx, rate, bargeIn);
  ctx.http.end();
  if (total < 0) return playStop ? 2 : -1;
  bool interrupted = playWaitDone(bargeIn);
  if (interrupted) {
    talkCancelServerAsync();
    return 2;
  }
  return 1;
}

int reminderPollAndPlay() {
  int r = serverWavFetchAndPlay("/reminder/next");
  if (r == 1) Serial.println("[NHAC VIEC] Da doc nhac viec toi gio");
  return r;
}
