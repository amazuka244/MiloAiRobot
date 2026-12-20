#include "config_store.h"
#include <Preferences.h>
#include <WiFi.h>

RobotConfig cfg;

String deviceId() {
  String mac = WiFi.macAddress();          // AA:BB:CC:DD:EE:FF
  mac.replace(":", "");
  mac.toLowerCase();
  return "robot-" + mac.substring(6);      // 6 ký tự cuối
}

void configLoad() {
  Preferences prefs;
  prefs.begin("robotmini", true);
  cfg.ssid  = prefs.getString("ssid", "");
  cfg.pass  = prefs.getString("pass", "");
  cfg.host  = prefs.getString("host", "");
  cfg.port  = prefs.getInt("port", 8766);
  cfg.token = prefs.getString("token", "");
  prefs.end();
}

void configSave() {
  Preferences prefs;
  prefs.begin("robotmini", false);
  prefs.putString("ssid", cfg.ssid);
  prefs.putString("pass", cfg.pass);
  prefs.putString("host", cfg.host);
  prefs.putInt("port", cfg.port);
  prefs.putString("token", cfg.token);
  prefs.end();
}

void otaPendingSet(const String& version) {
  Preferences prefs; prefs.begin("robotmini", false);
  prefs.putString("ota_pending", version); prefs.end();
}
String otaPendingGet() {
  Preferences prefs; prefs.begin("robotmini", true);
  String v = prefs.getString("ota_pending", ""); prefs.end();
  return v;
}
void otaPendingClear() {
  Preferences prefs; prefs.begin("robotmini", false);
  prefs.remove("ota_pending"); prefs.end();
}

int volumeLoad() {
  Preferences prefs; prefs.begin("robotmini", true);
  int v = prefs.getInt("volume", 5); prefs.end();
  return v < 1 ? 1 : (v > 10 ? 10 : v);
}
void volumeSave(int level) {
  Preferences prefs; prefs.begin("robotmini", false);
  prefs.putInt("volume", level); prefs.end();
}

void configWipe() {
  Preferences prefs;
  prefs.begin("robotmini", false);
  prefs.clear();
  prefs.end();
  cfg = RobotConfig();
}
