// OLED diagnostic: checks I2C presence, alternates SSD1306 / SH1106 drivers
#include <Wire.h>
#include <U8g2lib.h>
U8G2_SSD1306_128X64_NONAME_F_HW_I2C d1(U8G2_R0, U8X8_PIN_NONE, 22, 21);
U8G2_SH1106_128X64_NONAME_F_HW_I2C  d2(U8G2_R0, U8X8_PIN_NONE, 22, 21);

bool present() {
  Wire.beginTransmission(0x3C);
  return Wire.endTransmission() == 0;
}

void show(U8G2 &d, const char *name, int n) {
  d.begin();
  d.setContrast(255);
  d.clearBuffer();
  d.setFont(u8g2_font_ncenB14_tr);
  d.drawStr(4, 20, name);
  d.setFont(u8g2_font_6x12_tr);
  char b[24]; snprintf(b, sizeof b, "test #%d", n);
  d.drawStr(4, 40, b);
  d.drawFrame(0, 0, 128, 64);
  d.sendBuffer();
}

void setup() { Serial.begin(115200); delay(300); Wire.begin(21, 22); Wire.setClock(100000); }

void loop() {
  static int n = 0; n++;
  bool p = present();
  bool useSH = n % 2 == 0;
  Serial.printf("test #%d  oled@0x3C=%s  driver=%s\n", n, p ? "YES" : "NO", useSH ? "SH1106" : "SSD1306");
  if (useSH) show(d2, "SH1106", n); else show(d1, "SSD1306", n);
  delay(5000);
}
