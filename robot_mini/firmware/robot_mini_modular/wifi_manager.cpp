#include "wifi_manager.h"
#include "config_store.h"
#include <WiFi.h>

bool wifiConnect() {
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);  // mat mang tu noi lai (2.9.0)
  WiFi.begin(cfg.ssid.c_str(), cfg.pass.c_str());
  Serial.printf("[WIFI] Dang ket noi %s", cfg.ssid.c_str());
  unsigned long start = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - start < 20000) {
    delay(500);
    Serial.print(".");
  }
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("\n[WIFI] Khong ket noi duoc sau 20 giay");
    return false;
  }
  Serial.printf("\n[WIFI] OK! IP robot: %s\n", WiFi.localIP().toString().c_str());
  return true;
}
