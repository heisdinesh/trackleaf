// MQ-135 (D34) + DHT11 (D4) -> Serial + OLED (SSD1306 128x64, I2C 0x3C, SDA=21 SCL=22)
#include <Wire.h>
#include <DHT.h>
#include <U8g2lib.h>

const int MQ_PIN = 34, DHT_PIN = 4;
DHT dht(DHT_PIN, DHT11);
U8G2_SSD1306_128X64_NONAME_F_HW_I2C oled(U8G2_R0, U8X8_PIN_NONE, 22, 21);

float temp = NAN, hum = NAN;
int gas = 0;
unsigned long lastRead = 0;
bool oledOk = false;

bool oledPresent() {
  Wire.beginTransmission(0x3C);
  return Wire.endTransmission() == 0;
}

void oledInit() {
  oled.begin();
  oled.setBusClock(100000);
  oled.setContrast(255);
}

int readGas() {
  long sum = 0;
  for (int i = 0; i < 20; i++) { sum += analogRead(MQ_PIN); delay(2); }
  return sum / 20;
}

const char *airLabel(int g) {     // rough bands for raw MQ-135 value; tune for your room
  if (g < 800)  return "Good";
  if (g < 1500) return "Moderate";
  if (g < 2500) return "Poor";
  return "Bad!";
}

void drawScreen() {
  char b[24];
  oled.clearBuffer();

  // title bar
  oled.setFont(u8g2_font_6x12_tr);
  oled.drawBox(0, 0, 128, 12);
  oled.setDrawColor(0);
  oled.drawStr(3, 10, "AIR MONITOR");
  // heartbeat dot
  if ((millis() / 500) % 2) oled.drawDisc(121, 6, 2);
  oled.setDrawColor(1);

  // temperature + humidity, big
  oled.setFont(u8g2_font_helvB12_tr);
  if (isnan(temp)) strcpy(b, "--.- C"); else snprintf(b, sizeof b, "%.1f C", temp);
  oled.drawStr(2, 30, b);
  if (isnan(hum)) strcpy(b, "--%"); else snprintf(b, sizeof b, "%.0f%%", hum);
  oled.drawStr(128 - oled.getStrWidth(b) - 2, 30, b);
  oled.setFont(u8g2_font_5x7_tr);
  oled.drawStr(2, 39, "TEMP");
  oled.drawStr(128 - oled.getStrWidth("HUMIDITY") - 2, 39, "HUMIDITY");

  // gas: value + label + bar
  oled.setFont(u8g2_font_6x12_tr);
  snprintf(b, sizeof b, "Gas %d", gas);
  oled.drawStr(2, 52, b);
  const char *lbl = airLabel(gas);
  oled.drawStr(128 - oled.getStrWidth(lbl) - 2, 52, lbl);
  oled.drawFrame(2, 56, 124, 7);
  oled.drawBox(4, 58, map(constrain(gas, 0, 4095), 0, 4095, 0, 120), 3);

  oled.sendBuffer();
}

void setup() {
  Serial.begin(115200);
  delay(300);
  analogReadResolution(12);
  analogSetPinAttenuation(MQ_PIN, ADC_11db);
  dht.begin();
  Wire.begin(21, 22, 100000);
  oledInit();
  Serial.println("\n=== MQ-135 + DHT11 + OLED ===");
}

void loop() {
  if (millis() - lastRead >= 2000) {          // DHT11 needs >=1s between reads
    lastRead = millis();
    gas = readGas();
    float t = dht.readTemperature(), h = dht.readHumidity();
    if (!isnan(t) && !isnan(h)) { temp = t; hum = h; }

    bool p = oledPresent();
    if (p && !oledOk) oledInit();             // re-init if the screen reconnects
    oledOk = p;
    Serial.printf("MQ135 raw=%4d (%s) | temp=%.1f C | humidity=%.1f %% | oled=%s\n",
                  gas, airLabel(gas), temp, hum, p ? "OK" : "NOT FOUND");
  }
  drawScreen();
  delay(100);
}
