// Arduino UNO + L293D + 2 DC motors (L293D motor shield pins)
// Motor A: EN1 (L293D pin 1) = D11, IN1 (pin 2)  = D8,  IN2 (pin 7)  = D7
// Motor B: EN2 (L293D pin 9) = D3,  IN3 (pin 10) = D12, IN4 (pin 15) = D4
// Speed pins D11 and D3 follow the L293D motor driver shield (M1 = D11, M2 = D3)
// L293D pin 16 (VCC1) = Arduino 5V, pin 8 (VCC2) = 6V battery (4 x AA)

const int ENA = 11;
const int IN1 = 8;
const int IN2 = 7;
const int ENB = 3;
const int IN3 = 12;
const int IN4 = 4;

void setup() {
  pinMode(ENA, OUTPUT);
  pinMode(IN1, OUTPUT);
  pinMode(IN2, OUTPUT);
  pinMode(ENB, OUTPUT);
  pinMode(IN3, OUTPUT);
  pinMode(IN4, OUTPUT);
}

void motorA(int speed, bool forward) {
  digitalWrite(IN1, forward ? HIGH : LOW);
  digitalWrite(IN2, forward ? LOW : HIGH);
  analogWrite(ENA, speed);
}

void motorB(int speed, bool forward) {
  digitalWrite(IN3, forward ? HIGH : LOW);
  digitalWrite(IN4, forward ? LOW : HIGH);
  analogWrite(ENB, speed);
}

void stopMotors() {
  analogWrite(ENA, 0);
  analogWrite(ENB, 0);
}

void loop() {
  // Both motors forward, full speed
  motorA(255, true);
  motorB(255, true);
  delay(2000);

  stopMotors();
  delay(1000);

  // Both motors reverse, half speed
  motorA(128, false);
  motorB(128, false);
  delay(2000);

  stopMotors();
  delay(1000);
}
