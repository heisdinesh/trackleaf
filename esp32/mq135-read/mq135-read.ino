// MQ-135 raw reading on GPIO34 (D34)
const int MQ_PIN = 34;

void setup() {
  Serial.begin(115200);
  delay(300);
  analogReadResolution(12);         // 0..4095
  analogSetPinAttenuation(MQ_PIN, ADC_11db); // full ~0-3.3V range
  Serial.println("\n=== MQ-135 reading on GPIO34 ===");
}

void loop() {
  long sum = 0;
  for (int i = 0; i < 20; i++) { sum += analogRead(MQ_PIN); delay(5); }
  int raw = sum / 20;
  int mv  = analogReadMilliVolts(MQ_PIN);
  Serial.printf("raw=%4d  (%4d mV)  uptime=%lus\n", raw, mv, millis() / 1000);
  delay(1000);
}
