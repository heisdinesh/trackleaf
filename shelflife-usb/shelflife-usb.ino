// Storage sensor node + ON-DEVICE shelf life (works with no computer and no internet).
//
// Same as sensors-usb, plus a "SHELF LIFE" OLED page computed on the ESP32 itself:
//   - hourly means of temp / humidity / MQ-135 since harvest are tracked and saved to flash once an
//     hour, so a power cut does not lose the batch (hours while switched off are not counted)
//   - physics estimate from the first hour; the ML model (LightGBM, exported from
//     data/shelflife/model_{gas,nogas}.txt by shelflife/scripts/export_esp32.py) after 24 hours
//   - conditions ahead are assumed to repeat the last 24 hours
//
// OLED pages rotate every 5 s: sensors -> shelf life -> mandi advice.
// BOOT button: short press = next page; hold 3 s = next crop (starts a new batch).
//
// Serial (115200), compatible with forecast/scripts/sensor_bridge.py:
//   out: {"type":"reading",...} every 5 s, {"type":"shelf",...} every hour and on request
//   in:  ADV|<l1>|<l2>|<l3>          advice page text (from the bridge)
//        PING                       -> {"type":"pong"}
//        NEW|<crop>|<hours_ago>     new batch, e.g. NEW|tomato|12 (harvested 12 h before storing;
//                                   those hours are filled with the first hour's readings)
//        SHELF                      -> current estimate as JSON
//        SPEED|<seconds>            demo: one "hour" lasts this many seconds, min 6 (not saved; 3600 = real)
//
// Wiring: MQ-135 AO->D34 (VCC->VIN), DHT11 OUT->D4 (+->3V3), OLED SDA->D21 SCK->D22 (VCC->3V3)
#include <Wire.h>
#include <DHT.h>
#include <U8g2lib.h>
#include <Preferences.h>
#include "shelf_core.h"

const int MQ_PIN = 34, DHT_PIN = 4, BTN_PIN = 0;
const unsigned long READ_MS = 5000, PAGE_MS = 5000, MANUAL_PAGE_MS = 30000, LONG_PRESS_MS = 3000;
const int DEFAULT_CROP = 4;  // tomato (index in SHELF_CROPS)

DHT dht(DHT_PIN, DHT11);
U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE, 22, 21);
Preferences prefs;
shelf::Tracker tracker;
shelf::Result est;

float temp = NAN, hum = NAN;
int gas = 0;
bool dhtOk = false, oledOk = false;
unsigned long lastRead = 0;
String adv[3] = {"Waiting for", "advice from", "computer..."};
String rx;

// hour accumulator
unsigned long hourMs = 3600000UL, hourStart = 0;
double accT = 0, accH = 0, accG = 0;
int accN = 0, accGN = 0;
float lastGoodGas = 0;
int prefillHours = 0;

// pages
int page = 0;
unsigned long pageStart = 0, pageHold = PAGE_MS;
unsigned long btnDown = 0;
bool btnLongDone = false;

bool oledPresent() { Wire.beginTransmission(0x3C); return Wire.endTransmission() == 0; }
void oledInit() { oled.begin(); oled.setBusClock(100000); oled.setContrast(255); }

int readGas() {
  long sum = 0;
  for (int i = 0; i < 20; i++) { sum += analogRead(MQ_PIN); delay(2); }
  return sum / 20;
}

void saveState() { prefs.putBytes("st", &tracker.s, sizeof(tracker.s)); }

void newBatch(int crop, int hoursAgo) {
  tracker.reset(crop);
  prefillHours = constrain(hoursAgo, 0, 24 * 30);
  accT = accH = accG = 0; accN = accGN = 0;
  hourStart = millis();
  est = tracker.estimate();
  saveState();
}

void sendShelf() {
  const char *mode = !est.ready ? "collecting" : est.ml ? (est.with_gas ? "ml_gas" : "ml") : "physics";
  Serial.printf("{\"type\":\"shelf\",\"crop\":\"%s\",\"hours\":%lu,\"mode\":\"%s\",\"remaining_days\":%.1f,"
                "\"physics_days\":%.1f,\"quality_left\":%.2f,\"can_hold_7_days\":%s,\"gas_rise\":%s,"
                "\"next_hour_in_s\":%lu}\n",
                tracker.crop().name, (unsigned long)est.hours, mode, est.days, est.physics_days,
                est.quality_left, (est.ready && est.days >= 7) ? "true" : "false",
                isnan(est.gas_rise) ? "null" : String(est.gas_rise, 3).c_str(),
                (hourMs - min(hourMs, millis() - hourStart)) / 1000);
}

