
#include <Wire.h>
#include <LiquidCrystal_I2C.h>

#define SDA_PIN 32
#define SCL_PIN 13

LiquidCrystal_I2C lcd(0x27, 16, 2);

const int trigPins[3] = {27, 26, 25};
const int echoPins[3] = {34, 35, 33};

const float OCCUPIED_DISTANCE_CM = 15.0;

float distances[3];
bool occupied[3];
bool valid[3];

float readDistance(int trig, int echo) {
  digitalWrite(trig, LOW);
  delayMicroseconds(3);
  digitalWrite(trig, HIGH);
  delayMicroseconds(10);
  digitalWrite(trig, LOW);

  unsigned long duration = pulseIn(echo, HIGH, 30000);

  if (duration == 0) return -1.0;

  return duration * 0.0343 / 2.0;
}

void printPadded(int row, String message) {
  lcd.setCursor(0, row);
  lcd.print(message);
  for (int i = message.length(); i < 16; i++) {
    lcd.print(' ');
  }
}

void setup() {
  Serial.begin(115200);
  Wire.begin(SDA_PIN, SCL_PIN);

  lcd.init();
  lcd.backlight();

  for (int i = 0; i < 3; i++) {
    pinMode(trigPins[i], OUTPUT);
    pinMode(echoPins[i], INPUT);
    digitalWrite(trigPins[i], LOW);
    distances[i] = -1;
    occupied[i] = false;
    valid[i] = false;
  }

  printPadded(0, "Smart Parking");
  printPadded(1, "Starting...");
  delay(1500);
}

void loop() {
  int filled = 0;
  int empty = 0;
  int unknown = 0;

  // Read each sensor separately to reduce interference
  for (int i = 0; i < 3; i++) {
    distances[i] = readDistance(trigPins[i], echoPins[i]);
    valid[i] = distances[i] >= 0;

    if (valid[i]) {
      occupied[i] = distances[i] < OCCUPIED_DISTANCE_CM;

      if (occupied[i]) filled++;
      else empty++;
    } else {
      unknown++;
    }

    delay(70);
  }

  // Keep the physical LCD updated
  printPadded(0, "Smart Parking");
  String line2 = "F:" + String(filled) +
                 " E:" + String(empty) +
                 " U:" + String(unknown);
  printPadded(1, line2);

  // Send one JSON object per line to the laptop
  Serial.print("{\"filled\":");
  Serial.print(filled);
  Serial.print(",\"empty\":");
  Serial.print(empty);
  Serial.print(",\"unknown\":");
  Serial.print(unknown);

  for (int i = 0; i < 3; i++) {
    Serial.print(",\"slot");
    Serial.print(i + 1);
    Serial.print("\":\"");

    if (!valid[i]) {
      Serial.print("UNKNOWN");
    } else if (occupied[i]) {
      Serial.print("OCCUPIED");
    } else {
      Serial.print("EMPTY");
    }

    Serial.print("\",\"distance");
    Serial.print(i + 1);
    Serial.print("\":");

    if (valid[i]) {
      Serial.print(distances[i], 1);
    } else {
      Serial.print("null");
    }
  }

  Serial.println("}");

  delay(800);
}
