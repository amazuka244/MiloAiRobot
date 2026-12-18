#include "audio_in.h"
#include "robot_config.h"
#include "button.h"
#include <ESP_I2S.h>

static I2SClass i2sMic;
static int16_t* recBuf = nullptr;
static const int MAX_SAMPLES = SAMPLE_RATE * MAX_SECONDS;

bool audioInBegin() {
  recBuf = (int16_t*)ps_malloc(MAX_SAMPLES * sizeof(int16_t));
  return recBuf != nullptr;
}

const int16_t* audioInBuffer() { return recBuf; }

int audioInRecordWhileHeld() {
  i2sMic.setPins(PIN_MIC_SCK, PIN_MIC_WS, -1, PIN_MIC_SD);
  if (!i2sMic.begin(I2S_MODE_STD, SAMPLE_RATE, I2S_DATA_BIT_WIDTH_32BIT, I2S_SLOT_MODE_MONO)) {
    Serial.println("[MIC] Loi khoi tao I2S");
    return 0;
  }
  int count = 0;
  int32_t raw[256];
  while (buttonHeld() && count < MAX_SAMPLES) {
    size_t got = i2sMic.readBytes((char*)raw, sizeof(raw));
    int n = got / sizeof(int32_t);
    for (int i = 0; i < n && count < MAX_SAMPLES; i++) {
      int32_t v = (raw[i] >> 14);            // INMP441 24-bit trong khung 32-bit
      if (v > 32767) v = 32767;
      if (v < -32768) v = -32768;
      recBuf[count++] = (int16_t)v;
    }
  }
  i2sMic.end();
  return count;
}
