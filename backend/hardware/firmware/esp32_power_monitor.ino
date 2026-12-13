/*
 * Smarter Chips, Lower Power — Optional ESP32 + INA219 + DS18B20 Sensor Firmware
 *
 * Wiring:
 *   INA219 VCC  -> ESP32 3.3V
 *   INA219 GND  -> ESP32 GND
 *   INA219 SDA  -> ESP32 GPIO 21
 *   INA219 SCL  -> ESP32 GPIO 22
 *   DS18B20 DQ  -> ESP32 GPIO 4 (with 4.7k pull-up to 3.3V)
 *
 * Exposes JSON telemetry at http://<ESP32_IP>/telemetry and over Serial (115200 baud).
 */

#include <WiFi.h>
#include <WebServer.h>
#include <Wire.h>
#include <Adafruit_INA219.h>
#include <OneWire.h>
#include <DallasTemperature.h>

const char* WIFI_SSID = "YOUR_WIFI_SSID";
const char* WIFI_PASS = "YOUR_WIFI_PASSWORD";

#define ONE_WIRE_BUS 4

Adafruit_INA219 ina219;
OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature tempSensor(&oneWire);
WebServer server(80);

float readNormalizedWorkload() {
  // Replace with FreeRTOS idle-task utilization or task queue metric
  return 45.0;
}

String buildTelemetryJson() {
  float busVoltageV = ina219.getBusVoltage_V();
  float currentMa   = ina219.getCurrent_mA();
  float powerMw     = ina219.getPower_mW();

  tempSensor.requestTemperatures();
  float tempC = tempSensor.getTempCByIndex(0);
  if (tempC == DEVICE_DISCONNECTED_C) {
    tempC = 38.0;
  }

  float workload = readNormalizedWorkload();

  String json = "{";
  json += "\"voltage_v\":" + String(busVoltageV, 3) + ",";
  json += "\"current_ma\":" + String(currentMa, 2) + ",";
  json += "\"power_mw\":" + String(powerMw, 2) + ",";
  json += "\"temperature_c\":" + String(tempC, 2) + ",";
  json += "\"cpu_workload\":" + String(workload, 1);
  json += "}";
  return json;
}

void handleTelemetry() {
  server.send(200, "application/json", buildTelemetryJson());
}

void setup() {
  Serial.begin(115200);
  Wire.begin(21, 22);

  if (!ina219.begin()) {
    Serial.println("{\"error\":\"INA219 not detected\"}");
  }
  tempSensor.begin();

  WiFi.begin(WIFI_SSID, WIFI_PASS);
  while (WiFi.status() != WL_CONNECTED) {
    delay(400);
  }

  server.on("/telemetry", HTTP_GET, handleTelemetry);
  server.begin();
}

void loop() {
  server.handleClient();
  static unsigned long lastPrint = 0;
  if (millis() - lastPrint >= 1000) {
    lastPrint = millis();
    Serial.println(buildTelemetryJson());
  }
}
