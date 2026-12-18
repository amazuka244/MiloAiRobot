// ============================================================
// MODULE: audio_out — LOA (ampli MAX98357A)
// Nhiệm vụ : Phát tiếng bíp báo hiệu và phát luồng WAV trả lời từ server.
// Chân nối : DIN GPIO7, BCLK GPIO15, LRC GPIO16; VIN->5Vin, SD->3V3,
//            GAIN để trống, loa chỉ vào SPK+/SPK- (không vào GPIO).
// Thay thế : Đổi ampli/loa khác chỉ sửa module này, giữ giao diện dưới.
// ============================================================
#pragma once
#include <Arduino.h>
#include <WiFiClient.h>

void audioOutBeep(int freq, int ms);
// Phát phần dữ liệu PCM 16-bit mono còn lại trong stream (đã bỏ header WAV).
void audioOutPlayStream(WiFiClient* stream, int totalLen, uint32_t sampleRate);
void audioOutPlayPcm(const int16_t* pcm, int samples, uint32_t sampleRate);
