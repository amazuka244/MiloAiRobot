#include "deep_sleep.h"
#include "robot_config.h"
#include "button.h"
#include "led_eye.h"
#include <WiFi.h>
#include <esp_sleep.h>
#include <driver/rtc_io.h>

bool deepSleepWokeByButton() {
  return esp_sleep_get_wakeup_cause() == ESP_SLEEP_WAKEUP_EXT0;
}

void deepSleepEnter() {
  Serial.println("[NGU SAU] Tat Wi-Fi/micro, vao deep sleep - bam BOOT moi day, goi ten khong day duoc");
  ledEyeSetState(LED_OFF);
  // Cho tha nut BOOT + muc GPIO0 cao on dinh 300ms. Con giu nut
  // (GPIO0=LOW) thi ext0 danh thuc ngay khi vua ngu.
  unsigned long start = millis();
  unsigned long highSince = 0;
  while (millis() - start < 10000) {
    if (buttonHeld()) highSince = 0;
    else {
      if (!highSince) highSince = millis();
      if (millis() - highSince >= 300) break;
    }
    delay(10);
  }
  Serial.printf("[NGU SAU] GPIO0=%d truoc khi ngu\n", digitalRead(PIN_TALK_BTN));
  WiFi.disconnect(true);
  WiFi.mode(WIFI_OFF);
  btStop();
  // 2.9.7 GOC LOI: ext0 khong tu bat pull-up RTC. GPIO0 troi
  // trong deep sleep doc thanh LOW -> ngu xong day ngay, boot
  // lai nghe + gui chunk 8s lien tuc (log 20/12). Bat pull-up
  // RTC + tat pull-down de chan giu muc cao khi khong bam.
  rtc_gpio_init((gpio_num_t)PIN_TALK_BTN);
  rtc_gpio_set_direction((gpio_num_t)PIN_TALK_BTN, RTC_GPIO_MODE_INPUT_ONLY);
  rtc_gpio_pulldown_dis((gpio_num_t)PIN_TALK_BTN);
  rtc_gpio_pullup_en((gpio_num_t)PIN_TALK_BTN);
  esp_sleep_enable_ext0_wakeup((gpio_num_t)PIN_TALK_BTN, 0);
  Serial.flush();
  esp_deep_sleep_start();  // khong tra ve; day = boot lai tu dau
}
