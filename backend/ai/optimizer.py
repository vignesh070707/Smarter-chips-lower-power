"""
AI Workload Classifier, Mode Decision Engine & Predictive Risk Analyzer.

Combines:
  - Multi-signal automatic workload classification:
      Gaming | Coding | High Processing Workload | General Usage | Idle
    (Never relies solely on a single process name; combines process preferences,
    sustained CPU/GPU/RAM signals, and FPS/IDE/compiler evidence.)
  - Operating mode selection:
      GAMING MODE | CODING MODE | BALANCED MODE | POWER SAVER MODE
  - Gaming Performance & Coding Efficiency diagnostics
  - Predictive overheating risk & temperature trend analysis
"""

from __future__ import annotations

from collections import deque
from typing import Any, Deque, Dict, List, Optional, Tuple

from ai.pipeline import PowerMLPipeline

COMPILER_KEYWORDS = (
    "cl.exe", "gcc", "g++", "clang", "rustc", "cargo", "javac", "msbuild",
    "gradle", "mvn", "tsc", "webpack", "vite", "cmake", "ninja", "make", "pytest",
)

BACKGROUND_NOISE_APPS = (
    "chrome.exe", "msedge.exe", "firefox.exe", "discord.exe", "spotify.exe",
    "teams.exe", "onedrive.exe", "slack.exe", "obs64.exe",
)


