// Renders the real shelflife-usb OLED pages to images on a computer (no board needed).
//   ./build.sh  ->  out/*.pbm  (render.py turns them into PNGs)
#include "Arduino.h"
#include "Wire.h"
unsigned long host_millis = 1000000;
int host_button = HIGH;
HostSerial Serial;
HostWire Wire;
#include "../../shelflife-usb/shelflife-usb.ino"

static void dump(const char *name) {
  char path[128];
  snprintf(path, sizeof path, "out/%s.pbm", name);
  FILE *f = fopen(path, "w");
  fprintf(f, "P1\n128 64\n");
  for (int y = 0; y < 64; y++) { for (int x = 0; x < 128; x++) fputc(oled.pixel(x, y) ? '1' : '0', f); fputc('\n', f); }
  fclose(f);
  fprintf(stderr, "[%s] days=%.2f ml=%d gas=%d hours=%u\n", name, est.days, est.ml, est.with_gas, est.hours);
}

static void frame(int which, const char *name) {
  host_millis += 1;           // heartbeat dot off (millis/500 even)
  host_millis -= host_millis % 1000;
  oled.clearBuffer();
  if (which == 0) drawSensors(); else if (which == 1) drawShelf(); else drawAdvice();
  if ((millis() / 500) % 2) oled.drawDisc(121, 6, 2, U8G2_DRAW_ALL);
  oled.sendBuffer();
  dump(name);
}

// hours of storage at the given conditions; gas rises from 160 by `gas_rise` over the period
static void feed(int crop, int hours, double t0, double h0, double gas_rise) {
  newBatch(crop, 0);
  for (int i = 0; i < hours; i++) {
    double day = sin(i / 24.0 * 2 * M_PI);
    double p = (double)i / hours;
    tracker.push_hour(t0 + 2.5 * day, h0 - 4 * day, 160 * (1 + gas_rise * p * p));
  }
  est = tracker.estimate();
}

int main() {
  oled.begin();
  temp = 21.7; hum = 48.5; gas = 158;      // averages of data/sensors/readings_2026-11-18.csv

  frame(0, "1_sensors");

  newBatch(4, 0);                          // tomato, just started
  host_millis = hourStart + 17 * 60000UL + 23000;
  frame(1, "2_shelf_collecting");

  feed(4, 10, 21.7, 48.5, 0.02);           // 10 h: physics only
  frame(1, "3_shelf_physics");

  feed(4, 52, 21.7, 48.5, 0.05);           // 52 h in this room: AI + gas
  frame(1, "4_shelf_ai_room");

  feed(4, 52, 32.0, 55.0, 0.6);            // hot shed, gas rising: should say NO
  frame(1, "5_shelf_ai_hot");

  feed(2, 120, 24.0, 65.0, 0.02);          // onion keeps long
  frame(1, "6_shelf_onion");

  btnDown = host_millis - 1800; btnLongDone = false;
  frame(1, "7_shelf_hold_button");
  btnDown = 0;

  adv[0] = "Tomato @ Kolar"; adv[1] = "HOLD 7 days"; adv[2] = "Rs2150->2320 7d";
  frame(2, "8_advice");
}
