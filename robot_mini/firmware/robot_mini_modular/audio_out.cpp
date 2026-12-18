#include "audio_out.h"
#include "robot_config.h"
#include <ESP_I2S.h>

static I2SClass i2sAmp;

void audioOutBeep(int freq, int ms) {
  i2sAmp.setPins(PIN_AMP_BCLK, PIN_AMP_LRC, PIN_AMP_DIN);
  if (!i2sAmp.begin(I2S_MODE_STD, SAMPLE_RATE, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO)) return;
  int total = SAMPLE_RATE * ms / 1000;
  int16_t buf[256];
  for (int n = 0; n < total; n += 256) {
    for (int i = 0; i < 256; i++)
      buf[i] = (int16_t)(6000 * sin(2 * PI * freq * (n + i) / SAMPLE_RATE));
    i2sAmp.write((uint8_t*)buf, sizeof(buf));
  }
  i2sAmp.end();
}

void audioOutPlayStream(WiFiClient* stream, int totalLen, uint32_t sampleRate) {
  i2sAmp.setPins(PIN_AMP_BCLK, PIN_AMP_LRC, PIN_AMP_DIN);
  if (!i2sAmp.begin(I2S_MODE_STD, sampleRate, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO)) return;
  uint8_t buf[1024];
  int remaining = (totalLen > 44) ? totalLen - 44 : 0;
  while (stream->connected() && (remaining > 0 || totalLen < 0)) {
    int avail = stream->available();
    if (avail <= 0) { delay(5); continue; }
    int r = stream->read(buf, min(avail, (int)sizeof(buf)));
    if (r > 0) {
      i2sAmp.write(buf, r);
      if (remaining > 0) remaining -= r;
    }
  }
  i2sAmp.end();
}

void audioOutPlayPcm(const int16_t* pcm, int samples, uint32_t sampleRate) {
  i2sAmp.setPins(PIN_AMP_BCLK, PIN_AMP_LRC, PIN_AMP_DIN);
  if (!i2sAmp.begin(I2S_MODE_STD, sampleRate, I2S_DATA_BIT_WIDTH_16BIT, I2S_SLOT_MODE_MONO)) return;
  i2sAmp.write((uint8_t*)pcm, samples * sizeof(int16_t));
  i2sAmp.end();
}
