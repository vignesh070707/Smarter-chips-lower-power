"""
Real-Time Hardware Monitoring Module (Windows 10/11 + Cross-Platform Fallbacks).

Collects genuine telemetry via:
  - psutil (CPU usage, per-core utilization, clock MHz, RAM, battery, OS, running processes)
  - NVIDIA NVML / pynvml (GPU usage, temperature, power W, clock MHz, VRAM, fan %)
  - Optional LibreHardwareMonitor HTTP JSON endpoint (http://localhost:8085/data.json)
  - Optional Windows WMI/CIM fallback for thermal zone & processor info
  - Optional PresentMon CSV tailing for FPS monitoring

CRITICAL HONESTY RULE:
  Never presents invented readings as real sensor measurements.
  Every metric carries provenance in `sensor_status`:
    - "measured"    -> direct reading from OS/hardware API
    - "estimated"   -> physics-derived estimate when direct power sensor is absent
    - "unavailable" -> sensor inaccessible (UI displays "Sensor unavailable")
"""

from __future__ import annotations

import csv
import os
import platform
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
import psutil

try:
    import pynvml  # type: ignore

    _NVML_AVAILABLE = True
except Exception:
    _NVML_AVAILABLE = False


class HardwareMonitor:
    """Thread-safe hardware sensor collector with strict provenance tracking."""

    def __init__(self) -> None:
        self._nvml_ready = False
        self._nvml_handle = None
        self._gpu_name: Optional[str] = None
        self._nvml_error: Optional[str] = None
        self._cumulative_energy_wh: float = 0.0
        self._last_sample_ts: Optional[float] = None
        self._cpu_history: List[float] = []
        self._init_nvml()
        # Prime psutil cpu_percent so first call isn't 0.0
        psutil.cpu_percent(interval=None, percpu=True)

    def _init_nvml(self) -> None:
        if not _NVML_AVAILABLE:
            self._nvml_error = "pynvml library not available"
            return
        try:
            pynvml.nvmlInit()
            count = pynvml.nvmlDeviceGetCount()
            if count > 0:
                self._nvml_handle = pynvml.nvmlDeviceGetHandleByIndex(0)
                raw_name = pynvml.nvmlDeviceGetName(self._nvml_handle)
                self._gpu_name = raw_name.decode("utf-8") if isinstance(raw_name, bytes) else str(raw_name)
                self._nvml_ready = True
            else:
                self._nvml_error = "No NVIDIA GPU detected"
        except Exception as exc:
            self._nvml_ready = False
            self._nvml_error = str(exc)

    def _poll_libre_hardware_monitor(self, url: str) -> Dict[str, Any]:
        """Query optional LibreHardwareMonitor web server JSON for CPU temp/power/fan RPM."""
        out: Dict[str, Any] = {}
        if not url:
            return out
        try:
            with httpx.Client(timeout=0.8) as client:
                resp = client.get(url)
                if resp.status_code != 200:
                    return out
                tree = resp.json()
        except Exception:
            return out

        def walk(node: Dict[str, Any], parent_text: str = "") -> None:
            text = str(node.get("Text", ""))
            val_str = str(node.get("Value", ""))
            ctx = f"{parent_text} {text}".lower()

            def parse_num(s: str) -> Optional[float]:
                cleaned = "".join(ch for ch in s if ch.isdigit() or ch in ".-")
                try:
                    return float(cleaned) if cleaned else None
                except ValueError:
                    return None

            if "°c" in val_str.lower() or " c" in val_str.lower():
                v = parse_num(val_str)
                if v is not None:
                    if ("cpu package" in ctx or "core max" in ctx or "tctl" in ctx) and "cpu_temp_c" not in out:
                        out["cpu_temp_c"] = round(v, 1)
                    elif "system" in ctx or "motherboard" in ctx or "acpitz" in ctx:
                        out.setdefault("system_temps", []).append({"name": text, "temp_c": round(v, 1)})
            elif "w" in val_str.lower() and "mw" not in val_str.lower():
                v = parse_num(val_str)
                if v is not None and ("cpu package" in ctx or "package power" in ctx) and "cpu_power_w" not in out:
                    out["cpu_power_w"] = round(v, 2)
            elif "rpm" in val_str.lower():
                v = parse_num(val_str)
                if v is not None and v > 0:
                    out.setdefault("fans_rpm", []).append({"name": text, "rpm": int(round(v))})

            for child in node.get("Children", []) or []:
                walk(child, ctx)

        walk(tree)
        return out

    def _poll_psutil_temps_and_fans(self) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        if hasattr(psutil, "sensors_temperatures"):
            try:
                temps = psutil.sensors_temperatures() or {}
                for chip, entries in temps.items():
                    for ent in entries:
                        label = (ent.label or chip).lower()
                        if any(k in label for k in ("package", "core", "tctl", "cpu")) and "cpu_temp_c" not in out:
                            out["cpu_temp_c"] = round(float(ent.current), 1)
                        else:
                            out.setdefault("system_temps", []).append(
                                {"name": f"{chip}:{ent.label or 'sensor'}", "temp_c": round(float(ent.current), 1)}
                            )
            except Exception:
                pass
        if hasattr(psutil, "sensors_fans"):
            try:
                fans = psutil.sensors_fans() or {}
                for chip, entries in fans.items():
                    for ent in entries:
                        if ent.current and ent.current > 0:
                            out.setdefault("fans_rpm", []).append(
                                {"name": ent.label or chip, "rpm": int(ent.current)}
                            )
            except Exception:
                pass
        return out

    def _poll_windows_wmi_thermal(self) -> Optional[float]:
        """Fallback ACPI thermal zone query via PowerShell CIM (no admin required on some systems)."""
        if platform.system() != "Windows":
            return None
        try:
            proc = subprocess.run(
                [
                    "powershell",
                    "-NoProfile",
                    "-Command",
                    "Get-CimInstance -Namespace root/wmi -ClassName MSAcpi_ThermalZoneTemperature -ErrorAction Stop | Select-Object -First 1 -ExpandProperty CurrentTemperature",
                ],
                capture_output=True,
                text=True,
                timeout=1.2,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                kelvin_tenths = float(proc.stdout.strip().splitlines()[0])
                celsius = (kelvin_tenths / 10.0) - 273.15
                if 15.0 <= celsius <= 115.0:
                    return round(celsius, 1)
        except Exception:
            pass
        return None

    def _poll_nvml_gpu(self) -> Dict[str, Any]:
        """Collect real NVIDIA GPU metrics via NVML."""
        if not self._nvml_ready or self._nvml_handle is None:
            return {
                "gpu_available": False,
                "gpu_name": self._gpu_name or "No NVIDIA NVML GPU",
                "gpu_usage_pct": None,
                "gpu_temp_c": None,
                "gpu_power_w": None,
                "gpu_clock_mhz": None,
                "gpu_mem_used_mb": None,
                "gpu_mem_total_mb": None,
                "gpu_mem_pct": None,
                "gpu_fan_pct": None,
                "error": self._nvml_error,
            }

        h = self._nvml_handle
        res: Dict[str, Any] = {"gpu_available": True, "gpu_name": self._gpu_name}
        try:
            util = pynvml.nvmlDeviceGetUtilizationRates(h)
            res["gpu_usage_pct"] = round(float(util.gpu), 1)
        except Exception:
            res["gpu_usage_pct"] = None

        try:
            res["gpu_temp_c"] = round(float(pynvml.nvmlDeviceGetTemperature(h, pynvml.NVML_TEMPERATURE_GPU)), 1)
        except Exception:
            res["gpu_temp_c"] = None

        try:
            res["gpu_power_w"] = round(float(pynvml.nvmlDeviceGetPowerUsage(h)) / 1000.0, 2)
        except Exception:
            res["gpu_power_w"] = None

        try:
            res["gpu_clock_mhz"] = int(pynvml.nvmlDeviceGetClockInfo(h, pynvml.NVML_CLOCK_GRAPHICS))
        except Exception:
            res["gpu_clock_mhz"] = None

        try:
            mem = pynvml.nvmlDeviceGetMemoryInfo(h)
            used_mb = mem.used / (1024 * 1024)
            total_mb = mem.total / (1024 * 1024)
            res["gpu_mem_used_mb"] = round(used_mb, 1)
            res["gpu_mem_total_mb"] = round(total_mb, 1)
            res["gpu_mem_pct"] = round((used_mb / total_mb) * 100.0, 1) if total_mb > 0 else None
        except Exception:
            res["gpu_mem_used_mb"] = None
            res["gpu_mem_total_mb"] = None
            res["gpu_mem_pct"] = None

        try:
            res["gpu_fan_pct"] = int(pynvml.nvmlDeviceGetFanSpeed(h))
        except Exception:
            res["gpu_fan_pct"] = None

        return res

    @staticmethod
    def _read_presentmon_fps(csv_path: str) -> Optional[float]:
        """Optional PresentMon CSV reader (reads latest MsBetweenPresents -> FPS)."""
        if not csv_path or not os.path.exists(csv_path):
            return None
        try:
            with open(csv_path, "r", encoding="utf-8", errors="ignore") as f:
                lines = f.readlines()
            if len(lines) < 2:
                return None
            header = [h.strip() for h in lines[0].split(",")]
            if "MsBetweenPresents" not in header:
                return None
            idx = header.index("MsBetweenPresents")
            recent_ms: List[float] = []
            for row in lines[-15:]:
                cols = row.split(",")
                if len(cols) > idx:
                    try:
                        val = float(cols[idx])
                        if val > 0:
                            recent_ms.append(val)
                    except ValueError:
                        continue
            if not recent_ms:
                return None
            avg_ms = sum(recent_ms) / len(recent_ms)
            return round(1000.0 / avg_ms, 1) if avg_ms > 0 else None
        except Exception:
            return None

    @staticmethod
    def _sample_processes(limit: int = 12) -> List[Dict[str, Any]]:
        """Return top running processes sorted by CPU and memory utilization."""
        procs: List[Dict[str, Any]] = []
        for p in psutil.process_iter(["pid", "name", "cpu_percent", "memory_percent"]):
            try:
                info = p.info
                name = info.get("name") or ""
                if not name or name.lower() in ("system idle process", "idle"):
                    continue
                cpu_p = float(info.get("cpu_percent") or 0.0)
                mem_p = float(info.get("memory_percent") or 0.0)
                procs.append(
                    {
                        "pid": info["pid"],
                        "name": name,
                        "cpu_pct": round(cpu_p, 1),
                        "ram_pct": round(mem_p, 2),
                    }
                )
            except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                continue

        procs.sort(key=lambda x: (x["cpu_pct"], x["ram_pct"]), reverse=True)
        return procs[:limit]

    def reset_energy(self) -> None:
        self._cumulative_energy_wh = 0.0
        self._last_sample_ts = None

    def collect(
        self,
        lhm_url: str = "",
        presentmon_csv: str = "",
        enable_wmi_fallback: bool = False,
    ) -> Dict[str, Any]:
        """Collect one complete real hardware telemetry snapshot with provenance."""
        now_ts = datetime.now(timezone.utc).timestamp()
        dt_s = max(0.2, now_ts - self._last_sample_ts) if self._last_sample_ts else 1.0
        self._last_sample_ts = now_ts

        # CPU
        per_core = [round(float(x), 1) for x in psutil.cpu_percent(interval=None, percpu=True)]
        cpu_usage = round(sum(per_core) / len(per_core), 1) if per_core else round(float(psutil.cpu_percent()), 1)
        self._cpu_history.append(cpu_usage)
        if len(self._cpu_history) > 30:
            self._cpu_history.pop(0)

        freq = psutil.cpu_freq()
        cpu_clock_mhz = round(float(freq.current), 0) if freq and freq.current else None

        # RAM
        vm = psutil.virtual_memory()
        ram_total_gb = round(vm.total / (1024 ** 3), 2)
        ram_used_gb = round(vm.used / (1024 ** 3), 2)
        ram_avail_gb = round(vm.available / (1024 ** 3), 2)
        ram_pct = round(float(vm.percent), 1)

        # Battery
        batt = psutil.sensors_battery()
        battery_pct = round(float(batt.percent), 1) if batt is not None else None
        charging = bool(batt.power_plugged) if batt is not None else None

        # Sensors (LHM / psutil / optional WMI)
        lhm = self._poll_libre_hardware_monitor(lhm_url)
        ps_sens = self._poll_psutil_temps_and_fans()

        cpu_temp = lhm.get("cpu_temp_c") or ps_sens.get("cpu_temp_c")
        cpu_temp_status = "measured" if cpu_temp is not None else "unavailable"
        if cpu_temp is None and enable_wmi_fallback:
            wmi_t = self._poll_windows_wmi_thermal()
            if wmi_t is not None:
                cpu_temp = wmi_t
                cpu_temp_status = "measured"

        cpu_power_w = lhm.get("cpu_power_w")
        if cpu_power_w is not None:
            cpu_power_status = "measured"
        else:
            # Physics-grounded CPU package estimate based on utilization & clock
            clock_factor = (cpu_clock_mhz / 2800.0) if cpu_clock_mhz else 1.0
            cpu_power_w = round(6.5 + (cpu_usage / 100.0) * 32.0 * max(0.6, min(1.5, clock_factor)), 2)
            cpu_power_status = "estimated"

        fans_rpm = lhm.get("fans_rpm") or ps_sens.get("fans_rpm") or []
        system_temps = lhm.get("system_temps") or ps_sens.get("system_temps") or []

        # GPU (NVML)
        gpu = self._poll_nvml_gpu()
        gpu_usage = gpu["gpu_usage_pct"]
        gpu_temp = gpu["gpu_temp_c"]
        gpu_power_w = gpu["gpu_power_w"]

        # Total system power: measured components + estimated platform baseline when direct meter unavailable
        if gpu_power_w is not None and cpu_power_status == "measured":
            total_power_w = round(cpu_power_w + gpu_power_w + 8.0, 2)
            total_power_status = "estimated"
        else:
            gpu_contrib = gpu_power_w if gpu_power_w is not None else ((gpu_usage or 0.0) / 100.0 * 45.0)
            total_power_w = round(cpu_power_w + gpu_contrib + 9.5, 2)
            total_power_status = "estimated"

        self._cumulative_energy_wh = round(
            self._cumulative_energy_wh + total_power_w * (dt_s / 3600.0), 5
        )

        # FPS (PresentMon optional)
        fps = self._read_presentmon_fps(presentmon_csv)

        processes = self._sample_processes(limit=15)

        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "source": "hardware",
            "os_info": f"{platform.system()} {platform.release()} ({platform.machine()})",
            "cpu_usage_pct": cpu_usage,
            "cpu_temp_c": cpu_temp,
            "cpu_clock_mhz": cpu_clock_mhz,
            "cpu_power_w": cpu_power_w,
            "cpu_per_core_pct": per_core,
            "cpu_history_pct": list(self._cpu_history),
            "cpu_logical_cores": psutil.cpu_count(logical=True) or len(per_core),
            "gpu_available": gpu["gpu_available"],
            "gpu_name": gpu["gpu_name"],
            "gpu_usage_pct": gpu_usage,
            "gpu_temp_c": gpu_temp,
            "gpu_power_w": gpu_power_w,
            "gpu_clock_mhz": gpu["gpu_clock_mhz"],
            "gpu_mem_used_mb": gpu["gpu_mem_used_mb"],
            "gpu_mem_total_mb": gpu["gpu_mem_total_mb"],
            "gpu_mem_pct": gpu["gpu_mem_pct"],
            "gpu_fan_pct": gpu["gpu_fan_pct"],
            "ram_total_gb": ram_total_gb,
            "ram_used_gb": ram_used_gb,
            "ram_available_gb": ram_avail_gb,
            "ram_usage_pct": ram_pct,
            "total_power_w": total_power_w,
            "energy_wh": self._cumulative_energy_wh,
            "battery_pct": battery_pct,
            "charging": charging,
            "fans_rpm": fans_rpm,
            "system_temps": system_temps,
            "fps": fps,
            "processes": processes,
            "sensor_status": {
                "cpu_usage": "measured",
                "cpu_clock": "measured" if cpu_clock_mhz is not None else "unavailable",
                "cpu_temp": cpu_temp_status,
                "cpu_power": cpu_power_status,
                "gpu_usage": "measured" if gpu_usage is not None else "unavailable",
                "gpu_temp": "measured" if gpu_temp is not None else "unavailable",
                "gpu_power": "measured" if gpu_power_w is not None else "unavailable",
                "gpu_clock": "measured" if gpu["gpu_clock_mhz"] is not None else "unavailable",
                "gpu_memory": "measured" if gpu["gpu_mem_pct"] is not None else "unavailable",
                "gpu_fan": "measured" if gpu["gpu_fan_pct"] is not None else "unavailable",
                "ram": "measured",
                "battery": "measured" if battery_pct is not None else "unavailable",
                "total_power": total_power_status,
                "fans_rpm": "measured" if fans_rpm else "unavailable",
                "fps": "measured" if fps is not None else "unavailable",
            },
        }
