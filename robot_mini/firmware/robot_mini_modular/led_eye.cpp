#include "led_eye.h"
#include "robot_config.h"
#include <Arduino.h>

static LedState state = LED_READY;
static unsigned long lastToggle = 0;
static bool on = false;

void ledEyeSetState(LedState s) {
  state = s;
  if (s == LED_OFF) {
    pinMode(PIN_LED_LEFT, OUTPUT); pinMode(PIN_LED_RIGHT, OUTPUT);
    digitalWrite(PIN_LED_LEFT, LOW); digitalWrite(PIN_LED_RIGHT, LOW); on = false;
  }
}

static void ledBegin() {
  pinMode(PIN_LED_LEFT, OUTPUT);
  pinMode(PIN_LED_RIGHT, OUTPUT);
  digitalWrite(PIN_LED_LEFT, HIGH);
  digitalWrite(PIN_LED_RIGHT, HIGH);
  on = true;
}

static void ledLoop() {
  if (state == LED_OFF) {  // ngu sau: tat mat LED tiet kiem pin
    if (on) { digitalWrite(PIN_LED_LEFT, LOW); digitalWrite(PIN_LED_RIGHT, LOW); on = false; }
    return;
  }
  unsigned long interval = (state == LED_READY) ? 0
                         : (state == LED_LISTENING) ? 150 : 500;
  if (interval == 0) {
    if (!on) { digitalWrite(PIN_LED_LEFT, HIGH); digitalWrite(PIN_LED_RIGHT, HIGH); on = true; }
    return;
  }
  if (millis() - lastToggle >= interval) {
    lastToggle = millis();
    on = !on;
    digitalWrite(PIN_LED_LEFT, on ? HIGH : LOW);
    digitalWrite(PIN_LED_RIGHT, on ? HIGH : LOW);
  }
}

const RobotModule ledEyeModule = {"led_eye", ledBegin, ledLoop};
