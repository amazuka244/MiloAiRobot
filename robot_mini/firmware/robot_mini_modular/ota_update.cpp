#include "ota_update.h"
#include "robot_config.h"
#include "config_store.h"
#include "audio_out.h"
#include <ArduinoOTA.h>
#include <HTTPClient.h>
#include <HTTPUpdate.h>

void otaBegin() {
  ArduinoOTA.setHostname("robot-mini");
  ArduinoOTA.onStart([]() { Serial.println("[OTA] Dang nhan firmware moi qua Wi-Fi..."); });
  ArduinoOTA.onEnd([]()   { Serial.println("[OTA] Xong, khoi dong lai"); });
  ArduinoOTA.onError([](ota_error_t e) { Serial.printf("[OTA] Loi %u\n", e); });
  ArduinoOTA.begin();
}

void otaLoop() { ArduinoOTA.handle(); }

static bool isNewerVersion(const String& latest) {
  int cur[3] = {0, 0, 0}, srv[3] = {0, 0, 0};
  sscanf(FIRMWARE_VERSION, "%d.%d.%d", &cur[0], &cur[1], &cur[2]);
  if (sscanf(latest.c_str(), "%d.%d.%d", &srv[0], &srv[1], &srv[2]) < 1) return false;
  for (int i = 0; i < 3; i++) {
    if (srv[i] != cur[i]) return srv[i] > cur[i];
  }
  return false;
}

void otaCheckUpdate() {
  String base = String("http://") + cfg.host + ":" + cfg.port;
  HTTPClient http;
  http.setTimeout(5000);
  if (!http.begin(base + "/firmware/version")) return;
  int code = http.GET();
  if (code != 200) { http.end(); return; }
  String latest = http.getString();
  latest.trim();
  http.end();
  Serial.printf("[OTA] Ban hien tai %s | Ban tren server %s\n", FIRMWARE_VERSION, latest.c_str());
  if (!isNewerVersion(latest)) return;

  Serial.println("[OTA] Co ban moi, dang tai va cap nhat...");
  audioOutBeep(1600, 150);
  WiFiClient client;
  httpUpdate.setLedPin(-1);
  t_httpUpdate_return ret = httpUpdate.update(client, base + "/firmware.bin");
  if (ret == HTTP_UPDATE_FAILED)
    Serial.printf("[OTA] Cap nhat loi (%d): %s\n",
                  httpUpdate.getLastError(), httpUpdate.getLastErrorString().c_str());
  // Thành công thì robot tự khởi động lại vào bản mới.
  // Nếu bản mới lỗi không chạy được, cắm USB nạp lại bản cũ là cứu được.
}
