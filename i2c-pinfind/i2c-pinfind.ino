// Try many SDA/SCL pin pairs looking for an OLED at 0x3C / 0x3D
#include <Wire.h>
const int P[] = {4,5,13,14,15,16,17,18,19,21,22,23,25,26,27,32,33};
const int N = sizeof(P)/sizeof(P[0]);
void setup() {
  Serial.begin(115200); delay(500);
  Serial.println("PINFIND start");
  int found = 0;
  for (int i = 0; i < N; i++) for (int j = 0; j < N; j++) {
    if (i == j) continue;
    Wire.begin(P[i], P[j], 100000);
    Wire.setTimeOut(20);
    for (uint8_t a : {0x3C, 0x3D}) {
      Wire.beginTransmission(a);
      if (Wire.endTransmission() == 0) { Serial.printf("FOUND 0x%02X  SDA=GPIO%d SCL=GPIO%d\n", a, P[i], P[j]); found++; }
    }
    Wire.end();
  }
  Serial.printf("PINFIND done, %d hit(s)\n", found);
}
void loop() {}
