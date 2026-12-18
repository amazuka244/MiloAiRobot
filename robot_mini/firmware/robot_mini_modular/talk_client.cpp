#include "talk_client.h"
#include "robot_config.h"
#include "config_store.h"
#include "audio_in.h"
#include "audio_out.h"
#include <HTTPClient.h>
#include <WiFiClientSecure.h>

bool talkSendAndPlay(int samples) {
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
  if (!wav) { Serial.println("[NET] Het bo nho"); return false; }
  memcpy(wav, header, 44);
  memcpy(wav + 44, audioInBuffer(), dataBytes);

  HTTPClient http;
  http.setTimeout(60000);
#if FEATURE_HTTPS
  WiFiClientSecure secureClient;
  if (strlen(SERVER_ROOT_CA) > 0) secureClient.setCACert(SERVER_ROOT_CA);
  else {
    secureClient.setInsecure();
    Serial.println("[CANH BAO] HTTPS chua co root CA - bo kiem chung chi, chi de test");
  }
  http.begin(secureClient, String("https://") + cfg.host + ":" + cfg.port + "/talk");
#else
  http.begin(String("http://") + cfg.host + ":" + cfg.port + "/talk");
#endif
  http.addHeader("Content-Type", "audio/wav");
  http.addHeader("X-Device-Id", deviceId());
  http.addHeader("X-Device-Token", cfg.token);
  Serial.printf("[NET] Gui %d mau (%.1f giay) len server...\n", samples, samples / (float)SAMPLE_RATE);
  int code = http.POST(wav, 44 + dataBytes);
  free(wav);
  if (code != 200) {
    if (code == 401)
      Serial.println("[NET] Server tu choi (401): robot chua dang ky hoac sai token - giu BOOT luc bat nguon de cai lai");
    else if (code == 429)
      Serial.println("[NET] Vuot gioi han luot noi trong gio (429)");
    else
      Serial.printf("[NET] Server loi HTTP %d - kiem tra dia chi server\n", code);
    http.end();
    audioOutBeep(300, 300);
    return false;
  }

  int len = http.getSize();
  WiFiClient* stream = http.getStreamPtr();
  uint8_t hdr[44];
  int readHdr = 0;
  while (readHdr < 44 && http.connected()) {
    int r = stream->read(hdr + readHdr, 44 - readHdr);
    if (r > 0) readHdr += r;
  }
  uint32_t replyRate = SAMPLE_RATE;
  if (readHdr == 44 && memcmp(hdr, "RIFF", 4) == 0)
    memcpy(&replyRate, hdr + 24, 4);
  Serial.printf("[NET] Nhan tra loi, sample rate %u Hz\n", replyRate);

  audioOutPlayStream(stream, len, replyRate);
  http.end();
  Serial.println("[XONG] Giu nut BOOT de noi tiep");
  return true;
}
