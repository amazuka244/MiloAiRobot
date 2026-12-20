#include "perf_log.h"
#include "robot_config.h"
#include <esp_heap_caps.h>
#include <string.h>

#if FEATURE_PERF_LOG
struct Perf {
  bool active = false;
  char mode[12] = "";
  unsigned long t0 = 0, voiceAt = 0, closedAt = 0;
  unsigned long firstChunkQueuedAt = 0, firstChunkSentAt = 0, lastChunkSentAt = 0;
  unsigned long finishAt = 0, headersAt = 0, downloadedAt = 0, firstPlayAt = 0;
  int samples = 0, rms = 0, peak = 0, peakRms = 0, floorRms = 0;
  int threshold = 0, endThreshold = 0;
  int chunksQueued = 0, chunksSent = 0, chunkErrors = 0;
  unsigned long chunkMsTotal = 0, chunkMsMax = 0;
  int httpCode = 0, replyBytes = 0, sentences = 0;
  int errors = 0, lastErrorCode = 0;
  char lastErrorStage[20] = "";
  uint32_t minHeap = 0, minPsram = 0;
};
static Perf p;
static portMUX_TYPE mux = portMUX_INITIALIZER_UNLOCKED;

static unsigned long rel(unsigned long t) { return t ? t - p.t0 : 0; }
static void sampleMemory() {
  uint32_t heap = heap_caps_get_free_size(MALLOC_CAP_INTERNAL);
  uint32_t psram = ESP.getFreePsram();
  if (!p.minHeap || heap < p.minHeap) p.minHeap = heap;
  if (!p.minPsram || psram < p.minPsram) p.minPsram = psram;
}
#endif

