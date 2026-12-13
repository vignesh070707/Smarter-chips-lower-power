# SMARTER CHIPS, LOWER POWER
## Intelligent AI-Based Power Optimization for Gaming and Coding

---

## 1. Abstract
Personal computers and developer laptops alternate between heavy 3D GPU rendering during gaming, bursty multi-core compilation during software development, and low-utilization editing/reading periods. Static OS power schemes frequently waste electrical energy or under-serve burst workloads. **Smarter Chips, Lower Power – Intelligent Power Optimization** is an AI-powered desktop monitoring and optimization application built using **Python, FastAPI, WebSockets, psutil, NVIDIA NVML (`pynvml`), Scikit-learn (`RandomForestRegressor`), NumPy, Pandas, SQLite, React, Tailwind CSS, and Chart.js**. It captures genuine hardware telemetry (with strict provenance: *Measured*, *Estimated*, or *Sensor unavailable*), classifies active workloads across **Gaming**, **Coding**, **High Processing Workload**, **General Usage**, and **Idle**, forecasts power/workload/overheating risks, and safely previews and applies Windows `powercfg` power schemes with one-click restoration.

---

## 2. Introduction
Electrical energy efficiency directly determines battery endurance, thermal acoustics, and silicon longevity. In desktop and laptop systems, CPU and GPU power consumption varies sharply between interactive coding in VS Code/IntelliJ/PyCharm and GPU-bound gaming. Combining live process/hardware telemetry with Machine Learning power modeling allows users to see exact energy impacts and choose safe, workload-aware power profiles.

---

## 3. Problem Statement
1. **Static OS power schemes** stay locked in High Performance (wasting watts while reading code) or Power Saver (stalling builds or games).
2. **Opaque hardware monitors** lack workload context, Gaming vs Coding energy comparisons, and predictive overheating alerts.
3. **Unsafe tweaking tools** attempt risky voltage/overclocking modifications rather than sticking to supported OS power-management interfaces.

---

## 4. Objectives
- Monitor real-time CPU, GPU, RAM, power (W), energy (Wh), battery, fan RPM, temperature, and optional FPS (`PresentMon`) via `psutil`, `pynvml`, and optional `LibreHardwareMonitor`/`WMI`.
- Never fabricate sensor readings: explicitly mark missing sensors as `Sensor unavailable` and physics estimates as `Estimated`.
- Provide dedicated **Gaming Mode** and **Coding Mode** dashboards alongside **Balanced Mode** and **Power Saver Mode**.
- Classify active workloads automatically using **multiple signals** (user-configurable process lists + sustained CPU/GPU/RAM utilization + FPS) with manual override.
- Train and persist **Random Forest Regression** models (`joblib`) for power and next-interval workload prediction.
- Allow **preview → confirmation → apply → restore original profile** via supported Windows `powercfg` interfaces.
- Provide a completely separate **Software Simulation Mode** when physical sensors are unavailable.

---

## 5. Existing System
Traditional power monitors (Task Manager, HWMonitor) display raw numbers without workload classification, Gaming vs Coding analytics, ML forecasting, or safe one-click OS power-profile restoration.

---

## 6. Proposed System
A full-stack FastAPI + WebSocket + React desktop intelligence platform offering 9 integrated views, multi-signal Gaming/Coding detection, Random Forest power prediction, SQLite time-series storage with CSV export, and reversible Windows power-plan management.

---

## 7. System Architecture
```text
+-------------------------------------------------------------------------+
|               React + Tailwind CSS + Chart.js (9-Page SPA)              |
| Overview | Gaming | Coding | AI Opt | Hardware | Analytics | Pred | Set |
+------------------------------------+------------------------------------+
                                     | REST + WebSocket (/ws/telemetry)
+------------------------------------v------------------------------------+
|                      FastAPI Backend (backend/app.py)                   |
+-------------+----------------------+----------------------+-------------+
              |                      |                      |
+-------------v--------+   +---------v---------+   +--------v-------------+
| HardwareMonitor      |   | IntelligentPower  |   | WindowsPower         |
| (psutil/NVML/LHM/    |   | Advisor +         |   | Controller           |
|  PresentMon/WMI)     |   | RandomForest      |   | (powercfg preview/   |
|  OR Simulation Mode  |   | Pipeline (joblib) |   |  confirm/restore)    |
+-------------+--------+   +---------+---------+   +----------------------+
              |                      |
+-------------v----------------------v------------------------------------+
|             SQLite Database (power_optimization_v2.db)                  |
| monitoring_records | ai_predictions | optimization_recommendations | cfg|
+-------------------------------------------------------------------------+
```

---

## 8. Hardware Requirements
- **Processor:** Intel Core / AMD Ryzen (Windows 10 or Windows 11 recommended)
- **GPU (Optional):** NVIDIA GeForce/RTX for full NVML telemetry (`pynvml`); AMD/integrated GPUs gracefully degrade with `Sensor unavailable` markers
- **Optional Sensors:** LibreHardwareMonitor HTTP server (`http://localhost:8085/data.json`), PresentMon CSV output for FPS
- **RAM:** 4 GB minimum (8 GB+ recommended)

---

## 9. Software Requirements
- Python 3.10+ (`fastapi`, `uvicorn`, `websockets`, `psutil`, `nvidia-ml-py`, `numpy`, `pandas`, `scikit-learn`, `joblib`, `httpx`)
- Node.js 18+ (for building `frontend/` React + Tailwind + Chart.js bundle)
- SQLite3 (built into Python)

---

