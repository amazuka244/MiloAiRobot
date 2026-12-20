// MODULE perf_log — log đo thông số tạm thời để đánh giá độ trễ.
// Tắt bằng FEATURE_PERF_LOG=0 trong robot_config.h; ổn định thì bỏ module.
#pragma once
#include <Arduino.h>

void perfBegin(const char* mode);       // "wake" | "button" | "offline"
void perfVoiceDetected(int rms, int peak, int floorRms, int threshold);
void perfSentenceClosed(int samples, int peakRms, int floorRms, int endThreshold);
void perfChunkQueued(int seq);
void perfChunkSent(int seq, bool ok, int httpCode, unsigned long durationMs);
void perfFinishStart(const char* path);
void perfReplyHeaders(int httpCode);
void perfReplyDownloaded(int bytes, int sentences);
void perfFirstPlay();
void perfError(const char* stage, int code);
void perfDone(int result);              // in 1 dòng [DO] gọn rồi kết thúc lượt
void perfAbort(const char* reason);     // nhiễu/hủy: in nếu đã bắt đầu câu
