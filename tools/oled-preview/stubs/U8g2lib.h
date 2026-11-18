// The real U8g2 C library drawing into a RAM buffer (same fonts and pixels as on the device).
#pragma once
#include "Arduino.h"
extern "C" {
#include "u8g2.h"
}
#define U8X8_PIN_NONE 255
class U8G2_SSD1306_128X64_NONAME_F_HW_I2C {
 public:
  u8g2_t u;
  static uint8_t cb(u8x8_t *, uint8_t, uint8_t, void *) { return 1; }
  U8G2_SSD1306_128X64_NONAME_F_HW_I2C(const u8g2_cb_t *r, uint8_t, uint8_t, uint8_t) {
    u8g2_Setup_ssd1306_128x64_noname_f(&u, r, cb, cb);
  }
  void begin() { u8g2_InitDisplay(&u); }
  void setBusClock(long) {}
  void setContrast(int) {}
  void clearBuffer() { u8g2_ClearBuffer(&u); }
  void sendBuffer() {}
  void setFont(const uint8_t *f) { u8g2_SetFont(&u, f); }
  void setDrawColor(int c) { u8g2_SetDrawColor(&u, c); }
  int drawStr(int x, int y, const char *s) { return u8g2_DrawStr(&u, x, y, s); }
  int getStrWidth(const char *s) { return u8g2_GetStrWidth(&u, s); }
  void drawBox(int x, int y, int w, int h) { u8g2_DrawBox(&u, x, y, w, h); }
  void drawFrame(int x, int y, int w, int h) { u8g2_DrawFrame(&u, x, y, w, h); }
  void drawDisc(int x, int y, int r, int opt = U8G2_DRAW_ALL) { u8g2_DrawDisc(&u, x, y, r, opt); }
  bool pixel(int x, int y) { uint8_t *b = u8g2_GetBufferPtr(&u); return b[(y / 8) * 128 + x] >> (y % 8) & 1; }
};
