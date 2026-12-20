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

bool audioOutBegin();  // mo I2S loa som dau boot, goi 1 lan
// Am luong 1-10 (5 = muc chuan). Ap dung moi tieng phat: tra loi,
// bai hat, bip, nhac viec. Chong vo tieng bang nen mem (soft clip).
void audioOutSetVolume(int level);
int audioOutVolume();
void audioOutBeep(int freq, int ms);
void audioOutTestSong();  // phat bai hat test loa (bam BOOT 2 lan nhanh)
// Phát phần dữ liệu PCM 16-bit mono còn lại trong stream (đã bỏ header WAV).
void audioOutPlayStream(WiFiClient* stream, int totalLen, uint32_t sampleRate);
void audioOutPlayPcm(const int16_t* pcm, int samples, uint32_t sampleRate);
// 2.9.0: phat PCM ngat duoc (ngat loi). Dung khi *stopFlag thanh true,
// hoac (checkButton) nut BOOT duoc giu >=60ms. Tra true neu phat tron,
// false neu bi ngat. Luu y: tieng con trong dem DMA I2S van keu not
// mot doan rat ngan (ESP_I2S khong co API xa dem).
bool audioOutPlayPcmInterruptible(const int16_t* pcm, int samples,
                                  uint32_t sampleRate,
                                  volatile bool* stopFlag,
                                  bool checkButton);
