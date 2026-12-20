// ============================================================
// MODULE: audio_in — MICRO (INMP441)
// Nhiệm vụ : Ghi âm 16kHz mono 16-bit vào PSRAM trong lúc giữ nút nói.
// Chân nối : WS GPIO4, SCK GPIO5, SD GPIO6; VDD->3V3 (không 5V),
//            GND->GND, L/R->GND.
// Thay thế : Đổi micro khác chỉ sửa module này, giữ giao diện dưới.
// ============================================================
#pragma once
#include <Arduino.h>

bool audioInBegin();                    // cấp bộ đệm PSRAM, false nếu lỗi
// Ghi tới khi thả nút hoặc đủ MAX_SECONDS. Trả số mẫu đã ghi.
int audioInRecordWhileHeld();
const int16_t* audioInBuffer();
// Nghe lien tuc toi khi co tieng noi vuot nguong, ghi tron cau toi khi
// im lang silenceMs. Tra so mau; 0 = nhieu qua ngan; -1 = nut BOOT duoc
// bam giua chung (uu tien nut, huy nghe goi ten).
// idleTimeoutMs: ranh qua lau khong co tieng noi thi tra -2 de vong
// lap chinh hoi server nhac viec toi gio.
int audioInListenSentence(int threshold, int silenceMs, int idleTimeoutMs = 20000);
// 2.9.0: callback nhe duoc goi moi khi ghi du them 0,5s tieng
// (STREAM_CHUNK_SAMPLES) trong luc ghi/goi ten, de task gui day doan
// len server song song. Callback chi duoc ghi queue, khong lam mang.
typedef void (*AudioChunkCallback)(int totalSamples);
void audioInSetChunkCallback(AudioChunkCallback cb);
// Doc mot cum micro (~16ms) tra RMS - dung nghe ngat loi khi dang phat
// (chi khi FEATURE_VOICE_BARGE_IN). Tieu thu du lieu micro.
int audioInPollRms();
