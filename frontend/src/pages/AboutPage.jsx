import React from 'react';
import { BookOpen, Download } from 'lucide-react';

const SECTIONS = [
  {
    title: '1. Abstract & 2. Introduction',
    body: 'Smarter Chips, Lower Power is an AI-powered desktop power optimization platform designed for Gaming and Coding workloads. It pairs live hardware telemetry (psutil, NVIDIA NVML, optional LibreHardwareMonitor/PresentMon, and a separate Software Simulation Mode) with Scikit-learn Random Forest Regression and safe Windows powercfg controls to maximize energy efficiency without compromising responsiveness or hardware safety.',
  },
  {
    title: '3. Problem Statement & 4. Objectives',
    body: 'Static power plans either waste energy during light IDE editing or throttle heavy gaming/compilation bursts. Objectives: monitor CPU/GPU/RAM/power/thermals in real time; classify Gaming vs Coding vs Idle workloads using multiple signals; predict next-interval power and workload; compare power across 4 operating modes; and allow previewed, reversible OS power profile changes.',
  },
  {
    title: '5. Existing vs 6. Proposed System',
    body: 'Existing OS governors lack application-aware multi-signal context, ML power prediction, and side-by-side Gaming vs Coding analytics. The proposed system adds a Random Forest regression pipeline, per-mode dashboards, strict sensor provenance ("Measured" vs "Estimated" vs "Sensor unavailable"), SQLite audit logs, and one-click original profile restoration.',
  },
  {
    title: '7. System Architecture & 12. Data Flow Diagram',
    body: 'Sensors (psutil / NVML / LHM / Simulation) -> FastAPI Backend + WebSocket (/ws/telemetry) -> Multi-Signal Classifier + RandomForestRegressor -> SQLite (monitoring_records, ai_predictions, optimization_recommendations, user_settings) -> React + Tailwind + Chart.js 9-Page Dashboard -> Safe powercfg Preview & Confirm Controller.',
  },
  {
    title: '8. Hardware & 9. Software Requirements',
    body: 'Hardware: Windows 10/11 PC (Intel/AMD CPU, optional NVIDIA GPU for NVML, optional LibreHardwareMonitor/PresentMon). Software: Python 3.10+, FastAPI, Uvicorn, WebSockets, psutil, pynvml, NumPy, Pandas, Scikit-learn, SQLite3, React 18, Tailwind CSS, Chart.js.',
  },
  {
    title: '10. AI/ML Methodology & 11. Algorithms',
    body: 'Pipeline stages: (1) Data collection from SQLite or clearly labelled synthetic bootstrap; (2) Missing sensor imputation; (3) Feature engineering (compute_intensity, mode/workload encodings); (4) RandomForestRegressor training for Total Power (W) and next-interval CPU/GPU %; (5) R², MAE, RMSE evaluation; (6) Joblib persistence; (7) Live inference with tree-variance confidence.',
  },
  {
    title: '13. Use Case & 14. Database Design',
    body: 'Actors: Developer/Gamer/Evaluator interacts with Overview, Gaming, Coding, Analytics, Predictions, and Settings. SQLite tables: monitoring_records (29 telemetry columns), ai_predictions, optimization_recommendations, and user_settings (including original_power_scheme_guid and custom app lists).',
  },
  {
    title: '15. Testing, 16. Results & 17. Advantages',
    body: 'Verified via automated backend/API/ML/database/CSV/simulation/power-restoration tests and live browser rendering. Advantages: transparent sensor honesty, zero unsafe voltage/BIOS tweaks, automatic + manual mode control, and clear Gaming vs Coding energy comparison.',
  },
  {
    title: '18. Applications, 19. Limitations, 20. Future Scope & 21. Conclusion',
    body: 'Applications: Gaming laptops, developer workstations, engineering demos. Limitations: CPU package power and ACPI thermals depend on host sensor/driver permissions on Windows; synthetic bootstrap is used until 40+ real samples accumulate. Future Scope: Reinforcement learning governors and multi-device fleet telemetry. Conclusion: AI-driven workload awareness substantially lowers energy waste safely.',
  },
];

export default function AboutPage() {
  return (
    <div className="space-y-5 max-w-5xl">
      <div className="tech-card flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-extrabold text-white m-0 flex items-center gap-2">
            <BookOpen className="w-5 h-5 text-cyan-400" />
            About Project — Full Engineering Documentation
          </h2>
          <p className="text-xs text-slate-400 m-0 mt-0.5">
            SMARTER CHIPS, LOWER POWER – Intelligent AI-Based Power Optimization for Gaming and Coding
          </p>
        </div>
        <a href="/download-project.zip" className="btn-tech btn-green">
          <Download className="w-3.5 h-3.5" />
          Download Complete Project ZIP
        </a>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {SECTIONS.map((s) => (
          <section key={s.title} className="tech-card">
            <h3 className="text-sm font-bold text-cyan-300 mb-2">{s.title}</h3>
            <p className="text-xs text-slate-300 leading-relaxed m-0">{s.body}</p>
          </section>
        ))}
      </div>
    </div>
  );
}