void perfBegin(const char* mode) {
#if FEATURE_PERF_LOG
  portENTER_CRITICAL(&mux);
  p = Perf();
  p.active = true;
  strncpy(p.mode, mode ? mode : "?", sizeof(p.mode) - 1);
  p.t0 = millis();
  sampleMemory();
  portEXIT_CRITICAL(&mux);
#else
  (void)mode;
#endif
}
void perfVoiceDetected(int rms, int peak, int floorRms, int threshold) {
#if FEATURE_PERF_LOG
  portENTER_CRITICAL(&mux);
  if (p.active && !p.voiceAt) {
    // Wake nghe ranh co the lau: moc 0 tinh tu luc cat tieng (tru
    // ~0,4s dem truoc), khong tinh thoi gian cho ranh truoc do.
    if (strcmp(p.mode, "wake") == 0) p.t0 = millis() - 400;
    p.voiceAt = millis(); p.rms = rms; p.peak = peak;
    p.floorRms = floorRms; p.threshold = threshold; sampleMemory();
  }
  portEXIT_CRITICAL(&mux);
#else
  (void)rms; (void)peak; (void)floorRms; (void)threshold;
#endif
}
void perfSentenceClosed(int samples, int peakRms, int floorRms, int endThreshold) {
#if FEATURE_PERF_LOG
  portENTER_CRITICAL(&mux);
  if (p.active) {
    p.closedAt = millis(); p.samples = samples; p.peakRms = peakRms;
    p.floorRms = floorRms; p.endThreshold = endThreshold; sampleMemory();
  }
  portEXIT_CRITICAL(&mux);
#else
  (void)samples; (void)peakRms; (void)floorRms; (void)endThreshold;
#endif
}
void perfChunkQueued(int seq) {
#if FEATURE_PERF_LOG
  (void)seq;
  portENTER_CRITICAL(&mux);
  if (p.active) {
    if (!p.firstChunkQueuedAt) p.firstChunkQueuedAt = millis();
    p.chunksQueued++;
  }
  portEXIT_CRITICAL(&mux);
#else
  (void)seq;
#endif
}
void perfChunkSent(int seq, bool ok, int httpCode, unsigned long durationMs) {
#if FEATURE_PERF_LOG
  (void)seq;
  portENTER_CRITICAL(&mux);
  if (p.active) {
    unsigned long now = millis();
    if (ok) {
      if (!p.firstChunkSentAt) p.firstChunkSentAt = now;
      p.lastChunkSentAt = now; p.chunksSent++;
    } else {
      p.chunkErrors++; p.errors++; p.lastErrorCode = httpCode;
      strncpy(p.lastErrorStage, "chunk", sizeof(p.lastErrorStage) - 1);
    }
    p.chunkMsTotal += durationMs;
    if (durationMs > p.chunkMsMax) p.chunkMsMax = durationMs;
    sampleMemory();
  }
  portEXIT_CRITICAL(&mux);
#else
  (void)seq; (void)ok; (void)httpCode; (void)durationMs;
#endif
}
void perfFinishStart(const char* path) {
#if FEATURE_PERF_LOG
  (void)path;
  portENTER_CRITICAL(&mux);
  if (p.active && !p.finishAt) p.finishAt = millis();
  portEXIT_CRITICAL(&mux);
#else
  (void)path;
#endif
}
void perfReplyHeaders(int httpCode) {
#if FEATURE_PERF_LOG
  portENTER_CRITICAL(&mux);
  if (p.active) { p.headersAt = millis(); p.httpCode = httpCode; }
  portEXIT_CRITICAL(&mux);
#else
  (void)httpCode;
#endif
}
void perfReplyDownloaded(int bytes, int sentences) {
#if FEATURE_PERF_LOG
  portENTER_CRITICAL(&mux);
  if (p.active) {
    p.downloadedAt = millis(); p.replyBytes = bytes; p.sentences = sentences;
    sampleMemory();
  }
  portEXIT_CRITICAL(&mux);
#else
  (void)bytes; (void)sentences;
#endif
}
void perfFirstPlay() {
#if FEATURE_PERF_LOG
  portENTER_CRITICAL(&mux);
  if (p.active && !p.firstPlayAt) { p.firstPlayAt = millis(); sampleMemory(); }
  portEXIT_CRITICAL(&mux);
#else
#endif
}
void perfError(const char* stage, int code) {
#if FEATURE_PERF_LOG
  portENTER_CRITICAL(&mux);
  if (p.active) {
    p.errors++; p.lastErrorCode = code;
    strncpy(p.lastErrorStage, stage ? stage : "?", sizeof(p.lastErrorStage) - 1);
    p.lastErrorStage[sizeof(p.lastErrorStage) - 1] = 0;
  }
  portEXIT_CRITICAL(&mux);
#else
  (void)stage; (void)code;
#endif
}
void perfDone(int result) {
#if FEATURE_PERF_LOG
  Perf s;
  portENTER_CRITICAL(&mux);
  if (!p.active) { portEXIT_CRITICAL(&mux); return; }
  sampleMemory();
  s = p;
  p.active = false;
  portEXIT_CRITICAL(&mux);
  unsigned long now = millis();
  unsigned long voiceToClose = (s.voiceAt && s.closedAt) ? s.closedAt - s.voiceAt : 0;
  unsigned long closeToPlay = (s.closedAt && s.firstPlayAt) ? s.firstPlayAt - s.closedAt : 0;
  unsigned long finishToHeaders = (s.finishAt && s.headersAt) ? s.headersAt - s.finishAt : 0;
  unsigned long chunkAvg = s.chunksSent + s.chunkErrors
      ? s.chunkMsTotal / (s.chunksSent + s.chunkErrors) : 0;
  Serial.printf(
      "[DO] mode=%s result=%d voice_ms=%lu close_ms=%lu audio_ms=%d "
      "rms=%d peak=%d peak_rms=%d floor=%d thr=%d end_thr=%d "
      "chunk_q_ms=%lu chunk_first_ms=%lu chunk_last_ms=%lu chunks=%d/%d "
      "chunk_avg_ms=%lu chunk_max_ms=%lu finish_ms=%lu headers_ms=%lu "
      "finish_to_headers_ms=%lu reply_ms=%lu first_play_ms=%lu "
      "close_to_play_ms=%lu total_ms=%lu http=%d reply_bytes=%d sentences=%d "
      "heap_min=%u psram_min=%u errors=%d last_error=%s:%d\n",
      s.mode, result, rel(s.voiceAt), rel(s.closedAt),
      s.samples * 1000 / SAMPLE_RATE, s.rms, s.peak, s.peakRms, s.floorRms,
      s.threshold, s.endThreshold, rel(s.firstChunkQueuedAt),
      rel(s.firstChunkSentAt), rel(s.lastChunkSentAt), s.chunksSent,
      s.chunksQueued, chunkAvg, s.chunkMsMax, rel(s.finishAt),
      rel(s.headersAt), finishToHeaders, rel(s.downloadedAt),
      rel(s.firstPlayAt), closeToPlay, now - s.t0, s.httpCode,
      s.replyBytes, s.sentences, (unsigned)s.minHeap, (unsigned)s.minPsram,
      s.errors, s.lastErrorStage[0] ? s.lastErrorStage : "-", s.lastErrorCode);
  (void)voiceToClose;
#else
  (void)result;
#endif
}
void perfAbort(const char* reason) {
#if FEATURE_PERF_LOG
  bool started;
  portENTER_CRITICAL(&mux);
  started = p.active && (p.voiceAt || p.chunksQueued);
  portEXIT_CRITICAL(&mux);
  if (started) {
    perfError(reason ? reason : "abort", 0);
    perfDone(-99);
  } else {
    portENTER_CRITICAL(&mux);
    p.active = false;
    portEXIT_CRITICAL(&mux);
  }
#else
  (void)reason;
#endif
}