## 10. AI/ML Methodology
1. **Data Collection:** Pulls real SQLite telemetry (`>= 40` rows) or uses a clearly labelled 900-row synthetic bootstrap dataset when real history is insufficient.
2. **Data Cleaning:** Imputes unavailable GPU/thermal columns cleanly using Pandas without crashing inference.
3. **Feature Engineering:** Computes `compute_intensity = 0.55 * cpu + 0.45 * gpu`, `workload_code`, and `mode_code`.
4. **Model Training:** Fits three Scikit-learn `RandomForestRegressor` models (`power_rf`, `cpu_next_rf`, `gpu_next_rf`).
5. **Evaluation:** Computes holdout $R^2$, MAE (Watts), RMSE (Watts), and workload MAE (%).
6. **Model Persistence:** Saves and loads `.joblib` artifacts in `backend/ai/models/`.
7. **Prediction & Confidence:** Estimates confidence from ensemble tree spread.

---

## 11. Algorithms
- **Multi-Signal Workload Classifier (`IntelligentPowerAdvisor.detect_workload`):** Combines running processes against user-configured Gaming/Coding process preferences, rolling CPU/GPU moving averages, RAM footprint, compiler process detection (`cl.exe`, `gcc`, `rustc`, `javac`, `python`, `node`, `tsc`), and optional FPS.
- **Random Forest Regression (`PowerMLPipeline`):** Non-linear ensemble of decision trees predicting total power (W) and next-interval CPU/GPU utilization.
- **Thermal Trend & Risk Estimator:** Evaluates rolling temperature delta and proximity to user-configured `temp_warning_c`.

---

## 12. Data Flow Diagram
```text
[OS / Sensors / Sim] ---> (Collect & Tag Provenance) ---> [Telemetry Frame]
                                                                |
    +-----------------------------------------------------------+
    v                                                           v
[Multi-Signal Classifier] ---> [RandomForestRegressor] ---> [SQLite DB]
    |                                                           |
    +---> [AI Recommendations + Safe Preview] ---> [WebSocket -> React UI]
```

---

## 13. Use Case Diagram
```text
+------------------+
|  Gamer / Coder / |
|    Evaluator     |
+--------+---------+
         |---> View Live Hardware / Simulation Telemetry
         |---> Switch Gaming / Coding / Balanced / Power Saver / Auto Modes
         |---> Preview, Confirm & Apply OS Power Plan (or Restore Original)
         |---> Inspect AI Predictions & Retrain Random Forest Pipeline
         |---> Compare Mode Energy Savings & Export SQLite CSV
```

---

## 14. Database Design (SQLite)
- **`monitoring_records`:** `id, timestamp, source, cpu_usage_pct, cpu_temp_c, cpu_clock_mhz, cpu_power_w, gpu_usage_pct, gpu_temp_c, gpu_clock_mhz, gpu_power_w, gpu_mem_pct, ram_used_gb, ram_total_gb, ram_usage_pct, baseline_power_w, total_power_w, predicted_power_w, energy_wh, battery_pct, charging, fps, workload_category, active_mode, ai_enabled, performance_score, energy_saved_pct, efficiency_pct, active_app`
- **`ai_predictions`:** `id, timestamp, predicted_cpu_pct, predicted_gpu_pct, predicted_power_w, temp_trend, overheating_risk, recommended_mode, confidence_pct, model_source`
- **`optimization_recommendations`:** `id, timestamp, mode, workload_category, recommendation_text, rationale, preview_action`
- **`user_settings`:** `id, auto_detection, manual_mode, ai_enabled, simulation_mode, simulation_scenario, refresh_interval_ms, temp_warning_c, lhm_url, presentmon_csv, enable_wmi_fallback, original_power_scheme_guid, gaming_apps_json, coding_apps_json, updated_at`

---

## 15. Testing
Automated test suite (`tests/test_api.py`) verifies:
- FastAPI health & live monitoring endpoints
- Real hardware detection & strict sensor provenance (`measured` / `estimated` / `unavailable`)
- Isolated Software Simulation Mode (`Gaming` and `Coding` scenarios)
- Multi-signal automatic mode detection (`Gaming`, `Coding`, `Idle`)
- Random Forest ML pipeline training, saving/loading, and predictions
- SQLite storage, time-windowed Energy Analytics (`1m`, `5m`, `30m`, `1h`), and CSV exports
- Safe OS power-plan preview, confirmation gate, and original power-profile restoration

---

## 16. Results
Under simulated Gaming vs Coding comparisons, **CODING MODE** and **POWER SAVER MODE** significantly reduce average system power compared to **GAMING MODE** while preserving compilation responsiveness when build tools execute.

---

## 17. Advantages
- Genuine hardware awareness paired with full simulation fallback
- Strict sensor honesty (never fakes unavailable hardware metrics)
- Safe, reversible OS `powercfg` controls with preview & confirmation
- 9 dedicated React views with real-time WebSocket streaming and Chart.js plots

---

## 18. Applications
- Developer laptops (VS Code, PyCharm, IntelliJ, Android Studio)
- Gaming notebooks & desktop thermal/power monitoring
- University final-year engineering demonstrations & energy research

---

## 19. Limitations
- Windows CPU package power and ACPI thermal zones often require LibreHardwareMonitor or administrator sensor drivers; when unavailable, CPU power is marked `Estimated` and temperatures as `Sensor unavailable`.
- Real-world energy savings depend on host hardware capabilities and active Windows power schemes.
- Initial ML predictions rely on a clearly labelled synthetic bootstrap dataset until 40+ real SQLite samples are collected and retrained.

---

## 20. Future Scope
- Reinforcement learning (PPO/DQN) adaptive governors
- Per-process GPU utilization breakdown via Windows PDH counters
- Multi-machine fleet telemetry aggregation

---

## 21. Conclusion
**Smarter Chips, Lower Power** demonstrates a complete, responsible, AI-powered desktop power optimization architecture that balances Gaming performance, Coding productivity, thermal safety, and measurable energy savings.
