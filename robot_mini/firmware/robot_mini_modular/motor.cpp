#include "motor.h"
#include "robot_config.h"
#include <Arduino.h>

static void driveOne(int pinFwd, int pinRev, int speed) {
  speed = constrain(speed, -255, 255);
  if (speed >= 0) { analogWrite(pinFwd, speed); analogWrite(pinRev, 0); }
  else            { analogWrite(pinFwd, 0);     analogWrite(pinRev, -speed); }
}

void motorDrive(int leftSpeed, int rightSpeed) {
  driveOne(PIN_MOTOR_AIN1, PIN_MOTOR_AIN2, leftSpeed);
  driveOne(PIN_MOTOR_BIN1, PIN_MOTOR_BIN2, rightSpeed);
}

void motorStop() { motorDrive(0, 0); }

static void motorBegin() {
  pinMode(PIN_MOTOR_AIN1, OUTPUT);
  pinMode(PIN_MOTOR_AIN2, OUTPUT);
  pinMode(PIN_MOTOR_BIN1, OUTPUT);
  pinMode(PIN_MOTOR_BIN2, OUTPUT);
  motorStop();
}

static void motorLoop() {}   // sau này: tự dừng khi quá lâu không có lệnh

const RobotModule motorModule = {"motor", motorBegin, motorLoop};
