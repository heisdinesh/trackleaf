// Storage sensor node over USB serial (no Wi-Fi needed).
//
//  Sends one JSON line every 5 s to the computer:
//    {"type":"reading","temp":28.1,"hum":42.0,"gas":345,"dht_ok":true,"oled_ok":true,"uptime":123}
//  Accepts lines from the computer (forecast/scripts/sensor_bridge.py):
//    ADV|<line1>|<line2>|<line3>    -> shown on the OLED "advice" page
//    PING                           -> replies {"type":"pong"}
//  OLED alternates between the sensor page and the advice page every 5 s.
//
//  Wiring: MQ-135 AO->D34 (VCC->VIN), DHT11 OUT->D4 (+->3V3), OLED SDA->D21 SCK->D22 (VCC->3V3)
#include <Wire.h>
#include <DHT.h>
#include <U8g2lib.h>

const int MQ_PIN = 34, DHT_PIN = 4;
const unsigned long READ_MS = 5000, PAGE_MS = 5000;

DHT dht(DHT_PIN, DHT11);
U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE, 22, 21);

float temp = NAN, hum = NAN;
int gas = 0;
bool dhtOk = false, oledOk = false;
unsigned long lastRead = 0;
String adv[3] = {"Waiting for", "advice from", "computer..."};
String rx;

bool oledPresent() { Wire.beginTransmission(0x3C); return Wire.endTransmission() == 0; }
void oledInit() { oled.begin(); oled.setBusClock(100000); oled.setContrast(255); }

int readGas() {
  long sum = 0;
  for (int i = 0; i < 20; i++) { sum += analogRead(MQ_PIN); delay(2); }
  return sum / 20;
}

void sendReading() {
  Serial.printf("{\"type\":\"reading\",\"temp\":%s,\"hum\":%s,\"gas\":%d,\"dht_ok\":%s,\"oled_ok\":%s,\"uptime\":%lu}\n",
                isnan(temp) ? "null" : String(temp, 1).c_str(),
                isnan(hum) ? "null" : String(hum, 1).c_str(),
                gas, dhtOk ? "true" : "false", oledOk ? "true" : "false", millis() / 1000);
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
  }
}

void drawSensors() {
  char b[24];
  oled.setFont(u8g2_font_6x12_tr);
  oled.drawBox(0, 0, 128, 12);
  oled.setDrawColor(0); oled.drawStr(3, 10, "STORAGE"); oled.setDrawColor(1);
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

void drawAdvice() {
  oled.setFont(u8g2_font_6x12_tr);
  oled.drawBox(0, 0, 128, 12);
  oled.setDrawColor(0); oled.drawStr(3, 10, "MANDI ADVICE"); oled.setDrawColor(1);
  oled.drawStr(2, 26, adv[0].c_str());
  oled.setFont(u8g2_font_helvB10_tr);
  oled.drawStr(2, 43, adv[1].c_str());
  oled.setFont(u8g2_font_6x12_tr);
  oled.drawStr(2, 60, adv[2].c_str());
}

void setup() {
  Serial.begin(115200);
  delay(300);
  analogReadResolution(12);
  analogSetPinAttenuation(MQ_PIN, ADC_11db);
  dht.begin();
  Wire.begin(21, 22, 100000);
  oledInit();
  Serial.println("{\"type\":\"hello\",\"fw\":\"sensors-usb/1\"}");
}

void loop() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { rx.trim(); if (rx.length()) handleLine(rx); rx = ""; }
    else if (rx.length() < 200) rx += c;
  }

  if (millis() - lastRead >= READ_MS) {
    lastRead = millis();
    gas = readGas();
    float t = dht.readTemperature(), h = dht.readHumidity();
    dhtOk = !isnan(t) && !isnan(h);
    if (dhtOk) { temp = t; hum = h; }
    bool p = oledPresent();
    if (p && !oledOk) oledInit();
    oledOk = p;
    sendReading();
  }

  oled.clearBuffer();
  if ((millis() / PAGE_MS) % 2 == 0) drawSensors(); else drawAdvice();
  if ((millis() / 500) % 2) oled.drawDisc(121, 6, 2, U8G2_DRAW_ALL);
  oled.sendBuffer();
  delay(50);
}