void sendReading() {
  Serial.printf("{\"type\":\"reading\",\"temp\":%s,\"hum\":%s,\"gas\":%d,\"dht_ok\":%s,\"oled_ok\":%s,\"uptime\":%lu}\n",
                isnan(temp) ? "null" : String(temp, 1).c_str(),
                isnan(hum) ? "null" : String(hum, 1).c_str(),
                gas, dhtOk ? "true" : "false", oledOk ? "true" : "false", millis() / 1000);
}

int cropIndex(const String &name) {
  for (int i = 0; i < SHELF_N_CROPS; i++)
    if (name.equalsIgnoreCase(SHELF_CROPS[i].name)) return i;
  return -1;
}

void handleLine(const String &line) {
  if (line.startsWith("ADV|")) {
    int a = 4;
    for (int i = 0; i < 3; i++) {
      int b = line.indexOf('|', a);
      adv[i] = (b < 0) ? line.substring(a) : line.substring(a, b);
      if (b < 0) { for (int j = i + 1; j < 3; j++) adv[j] = ""; break; }
      a = b + 1;
    }
    Serial.println("{\"type\":\"ack\",\"what\":\"advice\"}");
  } else if (line == "PING") {
    Serial.println("{\"type\":\"pong\"}");
  } else if (line.startsWith("NEW|")) {
    int b = line.indexOf('|', 4);
    int c = cropIndex(b < 0 ? line.substring(4) : line.substring(4, b));
    if (c < 0) { Serial.println("{\"type\":\"error\",\"what\":\"unknown crop\"}"); return; }
    newBatch(c, b < 0 ? 0 : line.substring(b + 1).toInt());
    Serial.println("{\"type\":\"ack\",\"what\":\"new_batch\"}");
    sendShelf();
  } else if (line == "SHELF") {
    sendShelf();
  } else if (line.startsWith("SPEED|")) {
    long s = line.substring(6).toInt();
    if (s >= 6) { hourMs = (unsigned long)s * 1000UL; hourStart = millis(); }
    Serial.printf("{\"type\":\"ack\",\"what\":\"speed\",\"seconds_per_hour\":%lu}\n", hourMs / 1000);
  }
}

void addToHour() {
  if (dhtOk) { accT += temp; accH += hum; accN++; }
  if (gas > 10) { accG += gas; accGN++; }          // ~0 means the MQ-135 is unplugged
}

void closeHour() {
  hourStart += hourMs;
  if (millis() - hourStart > hourMs) hourStart = millis();   // don't replay hours after a long stall
  if (accN == 0) return;                                     // no valid DHT reading this hour: skip it
  float t = accT / accN, h = accH / accN;
  float g = accGN ? accG / accGN : lastGoodGas;              // forward-fill gas like the Python side
  if (accGN) lastGoodGas = g;
  accT = accH = accG = 0; accN = accGN = 0;
  for (int i = 0; i <= prefillHours; i++) tracker.push_hour(t, h, g);
  prefillHours = 0;
  est = tracker.estimate();
  saveState();
  sendShelf();
}

void drawTitle(const char *left, const char *right) {
  oled.setFont(u8g2_font_6x12_tr);
  oled.drawBox(0, 0, 128, 12);
  oled.setDrawColor(0);
  oled.drawStr(3, 10, left);
  if (right) oled.drawStr(114 - oled.getStrWidth(right), 10, right);
  oled.setDrawColor(1);
}

void drawSensors() {
  char b[24];
  drawTitle("STORAGE", nullptr);
  oled.setFont(u8g2_font_helvB12_tr);
  if (isnan(temp)) strcpy(b, "--.- C"); else snprintf(b, sizeof b, "%.1f C", temp);
  oled.drawStr(2, 30, b);
  if (isnan(hum)) strcpy(b, "--%"); else snprintf(b, sizeof b, "%.0f%%", hum);
  oled.drawStr(128 - oled.getStrWidth(b) - 2, 30, b);
  oled.setFont(u8g2_font_6x12_tr);
  snprintf(b, sizeof b, "Gas %d", gas);
  oled.drawStr(2, 50, b);
  oled.drawFrame(2, 55, 124, 7);
  oled.drawBox(4, 57, map(constrain(gas, 0, 4095), 0, 4095, 0, 120), 3);
}

