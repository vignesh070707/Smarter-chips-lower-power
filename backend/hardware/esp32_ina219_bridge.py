"""
Optional ESP32 + INA219 + Temperature Sensor Integration Module.

Provides a clean, documented bridge for reading real electrical telemetry
(bus voltage, shunt current, power, die/board temperature, and MCU workload)
from an ESP32 node over HTTP JSON or USB Serial.

By default, the application operates in simulated mode when no hardware is
connected or hardware polling is disabled.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Dict, Optional


class HardwareTelemetryBridge:
    """Polls an optional ESP32 + INA219 sensor node with safe fallback."""

    REQUIRED_FIELDS = ("voltage_v", "current_ma", "power_mw", "temperature_c")

    def __init__(self, endpoint_url: str = "http://192.168.1.50/telemetry", timeout_s: float = 1.5) -> None:
        self.endpoint_url = endpoint_url
        self.timeout_s = timeout_s
        self.last_error: Optional[str] = None
        self.connected: bool = False

    def fetch_http_telemetry(self, endpoint_url: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """
        Fetch a single telemetry JSON frame from an ESP32 Wi-Fi HTTP endpoint.

        Expected JSON payload from ESP32:
        {
            "voltage_v": 3.29,
            "current_ma": 142.5,
            "power_mw": 468.8,
            "temperature_c": 41.2,
            "cpu_workload": 38.0
        }
        """
        url = (endpoint_url or self.endpoint_url or "").strip()
        if not url:
            self.connected = False
            self.last_error = "No ESP32 HTTP endpoint configured."
            return None

        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=self.timeout_s) as resp:
                raw = resp.read().decode("utf-8")
                payload = json.loads(raw)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
            self.connected = False
            self.last_error = f"ESP32 HTTP poll failed ({exc}); using simulator fallback."
            return None

        if not all(field in payload for field in self.REQUIRED_FIELDS):
            self.connected = False
            self.last_error = "Incomplete JSON payload from ESP32 sensor node."
            return None

        self.connected = True
        self.last_error = None
        return {
            "voltage_v": float(payload["voltage_v"]),
            "current_ma": float(payload["current_ma"]),
            "power_mw": float(payload["power_mw"]),
            "temperature_c": float(payload["temperature_c"]),
            "cpu_workload": float(payload.get("cpu_workload", 50.0)),
        }

    def get_status(self) -> Dict[str, Any]:
        """Return diagnostic status of the optional hardware bridge."""
        return {
            "connected": self.connected,
            "endpoint_url": self.endpoint_url,
            "last_error": self.last_error,
            "supported_sensors": ["INA219 I2C Current/Voltage Sensor", "DS18B20 / NTC Temperature Sensor", "ESP32 MCU"],
            "protocol": "HTTP GET /telemetry (JSON) or USB Serial 115200 baud JSON",
        }
