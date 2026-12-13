"""
Software Simulation Mode Telemetry Generator.

Completely isolated from real hardware measurements (`source = "simulation"`).
Simulates realistic Intel/AMD CPU + NVIDIA/discrete GPU workloads across
Gaming, Coding, Compilation Burst, Balanced, Power Saver, and Idle regimes
when hardware sensors are unavailable or the user enables Simulation Mode.
"""

from __future__ import annotations

import math
import random
from datetime import datetime, timezone
from threading import Lock
from typing import Any, Dict, List


class SoftwareTelemetrySimulator:
    """Physics-inspired simulator for Gaming & Coding desktop hardware."""

    def __init__(self) -> None:
        self._lock = Lock()
        self._step = 0
        self._cpu_usage = 28.0
        self._gpu_usage = 12.0
        self._cpu_temp = 47.0
        self._gpu_temp = 43.0
        self._ram_pct = 46.0
        self._energy_wh = 0.0
        self._battery_pct = 82.0
        self._cpu_history: List[float] = []

    def reset(self) -> None:
        with self._lock:
            self._step = 0
            self._cpu_usage = 26.0
            self._gpu_usage = 10.0
            self._cpu_temp = 46.0
            self._gpu_temp = 42.0
            self._energy_wh = 0.0
            self._cpu_history.clear()

    def step(self, scenario: str = "coding", active_mode: str = "CODING MODE", ai_enabled: bool = True) -> Dict[str, Any]:
        """Generate one realistic simulated hardware telemetry sample."""
        with self._lock:
            self._step += 1
            sc = (scenario or "coding").lower().strip()
            wave = math.sin(self._step * 0.30) * 8.0 + math.cos(self._step * 0.14) * 5.0

            if sc == "gaming":
                target_cpu = 68.0 + wave + random.uniform(-4.0, 5.0)
                target_gpu = 86.0 + math.sin(self._step * 0.25) * 8.0 + random.uniform(-3.0, 4.0)
                target_ram = 68.0 + random.uniform(-1.5, 1.5)
                sim_procs = [
                    {"pid": 4120, "name": "CyberRunnerGame-Win64-Shipping.exe", "cpu_pct": 46.2, "ram_pct": 24.5},
                    {"pid": 3180, "name": "steamwebhelper.exe", "cpu_pct": 4.1, "ram_pct": 3.2},
                    {"pid": 2044, "name": "chrome.exe", "cpu_pct": 6.8, "ram_pct": 8.4},
                    {"pid": 1820, "name": "Discord.exe", "cpu_pct": 2.9, "ram_pct": 2.8},
                ]
                fps = round(max(42.0, 118.0 - (target_gpu - 75.0) * 0.65 + random.uniform(-4.5, 4.5)), 1)
            elif sc == "coding_compile":
                target_cpu = 82.0 + math.sin(self._step * 0.4) * 10.0 + random.uniform(-3.0, 4.0)
                target_gpu = 14.0 + random.uniform(-2.0, 4.0)
                target_ram = 61.0 + random.uniform(-1.0, 2.0)
                sim_procs = [
                    {"pid": 5210, "name": "Code.exe", "cpu_pct": 14.4, "ram_pct": 11.2},
                    {"pid": 6312, "name": "cl.exe", "cpu_pct": 34.8, "ram_pct": 6.4},
                    {"pid": 6440, "name": "python.exe", "cpu_pct": 18.2, "ram_pct": 4.5},
                    {"pid": 2110, "name": "chrome.exe", "cpu_pct": 5.2, "ram_pct": 7.1},
                ]
                fps = None
            elif sc == "coding":
                target_cpu = 31.0 + wave * 0.7 + random.uniform(-3.0, 3.5)
                target_gpu = 9.0 + random.uniform(-2.0, 3.0)
                target_ram = 52.0 + random.uniform(-1.0, 1.0)
                sim_procs = [
                    {"pid": 5210, "name": "Code.exe", "cpu_pct": 12.6, "ram_pct": 10.4},
                    {"pid": 5490, "name": "node.exe", "cpu_pct": 6.2, "ram_pct": 3.8},
                    {"pid": 5812, "name": "python.exe", "cpu_pct": 4.9, "ram_pct": 2.9},
                    {"pid": 2110, "name": "chrome.exe", "cpu_pct": 3.5, "ram_pct": 6.8},
                ]
                fps = None
            elif sc == "thermal_stress":
                target_cpu = 90.0 + random.uniform(-2.0, 4.0)
                target_gpu = 94.0 + random.uniform(-2.0, 4.0)
                target_ram = 74.0
                sim_procs = [
                    {"pid": 7701, "name": "UnrealGame-Win64-Shipping.exe", "cpu_pct": 58.0, "ram_pct": 28.0},
                    {"pid": 7790, "name": "obs64.exe", "cpu_pct": 18.5, "ram_pct": 6.2},
                ]
                fps = round(74.0 + random.uniform(-5.0, 5.0), 1)
            elif sc == "idle":
                target_cpu = 9.0 + random.uniform(-2.0, 3.0)
                target_gpu = 4.0 + random.uniform(-1.0, 2.0)
                target_ram = 36.0
                sim_procs = [
                    {"pid": 1104, "name": "explorer.exe", "cpu_pct": 1.2, "ram_pct": 2.4},
                ]
                fps = None
            else:
                # balanced / general
                target_cpu = 42.0 + wave + random.uniform(-3.0, 3.0)
                target_gpu = 22.0 + random.uniform(-3.0, 5.0)
                target_ram = 49.0
                sim_procs = [
                    {"pid": 3310, "name": "chrome.exe", "cpu_pct": 11.4, "ram_pct": 9.8},
                    {"pid": 4410, "name": "Teams.exe", "cpu_pct": 6.2, "ram_pct": 5.4},
                ]
                fps = None

            self._cpu_usage = round(max(4.0, min(99.0, 0.6 * self._cpu_usage + 0.4 * target_cpu)), 1)
            self._gpu_usage = round(max(2.0, min(99.0, 0.6 * self._gpu_usage + 0.4 * target_gpu)), 1)
            self._ram_pct = round(max(20.0, min(95.0, 0.8 * self._ram_pct + 0.2 * target_ram)), 1)

            self._cpu_history.append(self._cpu_usage)
            if len(self._cpu_history) > 30:
                self._cpu_history.pop(0)

            # Apply simulated efficiency scaling when AI optimization is ON
            mode_up = active_mode.upper()
            if not ai_enabled:
                power_scale = 1.0
            elif mode_up == "POWER SAVER MODE":
                power_scale = 0.72
            elif mode_up == "CODING MODE":
                power_scale = 0.79
            elif mode_up == "BALANCED MODE":
                power_scale = 0.85
            else:
                # GAMING MODE keeps high performance while trimming background waste
                power_scale = 0.92

            baseline_cpu_w = 8.0 + (self._cpu_usage / 100.0) * 44.0
            baseline_gpu_w = 5.0 + (self._gpu_usage / 100.0) * 85.0
            cpu_power_w = round(baseline_cpu_w * power_scale, 2)
            gpu_power_w = round(baseline_gpu_w * (power_scale if mode_up != "GAMING MODE" else 0.95), 2)
            total_power_w = round(cpu_power_w + gpu_power_w + 10.0, 2)

            # Thermal dynamics
            target_cpu_t = 38.0 + cpu_power_w * 0.92 + (14.0 if sc == "thermal_stress" else 0.0)
            target_gpu_t = 36.0 + gpu_power_w * 0.56 + (12.0 if sc == "thermal_stress" else 0.0)
            self._cpu_temp = round(max(34.0, min(95.0, self._cpu_temp + (target_cpu_t - self._cpu_temp) * 0.16)), 1)
            self._gpu_temp = round(max(32.0, min(92.0, self._gpu_temp + (target_gpu_t - self._gpu_temp) * 0.16)), 1)

            self._energy_wh = round(self._energy_wh + total_power_w * (1.0 / 3600.0), 5)
            self._battery_pct = round(max(15.0, self._battery_pct - 0.004), 1)

            per_core = [
                round(max(2.0, min(100.0, self._cpu_usage + random.uniform(-9.0, 9.0))), 1)
                for _ in range(8)
            ]
            cpu_clock = round(1800.0 + (self._cpu_usage / 100.0) * 2400.0 * (0.85 if mode_up == "POWER SAVER MODE" else 1.0), 0)
            gpu_clock = round(420.0 + (self._gpu_usage / 100.0) * 1450.0, 0)

            ram_total_gb = 16.0
            ram_used_gb = round(ram_total_gb * (self._ram_pct / 100.0), 2)
            ram_avail_gb = round(ram_total_gb - ram_used_gb, 2)

            return {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "source": "simulation",
                "os_info": "Simulated Windows 11 x64 Workstation",
                "cpu_usage_pct": self._cpu_usage,
                "cpu_temp_c": self._cpu_temp,
                "cpu_clock_mhz": cpu_clock,
                "cpu_power_w": cpu_power_w,
                "cpu_per_core_pct": per_core,
                "cpu_history_pct": list(self._cpu_history),
                "cpu_logical_cores": 8,
                "gpu_available": True,
                "gpu_name": "Simulated RTX Laptop GPU",
                "gpu_usage_pct": self._gpu_usage,
                "gpu_temp_c": self._gpu_temp,
                "gpu_power_w": gpu_power_w,
                "gpu_clock_mhz": gpu_clock,
                "gpu_mem_used_mb": round(650.0 + (self._gpu_usage / 100.0) * 5200.0, 1),
                "gpu_mem_total_mb": 8192.0,
                "gpu_mem_pct": round(((650.0 + (self._gpu_usage / 100.0) * 5200.0) / 8192.0) * 100.0, 1),
                "gpu_fan_pct": int(min(100, max(0, (self._gpu_temp - 40.0) * 2.1))),
                "ram_total_gb": ram_total_gb,
                "ram_used_gb": ram_used_gb,
                "ram_available_gb": ram_avail_gb,
                "ram_usage_pct": self._ram_pct,
                "total_power_w": total_power_w,
                "energy_wh": self._energy_wh,
                "battery_pct": self._battery_pct,
                "charging": False,
                "fans_rpm": [{"name": "Simulated CPU Fan", "rpm": int(1400 + (self._cpu_temp - 40) * 55)}],
                "system_temps": [{"name": "Simulated VRM", "temp_c": round(self._cpu_temp - 6.0, 1)}],
                "fps": fps,
                "processes": sim_procs,
                "sensor_status": {
                    k: "simulated"
                    for k in (
                        "cpu_usage", "cpu_clock", "cpu_temp", "cpu_power",
                        "gpu_usage", "gpu_temp", "gpu_power", "gpu_clock",
                        "gpu_memory", "gpu_fan", "ram", "battery", "total_power",
                        "fans_rpm", "fps",
                    )
                },
            }