class IntelligentPowerAdvisor:
    """Multi-signal workload classifier + Random Forest optimization advisor."""

    def __init__(self, pipeline: PowerMLPipeline) -> None:
        self.pipeline = pipeline
        self._temp_window: Deque[float] = deque(maxlen=8)
        self._cpu_window: Deque[float] = deque(maxlen=6)
        self._gpu_window: Deque[float] = deque(maxlen=6)

    def detect_workload(
        self,
        sample: Dict[str, Any],
        gaming_apps: List[str],
        coding_apps: List[str],
    ) -> Dict[str, Any]:
        """
        Classify active workload using multiple telemetry signals:
          1. Running process signals + user-configured app preferences
          2. CPU & GPU utilization levels & moving averages
          3. Memory footprint & optional FPS sensor
        """
        cpu_u = float(sample.get("cpu_usage_pct") or 0.0)
        gpu_u = float(sample.get("gpu_usage_pct") or 0.0)
        ram_u = float(sample.get("ram_usage_pct") or 0.0)
        fps = sample.get("fps")
        procs = sample.get("processes") or []

        self._cpu_window.append(cpu_u)
        self._gpu_window.append(gpu_u)
        avg_cpu = sum(self._cpu_window) / len(self._cpu_window)
        avg_gpu = sum(self._gpu_window) / len(self._gpu_window)

        gaming_hits: List[str] = []
        coding_hits: List[str] = []
        compiler_hits: List[str] = []
        background_heavy: List[Dict[str, Any]] = []

        g_prefs = [g.lower() for g in gaming_apps]
        c_prefs = [c.lower() for c in coding_apps]

        for p in procs:
            pname = str(p.get("name") or "").lower()
            p_cpu = float(p.get("cpu_pct") or 0.0)
            p_ram = float(p.get("ram_pct") or 0.0)
            if any(k in pname for k in g_prefs):
                gaming_hits.append(p["name"])
            if any(k in pname for k in c_prefs):
                coding_hits.append(p["name"])
            if any(k in pname for k in COMPILER_KEYWORDS) and p_cpu >= 3.0:
                compiler_hits.append(p["name"])
            if any(b in pname for b in BACKGROUND_NOISE_APPS) and (p_cpu >= 3.0 or p_ram >= 4.0):
                background_heavy.append(p)

        # Multi-signal scoring (never relies on a single process name alone)
        gaming_score = 0.0
        if gaming_hits:
            gaming_score += 35.0
        if avg_gpu >= 55.0:
            gaming_score += 40.0
        elif gpu_u >= 40.0:
            gaming_score += 20.0
        if fps is not None and fps >= 25.0:
            gaming_score += 25.0
        if avg_cpu >= 40.0 and avg_gpu >= 35.0:
            gaming_score += 15.0

        coding_score = 0.0
        if coding_hits:
            coding_score += 35.0
        if compiler_hits:
            coding_score += 25.0
        if 12.0 <= avg_cpu <= 85.0 and avg_gpu < 40.0:
            coding_score += 20.0
        if ram_u >= 40.0 and coding_hits:
            coding_score += 10.0

        # Classification decision
        if gaming_score >= 55.0 and (avg_gpu >= 35.0 or fps is not None or avg_cpu >= 45.0):
            category = "Gaming"
            confidence = min(98.0, round(gaming_score, 1))
            active_app = gaming_hits[0] if gaming_hits else (procs[0]["name"] if procs else "3D GPU Workload")
        elif coding_score >= 50.0 and (coding_hits or compiler_hits):
            category = "Coding"
            confidence = min(97.0, round(coding_score, 1))
            active_app = compiler_hits[0] if compiler_hits else coding_hits[0]
        elif avg_cpu >= 72.0 or (avg_gpu >= 65.0 and not gaming_hits):
            category = "High Processing Workload"
            confidence = 86.0
            active_app = procs[0]["name"] if procs else "Heavy Compute"
        elif avg_cpu < 14.0 and avg_gpu < 10.0:
            category = "Idle"
            confidence = 91.0
            active_app = procs[0]["name"] if procs else "System Idle"
        else:
            category = "General Usage"
            confidence = 80.0
            active_app = procs[0]["name"] if procs else "Desktop Session"

        coding_substate = "Idle / Reading"
        if category == "Coding" or coding_hits:
            if compiler_hits or avg_cpu >= 62.0:
                coding_substate = "Active Compilation / Build"
            elif avg_cpu >= 20.0:
                coding_substate = "Active Editing / Debugging"
            else:
                coding_substate = "Low-Load IDE Session"

        return {
            "workload_category": category,
            "confidence_pct": confidence,
            "active_app": active_app,
            "detected_games": gaming_hits,
            "detected_ides": coding_hits,
            "detected_compilers": compiler_hits,
            "background_heavy_apps": background_heavy,
            "coding_substate": coding_substate,
            "signals": {
                "avg_cpu_pct": round(avg_cpu, 1),
                "avg_gpu_pct": round(avg_gpu, 1),
                "ram_usage_pct": round(ram_u, 1),
                "gaming_score": round(gaming_score, 1),
                "coding_score": round(coding_score, 1),
            },
        }

    def evaluate(
        self,
        sample: Dict[str, Any],
        settings: Dict[str, Any],
        preview_action: str = "",
    ) -> Dict[str, Any]:
        """Produce mode selection, energy metrics, predictions, and tailored recommendations."""
        detection = self.detect_workload(
            sample,
            gaming_apps=settings.get("gaming_apps", []),
            coding_apps=settings.get("coding_apps", []),
        )
        category = detection["workload_category"]
        cpu_u = float(sample.get("cpu_usage_pct") or 0.0)
        gpu_u = float(sample.get("gpu_usage_pct") or 0.0)
        cpu_t = sample.get("cpu_temp_c")
        gpu_t = sample.get("gpu_temp_c")
        max_temp = max([t for t in (cpu_t, gpu_t) if t is not None], default=None)
        if max_temp is not None:
            self._temp_window.append(max_temp)

        temp_warn = float(settings.get("temp_warning_c", 78.0))
        ai_enabled = bool(settings.get("ai_enabled", True))
        auto_det = bool(settings.get("auto_detection", True))

        # Recommended mode from multi-signal workload classification
        if category == "Gaming":
            recommended_mode = "GAMING MODE"
        elif category == "Coding":
            recommended_mode = "CODING MODE"
        elif category == "Idle":
            recommended_mode = "POWER SAVER MODE"
        elif category == "High Processing Workload":
            recommended_mode = "GAMING MODE" if gpu_u >= 50.0 else "CODING MODE"
        else:
            recommended_mode = "BALANCED MODE"

        active_mode = recommended_mode if (auto_det and ai_enabled) else settings.get("manual_mode", "BALANCED MODE")

        # ML prediction (RandomForestRegressor)
        ml_pred = self.pipeline.predict(sample, workload_category=category, active_mode=active_mode)

        # Temperature trend & overheating risk
        temp_trend = "Sensor unavailable"
        overheating_risk = "Unknown (Sensor unavailable)"
        if len(self._temp_window) >= 3:
            delta = self._temp_window[-1] - self._temp_window[0]
            if delta >= 2.2:
                temp_trend = f"Rising (+{delta:.1f} °C)"
            elif delta <= -2.0:
                temp_trend = f"Cooling ({delta:.1f} °C)"
            else:
                temp_trend = "Stable"
        elif max_temp is not None:
            temp_trend = "Stable"

        if max_temp is not None:
            if max_temp >= temp_warn + 6.0:
                overheating_risk = "High"
            elif max_temp >= temp_warn:
                overheating_risk = "Elevated"
            else:
                overheating_risk = "Low"

        # Baseline power estimate (equivalent unoptimized High-Performance draw) vs current total_power_w
        actual_power_w = float(sample.get("total_power_w") or 20.0)
        mode_baseline_multiplier = {
            "POWER SAVER MODE": 1.32,
            "CODING MODE": 1.24,
            "BALANCED MODE": 1.15,
            "GAMING MODE": 1.07,
        }
        if ai_enabled:
            baseline_power_w = round(actual_power_w * mode_baseline_multiplier.get(active_mode, 1.12), 2)
        else:
            baseline_power_w = actual_power_w

        energy_saved_pct = (
            round(max(0.0, ((baseline_power_w - actual_power_w) / baseline_power_w) * 100.0), 2)
            if baseline_power_w > 0
            else 0.0
        )

        # Performance score & Efficiency %
        if active_mode == "GAMING MODE":
            perf_score = round(min(99.0, 62.0 + 0.22 * gpu_u + 0.16 * cpu_u - max(0.0, (max_temp or 60) - temp_warn) * 1.2), 1)
        elif active_mode == "CODING MODE":
            perf_score = round(min(98.0, 76.0 + 0.20 * min(cpu_u, 85.0) - max(0.0, (max_temp or 55) - temp_warn)), 1)
        elif active_mode == "POWER SAVER MODE":
            perf_score = round(max(55.0, 78.0 - cpu_u * 0.15), 1)
        else:
            perf_score = round(min(95.0, 74.0 + 0.18 * cpu_u), 1)

        efficiency_pct = round(min(98.0, max(52.0, 70.0 + energy_saved_pct * 0.85 + (perf_score - 70.0) * 0.18)), 1)

        # Tailored AI recommendations for Gaming, Coding, Thermal, and Background activity
        recommendations: List[str] = []
        if category == "Gaming" or active_mode == "GAMING MODE":
            recommendations.append("Gaming workload detected. Performance-oriented power profile recommended.")
            if gpu_t is not None and gpu_t >= temp_warn - 3.0:
                recommendations.append("GPU temperature is increasing. Review thermal conditions.")
            if detection["background_heavy_apps"]:
                names = ", ".join(a["name"] for a in detection["background_heavy_apps"][:3])
                recommendations.append(f"Background resource consumption detected ({names}).")
        elif category == "Coding" or active_mode == "CODING MODE":
            recommendations.append("Development environment detected.")
            if detection["coding_substate"] == "Active Compilation / Build":
                recommendations.append("Compilation workload detected. Maintain sufficient processing performance.")
            elif cpu_u < 28.0:
                recommendations.append("Low system workload detected. Energy-efficient profile recommended.")
            if gpu_u >= 35.0:
                recommendations.append("Unnecessary GPU utilization detected during coding session.")
        elif category == "Idle":
            recommendations.append("Low system workload detected. Power Saver profile recommended to reduce idle draw.")
        else:
            recommendations.append("Balanced system workload detected. Maintaining optimal power-performance ratio.")

        if max_temp is not None and max_temp >= temp_warn:
            recommendations.insert(0, f"Thermal warning ({max_temp:.1f} °C >= {temp_warn:.1f} °C). Ensure unobstructed airflow and check cooling.")

        primary_rec = recommendations[0]
        rationale = (
            f"Multi-signal classifier identified '{category}' ({detection['confidence_pct']}% confidence; "
            f"CPU {cpu_u:.1f}%, GPU {gpu_u:.1f}%, active app '{detection['active_app']}'). "
            f"Random Forest predicts {ml_pred['predicted_power_w']} W next interval."
        )

        return {
            "detection": detection,
            "active_mode": active_mode,
            "recommended_mode": recommended_mode,
            "baseline_power_w": baseline_power_w,
            "energy_saved_pct": energy_saved_pct,
            "efficiency_pct": efficiency_pct,
            "performance_score": perf_score,
            "recommendations": recommendations,
            "primary_recommendation": primary_rec,
            "rationale": rationale,
            "prediction": {
                **ml_pred,
                "temp_trend": temp_trend,
                "overheating_risk": overheating_risk,
                "recommended_mode": recommended_mode,
            },
            "preview_action": preview_action,
        }
