// Obstacle-avoiding robot (Arduino UNO + L293D + 2 DC motors)
//
// Pin map
//   Motor A : EN1 = D11 (PWM), IN1 = D8,  IN2 = D7
//   Motor B : EN2 = D3  (PWM), IN3 = D12, IN4 = D4
//   HC-SR04 : Trig = D10, Echo = D9
//   Servo   : signal = D13 (turns the sensor left / right)
//   7-seg   : a-e = A1-A5, f = D5, g = D6, common cathode -> 220R -> GND
//   Pot     : wiper = A0 (sets the motor speed)
//   LED     : D1 -> 220R -> LED -> GND (lights when an obstacle is close)
//   Button  : D2 -> button -> GND (press to start / stop the robot)

#include <Servo.h>

const int ENA = 11, IN1 = 8,  IN2 = 7;
const int ENB = 3,  IN3 = 12, IN4 = 4;
const int TRIG = 10, ECHO = 9;
const int SERVO_PIN = 13;
const int POT = A0;
const int LED = 1;
const int BUTTON = 2;

// segment pins in order a, b, c, d, e, f, g
const int SEG[7] = {A1, A2, A3, A4, A5, 5, 6};

// segment patterns for 0-9 (bit 0 = a ... bit 6 = g)
const byte DIGITS[10] = {
  0b0111111, 0b0000110, 0b1011011, 0b1001111, 0b1100110,
  0b1101101, 0b1111101, 0b0000111, 0b1111111, 0b1101111
};
const byte DASH = 0b1000000;   // only segment g

const int STOP_DISTANCE = 20;  // cm

Servo scanner;
bool running = false;
bool lastButton = HIGH;

void showPattern(byte pattern) {
  for (int i = 0; i < 7; i++) {
    digitalWrite(SEG[i], (pattern >> i) & 1);
  }
}

long readDistance() {
  digitalWrite(TRIG, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG, LOW);
  long duration = pulseIn(ECHO, HIGH, 30000);
  if (duration == 0) return 400;      // nothing in range
  return duration / 58;               // cm
}

void setMotors(int speedA, int speedB) {
  // positive = forward, negative = reverse, 0 = stop
  digitalWrite(IN1, speedA > 0);
  digitalWrite(IN2, speedA < 0);
  digitalWrite(IN3, speedB > 0);
  digitalWrite(IN4, speedB < 0);
  analogWrite(ENA, abs(speedA));
  analogWrite(ENB, abs(speedB));
}

long lookAt(int angle) {
  scanner.write(angle);
  delay(400);
  return readDistance();
}

void checkButton() {
  bool now = digitalRead(BUTTON);
  if (lastButton == HIGH && now == LOW) {
    running = !running;
    delay(50);                          // debounce
  }
  lastButton = now;
}

void setup() {
  pinMode(ENA, OUTPUT); pinMode(IN1, OUTPUT); pinMode(IN2, OUTPUT);
  pinMode(ENB, OUTPUT); pinMode(IN3, OUTPUT); pinMode(IN4, OUTPUT);
  pinMode(TRIG, OUTPUT);
  pinMode(ECHO, INPUT);
  pinMode(LED, OUTPUT);
  pinMode(BUTTON, INPUT_PULLUP);
  for (int i = 0; i < 7; i++) pinMode(SEG[i], OUTPUT);

  scanner.attach(SERVO_PIN);
  scanner.write(90);
  setMotors(0, 0);
  showPattern(DASH);
}

void loop() {
  checkButton();

  if (!running) {
    setMotors(0, 0);
    digitalWrite(LED, LOW);
    showPattern(DASH);
    return;
  }

  // pot sets the cruising speed (100-255 so the motors always turn)
  int speed = map(analogRead(POT), 0, 1023, 100, 255);

  long distance = readDistance();
  showPattern(DIGITS[constrain(distance / 10, 0, 9)]);  // 1 digit = 10 cm

  if (distance > STOP_DISTANCE) {
    digitalWrite(LED, LOW);
    setMotors(speed, speed);            // drive forward
  } else {
    digitalWrite(LED, HIGH);            // obstacle warning
    setMotors(0, 0);
    delay(200);
    setMotors(-speed, -speed);          // back up a little
    delay(400);
    setMotors(0, 0);

    long left  = lookAt(150);
    long right = lookAt(30);
    scanner.write(90);
    delay(300);

    if (left > right) setMotors(-speed, speed);   // spin left
    else              setMotors(speed, -speed);   // spin right
    delay(400);
    setMotors(0, 0);
  }
  delay(60);
}
