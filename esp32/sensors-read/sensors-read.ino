// MQ-135 on GPIO34 (D34) + DHT11 on GPIO4 (D4)
#include <DHT.h>
const int MQ_PIN = 34, DHT_PIN = 4;
DHT dht(DHT_PIN, DHT11);

void setup() {
  Serial.begin(115200);
  delay(300);
  analogReadResolution(12);
  analogSetPinAttenuation(MQ_PIN, ADC_11db);
  dht.begin();
  Serial.println("\n=== MQ-135 + DHT11 ===");
}

void loop() {
  long sum = 0;
  for (int i = 0; i < 20; i++) { sum += analogRead(MQ_PIN); delay(5); }
  float t = dht.readTemperature(), h = dht.readHumidity();
  if (isnan(t) || isnan(h)) Serial.printf("MQ135 raw=%4ld | DHT11 read failed\n", sum / 20);
  else Serial.printf("MQ135 raw=%4ld | temp=%.1f C | humidity=%.1f %%\n", sum / 20, t, h);
  delay(2000);   // DHT11 needs >=1s between reads
}
