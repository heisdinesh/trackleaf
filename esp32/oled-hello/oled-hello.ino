// OLED test: SSD1306 128x64, I2C 0x3C, SDA=21 SCL=22
#include <Wire.h>
#include <U8g2lib.h>
U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE, 22, 21);

void setup() {
  Serial.begin(115200);
  oled.begin();
  Serial.println("OLED started");
}

void loop() {
  oled.clearBuffer();
  oled.setFont(u8g2_font_ncenB14_tr);
  oled.drawStr(0, 18, "Hello Dinesh!");
  oled.setFont(u8g2_font_6x12_tr);
  oled.drawStr(0, 36, "ESP32 + OLED working");
  char buf[32];
  snprintf(buf, sizeof(buf), "Uptime: %lus", millis() / 1000);
  oled.drawStr(0, 52, buf);
  oled.drawFrame(0, 56, 128, 8);
  oled.drawBox(2, 58, (millis() / 100) % 124, 4);   // moving bar
  oled.sendBuffer();
  delay(100);
}
