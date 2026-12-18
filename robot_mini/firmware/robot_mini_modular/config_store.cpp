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

void configWipe() {
  Preferences prefs;
  prefs.begin("robotmini", false);
  prefs.clear();
  prefs.end();
  cfg = RobotConfig();
}
