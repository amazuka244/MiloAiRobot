#include "ota_update.h"
#include "robot_config.h"
#include "config_store.h"
#include "audio_out.h"
#include "talk_client.h"
#include <ArduinoOTA.h>
#include <HTTPClient.h>
#include <Update.h>
#include <WiFiClientSecure.h>
#include <esp_ota_ops.h>
#include <Preferences.h>
#include <mbedtls/sha256.h>

// ============================================================
// OTA AN TOÀN (rà soát 18/12/2026):
// 1. Hỏi server /firmware/manifest: {version, sha256, size}.
// 2. Chỉ cập nhật khi version MỚI HƠN bản đang chạy.
// 3. Tải .bin theo luồng: ghi từng chunk vào phân vùng OTA trống
//    đồng thời tính SHA-256 tăng dần (không cần PSRAM). Cuối luồng
//    hash KHỚP manifest mới kết thúc OTA; sai hash -> HỦY (abort),
//    phân vùng boot vẫn là bản cũ.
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

// Chong vong lap OTA rollback (2.8.7): chi DEM rollback khi ban moi
// boot khong toi duoc moc san sang. Luc tai xong chi ghi "dang cho
// kiem chung" (pending), chua dem. Boot lai van ban cu + pending =
// bang chung rollback that -> moi dem 1 lan. Ban moi boot toi moc
// san sang (otaMarkReady) thi xoa dem + pending. Truoc day dem ngay
// luc tai nen 2 lan tai la chan luon, ke ca ban tot (2.8.6 bi chan
// tren bo that du chua biet loi o dau).
static void otaGuardRecordPending(const String& latest) {
  Preferences prefs;
  prefs.begin("ota_guard", false);
  if (prefs.getString("ver", "") != latest) {
    prefs.putString("ver", latest);
    prefs.putInt("tries", 0);
  }
  prefs.putString("pending", latest);
  prefs.end();
  Serial.printf("[OTA] Da ghi cho kiem chung ban %s (chua dem rollback)\n",
                latest.c_str());
}

// Goi o dau otaCheckUpdate: neu dang cho kiem chung mot ban moi hon
// ma boot nay van ban cu, ban moi da rollback khong toi moc san sang.
static void otaGuardCountRollbackIfAny(const String& latest) {
  Preferences prefs;
  prefs.begin("ota_guard", false);
  if (prefs.getString("pending", "") == latest &&
      String(FIRMWARE_VERSION) != latest) {
    int tries = prefs.getInt("tries", 0) + 1;
    prefs.putInt("tries", tries);
    prefs.remove("pending");
    Serial.printf("[OTA] Ban %s rollback khong toi moc san sang: lan %d\n",
                  latest.c_str(), tries);
  }
  prefs.end();
}

static bool otaGuardBlocked(const String& latest) {
  Preferences prefs;
  prefs.begin("ota_guard", true);
  bool blocked = prefs.getString("ver", "") == latest &&
                 prefs.getInt("tries", 0) >= 2;
  prefs.end();
  return blocked;
}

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

