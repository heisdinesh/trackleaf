// Scan I2C bus (SDA=21, SCL=22) and list devices found
#include <Wire.h>
void setup() {
  Serial.begin(115200); delay(300);
  Wire.begin(21, 22);
}
void loop() {
  int n = 0;
  Serial.print("I2C scan:");
  for (uint8_t a = 1; a < 127; a++) {
    Wire.beginTransmission(a);
    if (Wire.endTransmission() == 0) { Serial.printf(" 0x%02X", a); n++; }
  }
  Serial.printf("  -> %d device(s)\n", n);
  delay(2000);
}
