#include "button.h"
#include "robot_config.h"
#include <Arduino.h>

void buttonBegin() { pinMode(PIN_TALK_BTN, INPUT_PULLUP); }
bool buttonHeld() { return digitalRead(PIN_TALK_BTN) == LOW; }

bool buttonWipeRequested() {
  if (!buttonHeld()) return false;
  unsigned long start = millis();
  while (buttonHeld() && millis() - start < 3000) delay(10);
  return millis() - start >= 3000;
}
