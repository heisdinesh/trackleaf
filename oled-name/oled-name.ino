// Animated name on the OLED (SSD1306 128x64, I2C 0x3C, SDA=21 SCL=22)
//  - letters bob in a wave
//  - drifting star field in the background
//  - a shine sweep across the name every few seconds
//  - pulsing rounded border
#include <Wire.h>
#include <U8g2lib.h>
U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE, 22, 21);

const char *NAME = "umesh";

const int NSTARS = 24;
float sx[NSTARS], sy[NSTARS], sv[NSTARS];

void setup() {
  Wire.setClock(400000);
  oled.begin();
  oled.setContrast(255);
  randomSeed(esp_random());
  for (int i = 0; i < NSTARS; i++) {
    sx[i] = random(128); sy[i] = random(64); sv[i] = 0.3 + random(100) / 60.0;
  }
}

void drawStars() {
  for (int i = 0; i < NSTARS; i++) {
    sx[i] -= sv[i];
    if (sx[i] < 0) { sx[i] = 127; sy[i] = random(64); }
    oled.drawPixel((int)sx[i], (int)sy[i]);
    if (sv[i] > 1.5) oled.drawPixel((int)sx[i] + 1, (int)sy[i]);  // fast stars get a tail
  }
}

void drawWavyName(float t) {
  oled.setFont(u8g2_font_logisoso24_tr);
  int total = oled.getStrWidth(NAME);
  int x = (128 - total) / 2;
  for (int i = 0; NAME[i]; i++) {
    char c[2] = {NAME[i], 0};
    int y = 44 + (int)(5 * sinf(t * 4 + i * 0.8f));
    oled.drawStr(x, y, c);
    x += oled.getStrWidth(c);
  }
  // shine: a slanted inverted band sweeping across every ~3 s
  float phase = fmodf(t, 3.0f) / 1.2f;            // 0..1 during sweep, >1 idle
  if (phase <= 1.0f) {
    int bx = (int)(-20 + phase * 168);
    oled.setDrawColor(2);                           // XOR
    for (int k = 0; k < 6; k++) oled.drawLine(bx + k, 12, bx + k - 10, 54);
    oled.setDrawColor(1);
  }
}

void drawBorder(float t) {
  int inset = (int)(2 + 2 * sinf(t * 2));          // breathes in/out
  oled.drawRFrame(inset, inset, 128 - 2 * inset, 64 - 2 * inset, 6);
}

void loop() {
  float t = millis() / 1000.0f;
  oled.clearBuffer();
  drawStars();
  drawWavyName(t);
  drawBorder(t);
  oled.sendBuffer();
  delay(16);   // ~60 fps cap
}
