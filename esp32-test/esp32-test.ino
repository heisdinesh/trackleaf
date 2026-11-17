// ESP32 basic hardware check:
//  - blinks the onboard LED
//  - prints chip info + a heartbeat over Serial (115200 baud)
//  - echoes back anything you type in the serial monitor

#ifndef LED_BUILTIN
#define LED_BUILTIN 2   // most ESP32 DevKit boards use GPIO2
#endif

unsigned long lastBeat = 0;
bool ledOn = false;
uint32_t counter = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  pinMode(LED_BUILTIN, OUTPUT);

  Serial.println();
  Serial.println("=== ESP32 test ===");
  Serial.printf("Chip model : %s rev %d\n", ESP.getChipModel(), ESP.getChipRevision());
  Serial.printf("CPU cores  : %d @ %lu MHz\n", ESP.getChipCores(), (unsigned long)ESP.getCpuFreqMHz());
  Serial.printf("Flash size : %lu KB\n", (unsigned long)(ESP.getFlashChipSize() / 1024));
  Serial.printf("Free heap  : %lu bytes\n", (unsigned long)ESP.getFreeHeap());
  Serial.printf("MAC        : %s\n", String((uint32_t)(ESP.getEfuseMac() >> 16), HEX).c_str());
  Serial.println("Type anything to echo it back.");
}

void loop() {
  if (millis() - lastBeat >= 1000) {
    lastBeat = millis();
    ledOn = !ledOn;
    digitalWrite(LED_BUILTIN, ledOn ? HIGH : LOW);
    Serial.printf("[alive] count=%lu  led=%s  heap=%lu\n",
                  (unsigned long)counter++, ledOn ? "ON" : "OFF",
                  (unsigned long)ESP.getFreeHeap());
  }

  if (Serial.available()) {
    String line = Serial.readStringUntil('\n');
    line.trim();
    if (line.length()) Serial.printf("echo: %s\n", line.c_str());
  }
}