void drawShelf() {
  char b[28], crop[12];
  snprintf(crop, sizeof crop, "%s", tracker.crop().name);
  for (char *p = crop; *p; p++) *p = toupper(*p);
  drawTitle("SHELF LIFE", crop);

  if (btnDown && !btnLongDone && millis() - btnDown > 600) {
    oled.setFont(u8g2_font_6x12_tr);
    oled.drawStr(2, 30, "Keep holding to");
    oled.drawStr(2, 44, "change crop...");
    oled.drawFrame(2, 52, 124, 8);
    oled.drawBox(4, 54, map(min(millis() - btnDown, LONG_PRESS_MS), 0, LONG_PRESS_MS, 0, 120), 4);
    return;
  }
  if (!est.ready) {
    unsigned long left = (hourMs - min(hourMs, millis() - hourStart)) / 1000;
    oled.setFont(u8g2_font_6x12_tr);
    oled.drawStr(2, 28, "Collecting data...");
    snprintf(b, sizeof b, "First result %lum%02lus", left / 60, left % 60);
    oled.drawStr(2, 44, b);
    oled.drawStr(2, 60, "Hold BOOT 3s: crop");
    return;
  }
  oled.setFont(u8g2_font_helvB12_tr);
  if (est.days >= 365) strcpy(b, "> 1 year");
  else snprintf(b, sizeof b, "%.1f days", est.days);
  oled.drawStr(2, 30, b);
  oled.setFont(u8g2_font_6x12_tr);
  bool hold = est.days >= 7;
  snprintf(b, sizeof b, "Hold 7 days: %s", hold ? "YES" : "NO");
  if (!hold) { oled.drawBox(0, 34, 128, 13); oled.setDrawColor(0); }
  oled.drawStr(2, 45, b);
  oled.setDrawColor(1);
  if (est.ml)
    snprintf(b, sizeof b, "%s  %luh stored", est.with_gas ? "AI+gas" : "AI", (unsigned long)est.hours);
  else
    snprintf(b, sizeof b, "Physics  AI in %luh", (unsigned long)(shelf::ML_MIN_HOURS - est.hours));
  oled.drawStr(2, 60, b);
}

void drawAdvice() {
  drawTitle("MANDI ADVICE", nullptr);
  oled.drawStr(2, 26, adv[0].c_str());
  oled.setFont(u8g2_font_helvB10_tr);
  oled.drawStr(2, 43, adv[1].c_str());
  oled.setFont(u8g2_font_6x12_tr);
  oled.drawStr(2, 60, adv[2].c_str());
}

void handleButton() {
  bool down = digitalRead(BTN_PIN) == LOW;
  if (down && !btnDown) { btnDown = millis(); btnLongDone = false; }
  if (down && !btnLongDone && millis() - btnDown > 600) { page = 1; pageStart = millis(); pageHold = MANUAL_PAGE_MS; }
  if (down && !btnLongDone && millis() - btnDown >= LONG_PRESS_MS) {
    btnLongDone = true;
    newBatch((tracker.s.crop + 1) % SHELF_N_CROPS, 0);
    sendShelf();
  }
  if (!down && btnDown) {
    if (!btnLongDone && millis() - btnDown < 600) {   // short press: next page
      page = (page + 1) % 3;
    }
    btnDown = 0;
    pageStart = millis();
    pageHold = MANUAL_PAGE_MS;
  }
}

void setup() {
  Serial.begin(115200);
  delay(300);
  analogReadResolution(12);
  analogSetPinAttenuation(MQ_PIN, ADC_11db);
  pinMode(BTN_PIN, INPUT_PULLUP);
  dht.begin();
  Wire.begin(21, 22, 100000);
  oledInit();

  prefs.begin("shelflife", false);
  bool resumed = prefs.getBytesLength("st") == sizeof(tracker.s) &&
                 prefs.getBytes("st", &tracker.s, sizeof(tracker.s)) == sizeof(tracker.s) && tracker.valid();
  if (!resumed) newBatch(DEFAULT_CROP, 0);
  hourStart = millis();
  est = tracker.estimate();
  Serial.printf("{\"type\":\"hello\",\"fw\":\"shelflife-usb/1\",\"resumed\":%s}\n", resumed ? "true" : "false");
  sendShelf();
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { rx.trim(); if (rx.length()) handleLine(rx); rx = ""; }
    else if (rx.length() < 200) rx += c;
  }
  handleButton();

  if (millis() - lastRead >= min(READ_MS, hourMs / 3)) {   // >= 2 s apart (DHT11 limit)
    lastRead = millis();
    gas = readGas();
    float t = dht.readTemperature(), h = dht.readHumidity();
    dhtOk = !isnan(t) && !isnan(h);
    if (dhtOk) { temp = t; hum = h; }
    bool p = oledPresent();
    if (p && !oledOk) oledInit();
    oledOk = p;
    addToHour();
    sendReading();
  }
  if (millis() - hourStart >= hourMs) closeHour();

  if (millis() - pageStart >= pageHold) { page = (page + 1) % 3; pageStart = millis(); pageHold = PAGE_MS; }
  oled.clearBuffer();
  if (page == 0) drawSensors(); else if (page == 1) drawShelf(); else drawAdvice();
  if ((millis() / 500) % 2) oled.drawDisc(121, 6, 2, U8G2_DRAW_ALL);
  oled.sendBuffer();
  delay(50);
}
