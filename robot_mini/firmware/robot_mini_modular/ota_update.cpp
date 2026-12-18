#include "ota_update.h"
#include "robot_config.h"
#include "config_store.h"
#include "audio_out.h"
#include <ArduinoOTA.h>
#include <HTTPClient.h>
#include <Update.h>
#include <WiFiClientSecure.h>
#include <esp_ota_ops.h>
#include <mbedtls/sha256.h>

// ============================================================
// OTA AN TOÀN (rà soát 18/12/2026):
// 1. Hỏi server /firmware/manifest: {version, sha256, size}.
// 2. Chỉ cập nhật khi version MỚI HƠN bản đang chạy.
// 3. Tải .bin vào PSRAM, tự tính SHA-256, KHỚP với manifest mới
//    ghi vào phân vùng OTA trống. Sai hash -> TỪ CHỐI, giữ bản cũ,
//    không ghi gì vào flash.
// 4. Ghi xong đặt phân vùng mới làm boot, khởi động lại.
// 5. Bản mới khởi động ổn định (Wi-Fi nối được, sẵn sàng nói) thì
//    robot_core gọi otaMarkValidIfPending() xác nhận "chạy tốt".
//
// ROLLBACK: ESP32 có 2 phân vùng app OTA (ota_0/ota_1). Bootloader
// ghi bản mới vào phân vùng trống, bản cũ vẫn nguyên. Nếu bản mới
// không khởi động được / không tự xác nhận, bootloader CÓ THỂ quay
// về bản cũ — nhưng chỉ khi firmware được biên dịch với
// CONFIG_BOOTLOADER_APP_ROLLBACK_ENABLE. Bản Arduino core đóng gói
// sẵn có thể chưa bật cờ này; khi đó cứu hộ bằng cắm USB nạp lại.
// Muốn rollback chắc chắn khi bán: biên dịch bằng ESP-IDF/PlatformIO
// với sdkconfig bật rollback + secure boot ký số (khóa riêng của
// chủ sản phẩm, chưa bật — xem KIEN_TRUC_MODULE.md).
// Hash chống tải hỏng/nhầm file; chống kẻ xấu thay file trên server
// cần HTTPS (FEATURE_HTTPS) + ký số, hash một mình chưa đủ.
// ============================================================

void otaBegin() {
  ArduinoOTA.setHostname("robot-mini");
  ArduinoOTA.onStart([]() { Serial.println("[OTA] Dang nhan firmware moi qua Wi-Fi..."); });
  ArduinoOTA.onEnd([]()   { Serial.println("[OTA] Xong, khoi dong lai"); });
  ArduinoOTA.onError([](ota_error_t e) { Serial.printf("[OTA] Loi %u\n", e); });
  ArduinoOTA.begin();
}

void otaLoop() { ArduinoOTA.handle(); }

void otaMarkValidIfPending() {
  const esp_partition_t* running = esp_ota_get_running_partition();
  if (!running) return;
  esp_ota_img_states_t state;
  if (esp_ota_get_state_partition(running, &state) == ESP_OK &&
      state == ESP_OTA_IMG_PENDING_VERIFY) {
    if (esp_ota_mark_app_valid_cancel_rollback() == ESP_OK)
      Serial.println("[OTA] Ban moi chay on dinh, da xac nhan hop le (huy rollback)");
    else
      Serial.println("[OTA] Khong xac nhan duoc ban moi");
  }
}

static bool isNewerVersion(const String& latest) {
  int cur[3] = {0, 0, 0}, srv[3] = {0, 0, 0};
  sscanf(FIRMWARE_VERSION, "%d.%d.%d", &cur[0], &cur[1], &cur[2]);
  if (sscanf(latest.c_str(), "%d.%d.%d", &srv[0], &srv[1], &srv[2]) < 1) return false;
  for (int i = 0; i < 3; i++) {
    if (srv[i] != cur[i]) return srv[i] > cur[i];
  }
  return false;
}

static String serverBase() {
#if FEATURE_HTTPS
  return String("https://") + cfg.host + ":" + cfg.port;
#else
  return String("http://") + cfg.host + ":" + cfg.port;
#endif
}

// Mở HTTP(S) tới server. secureClient/plainClient sống ở phía gọi.
static bool httpBeginServer(HTTPClient& http, WiFiClientSecure& secureClient,
                            WiFiClient& plainClient, const String& url) {
#if FEATURE_HTTPS
  if (strlen(SERVER_ROOT_CA) > 0) secureClient.setCACert(SERVER_ROOT_CA);
  else {
    secureClient.setInsecure();
    Serial.println("[CANH BAO] HTTPS chua co root CA - bo kiem chung chi, chi de test");
  }
  return http.begin(secureClient, url);
#else
  (void)secureClient;
  return http.begin(plainClient, url);
#endif
}

