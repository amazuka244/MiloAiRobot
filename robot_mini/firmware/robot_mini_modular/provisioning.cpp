#include "provisioning.h"
#include "config_store.h"
#include "audio_out.h"
#include <WiFi.h>
#include <WebServer.h>

static WebServer setupServer(80);

static String setupPage() {
  String html = "<!DOCTYPE html><html lang='vi'><head><meta charset='utf-8'>"
    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
    "<title>Cai dat Robot mini</title><style>"
    "body{font-family:sans-serif;margin:24px;max-width:480px}"
    "label{display:block;margin:14px 0 4px;font-weight:bold}"
    "input{width:100%;padding:10px;font-size:16px;box-sizing:border-box}"
    "button{margin-top:20px;width:100%;padding:14px;font-size:18px;background:#1a73e8;color:#fff;border:0;border-radius:8px}"
    ".id{background:#eef;padding:10px;border-radius:8px}</style></head><body>"
    "<h2>Cài đặt Robot mini</h2>"
    "<p class='id'>Mã robot của bạn: <b>" + deviceId() + "</b></p>"
    "<form method='POST' action='/save'>"
    "<label>Tên Wi-Fi nhà (2.4GHz)</label><input name='ssid' required value='" + cfg.ssid + "'>"
    "<label>Mật khẩu Wi-Fi</label><input name='pass' type='password' value='" + cfg.pass + "'>"
    "<label>Địa chỉ server (IP hoặc tên miền)</label><input name='host' required value='" + cfg.host + "'>"
    "<label>Cổng server</label><input name='port' type='number' value='" + String(cfg.port) + "'>"
    "<label>Token robot (do người bán cấp)</label><input name='token' required value='" + cfg.token + "'>"
    "<button type='submit'>Lưu và khởi động lại</button></form></body></html>";
  return html;
}

void provisioningRun() {
  Serial.println("[CAI DAT] Phat diem truy cap RobotMini-Setup");
  Serial.println("[CAI DAT] Khach noi vao Wi-Fi nay, mo trinh duyet vao 192.168.4.1");
  WiFi.mode(WIFI_AP);
  WiFi.softAP("RobotMini-Setup");
  setupServer.on("/", []() { setupServer.send(200, "text/html; charset=utf-8", setupPage()); });
  setupServer.on("/save", HTTP_POST, []() {
    cfg.ssid  = setupServer.arg("ssid");
    cfg.pass  = setupServer.arg("pass");
    cfg.host  = setupServer.arg("host");
    cfg.port  = setupServer.arg("port").toInt();
    if (cfg.port <= 0) cfg.port = 8766;
    cfg.token = setupServer.arg("token");
    configSave();
    setupServer.send(200, "text/html; charset=utf-8",
      "<meta charset='utf-8'><h2>Đã lưu! Robot đang khởi động lại...</h2>");
    Serial.println("[CAI DAT] Da luu cau hinh, khoi dong lai");
    delay(1000);
    ESP.restart();
  });
  setupServer.begin();
  audioOutBeep(880, 200); delay(150); audioOutBeep(880, 200);  // bíp đôi = chờ cài đặt
  while (true) {
    setupServer.handleClient();
    delay(5);
  }
}