// Moc san sang: ban dang chay boot tot -> xoa dem + pending, xac
// nhan hop le huy rollback cua bootloader.
void otaMarkReady() {
  Preferences prefs;
  prefs.begin("ota_guard", false);
  prefs.remove("ver");
  prefs.remove("tries");
  prefs.remove("pending");
  prefs.end();
  otaMarkValidIfPending();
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
  otaGuardCountRollbackIfAny(latest);
  if (otaGuardBlocked(latest)) {
    Serial.printf("[OTA] Ban %s da rollback 2 lan - DUNG tai lai, "
                  "cho ban khac tren server\n", latest.c_str());
    return;
  }
  if (expectSha.length() != 64 || expectSize <= 0 || expectSize > 3 * 1024 * 1024) {
    Serial.println("[OTA] Manifest thieu/sai sha256 hoac size - TU CHOI cap nhat");
    return;
  }

  Serial.println("[OTA] Co ban moi, dang tai theo luong + kiem tra hash...");
  // Bao giong noi truoc khi cap nhat; server khong cap duoc tieng thi bip.
  if (serverWavFetchAndPlay("/ota/announce?phase=before") != 1)
    audioOutBeep(1600, 150);
  http.setTimeout(60000);
  if (!httpBeginServer(http, secureClient, plainClient, base + "/firmware.bin")) return;
  code = http.GET();
  if (code != 200) {
    Serial.printf("[OTA] Tai firmware.bin loi HTTP %d\n", code);
    http.end();
    return;
  }
  if (!Update.begin(expectSize)) {
    Serial.printf("[OTA] Update.begin loi: %s\n", Update.errorString());
    http.end();
    return;
  }
  mbedtls_sha256_context shaCtx;
  mbedtls_sha256_init(&shaCtx);
  mbedtls_sha256_starts(&shaCtx, 0);
  WiFiClient* stream = http.getStreamPtr();
  static uint8_t chunk[4096];  // buffer nho co dinh, khong can PSRAM
  size_t got = 0;
  bool writeOk = true;
  unsigned long lastData = millis();
  while (got < (size_t)expectSize && millis() - lastData < 15000) {
    int avail = stream->available();
    if (avail <= 0) { delay(5); continue; }
    int want = min(avail, (int)sizeof(chunk));
    want = min(want, (int)(expectSize - got));
    int r = stream->read(chunk, want);
    if (r > 0) {
      mbedtls_sha256_update(&shaCtx, chunk, r);
      if (Update.write(chunk, r) != (size_t)r) { writeOk = false; break; }
      got += r;
      lastData = millis();
    }
  }
  http.end();
  uint8_t digest[32];
  mbedtls_sha256_finish(&shaCtx, digest);
  mbedtls_sha256_free(&shaCtx);
  if (!writeOk || got != (size_t)expectSize) {
    Serial.printf("[OTA] Tai/ghi thieu du lieu (%u/%ld byte) - HUY, giu ban cu\n",
                  (unsigned)got, expectSize);
    Update.abort();
    audioOutBeep(300, 300);
    return;
  }
  char hex[65];
  for (int i = 0; i < 32; i++) sprintf(hex + i * 2, "%02x", digest[i]);
  if (expectSha != hex) {
    Serial.println("[OTA] SHA-256 KHONG KHOP manifest - HUY cap nhat, giu ban cu");
    Serial.printf("[OTA]   manifest: %s\n[OTA]   thuc te : %s\n",
                  expectSha.c_str(), hex);
    Update.abort();
    audioOutBeep(300, 300);
    return;
  }
  Serial.println("[OTA] SHA-256 khop, ket thuc OTA...");
  if (!Update.end(true)) {
    Serial.printf("[OTA] Update.end loi: %s - ban cu van nguyen\n",
                  Update.errorString());
    Update.abort();
    return;
  }
  const esp_partition_t* boot = esp_ota_get_boot_partition();
  Serial.printf("[OTA] Phan vung boot ke tiep: %s\n",
                boot ? boot->label : "(khong doc duoc)");
  Serial.println("[OTA] Cap nhat xong, khoi dong lai vao ban moi");
  otaGuardRecordPending(latest);
  otaPendingSet(latest);  // reboot xong doc to tinh nang moi mot lan
  delay(500);
  ESP.restart();
}

void otaAnnounceAfterIfPending() {
  String pending = otaPendingGet();
  if (pending.length() == 0) return;
  if (pending != FIRMWARE_VERSION) { otaPendingClear(); return; }
  Serial.println("[OTA] Doc thong bao cap nhat xong + tinh nang moi");
  if (serverWavFetchAndPlay("/ota/announce?phase=after") == 1)
    otaPendingClear();   // chi xoa khi da doc thanh cong, khong lap lai
  else
    audioOutBeep(1600, 200);  // server chua cap duoc tieng: lan sau thu lai
}