// Lấy giá trị chuỗi "key":"value" từ JSON phẳng của manifest (không cần thư viện).
static String jsonString(const String& json, const char* key) {
  String pat = String("\"") + key + "\"";
  int i = json.indexOf(pat);
  if (i < 0) return "";
  i = json.indexOf(':', i + pat.length());
  if (i < 0) return "";
  int a = json.indexOf('"', i);
  int b = (a < 0) ? -1 : json.indexOf('"', a + 1);
  if (a < 0 || b < 0) return "";
  return json.substring(a + 1, b);
}

static long jsonLong(const String& json, const char* key) {
  String pat = String("\"") + key + "\"";
  int i = json.indexOf(pat);
  if (i < 0) return -1;
  i = json.indexOf(':', i + pat.length());
  if (i < 0) return -1;
  return json.substring(i + 1).toInt();
}

static String sha256Hex(const uint8_t* data, size_t len) {
  uint8_t digest[32];
  mbedtls_sha256_context ctx;
  mbedtls_sha256_init(&ctx);
  mbedtls_sha256_starts(&ctx, 0);
  mbedtls_sha256_update(&ctx, data, len);
  mbedtls_sha256_finish(&ctx, digest);
  mbedtls_sha256_free(&ctx);
  char hex[65];
  for (int i = 0; i < 32; i++) sprintf(hex + i * 2, "%02x", digest[i]);
  return String(hex);
}

void otaCheckUpdate() {
  String base = serverBase();
  WiFiClientSecure secureClient;
  WiFiClient plainClient;
  HTTPClient http;
  http.setTimeout(10000);
  if (!httpBeginServer(http, secureClient, plainClient, base + "/firmware/manifest")) return;
  int code = http.GET();
  if (code != 200) {
    Serial.printf("[OTA] Server khong co manifest (HTTP %d), bo qua cap nhat\n", code);
    http.end();
    return;
  }
  String manifest = http.getString();
  http.end();
  String latest = jsonString(manifest, "version");
  String expectSha = jsonString(manifest, "sha256");
  long expectSize = jsonLong(manifest, "size");
  expectSha.toLowerCase();
  Serial.printf("[OTA] Ban hien tai %s | Ban tren server %s\n",
                FIRMWARE_VERSION, latest.c_str());
  if (!isNewerVersion(latest)) return;
  if (expectSha.length() != 64 || expectSize <= 0 || expectSize > 3 * 1024 * 1024) {
    Serial.println("[OTA] Manifest thieu/sai sha256 hoac size - TU CHOI cap nhat");
    return;
  }

  Serial.println("[OTA] Co ban moi, dang tai vao PSRAM de kiem tra hash...");
  audioOutBeep(1600, 150);
  uint8_t* buf = (uint8_t*)ps_malloc(expectSize);
  if (!buf) {
    Serial.println("[OTA] Khong cap duoc PSRAM cho firmware - bo qua");
    return;
  }
  http.setTimeout(60000);
  if (!httpBeginServer(http, secureClient, plainClient, base + "/firmware.bin")) {
    free(buf);
    return;
  }
  code = http.GET();
  if (code != 200) {
    Serial.printf("[OTA] Tai firmware.bin loi HTTP %d\n", code);
    http.end();
    free(buf);
    return;
  }
  WiFiClient* stream = http.getStreamPtr();
  size_t got = 0;
  unsigned long lastData = millis();
  while (got < (size_t)expectSize && millis() - lastData < 15000) {
    int avail = stream->available();
    if (avail <= 0) { delay(5); continue; }
    int r = stream->read(buf + got, min(avail, (int)(expectSize - got)));
    if (r > 0) { got += r; lastData = millis(); }
  }
  http.end();
  if (got != (size_t)expectSize) {
    Serial.printf("[OTA] Tai thieu du lieu (%u/%ld byte) - TU CHOI, giu ban cu\n",
                  (unsigned)got, expectSize);
    free(buf);
    return;
  }
  String actualSha = sha256Hex(buf, got);
  if (actualSha != expectSha) {
    Serial.println("[OTA] SHA-256 KHONG KHOP manifest - TU CHOI cap nhat, giu ban cu");
    Serial.printf("[OTA]   manifest: %s\n[OTA]   thuc te : %s\n",
                  expectSha.c_str(), actualSha.c_str());
    free(buf);
    audioOutBeep(300, 300);
    return;
  }
  Serial.println("[OTA] SHA-256 khop, ghi vao phan vung OTA...");
  if (!Update.begin(got)) {
    Serial.printf("[OTA] Update.begin loi: %s\n", Update.errorString());
    free(buf);
    return;
  }
  if (Update.write(buf, got) != got || !Update.end(true)) {
    Serial.printf("[OTA] Ghi firmware loi: %s - ban cu van nguyen\n",
                  Update.errorString());
    Update.abort();
    free(buf);
    return;
  }
  free(buf);
  Serial.println("[OTA] Cap nhat xong, khoi dong lai vao ban moi");
  delay(500);
  ESP.restart();
}
