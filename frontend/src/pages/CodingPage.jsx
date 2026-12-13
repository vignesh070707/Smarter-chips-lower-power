import React from 'react';
import { Code2, Cpu, ShieldCheck, Terminal } from 'lucide-react';
import KpiCard from '../components/KpiCard';
import { LiveLineChart } from '../components/Charts';
import { formatSensorValue } from '../services/api';

export default function CodingPage({ telemetry, ai, history, onSelectMode, onPreviewPower }) {
  const sens = telemetry?.sensor_status || {};
  const det = ai?.detection || {};
  const isSim = telemetry?.source === 'simulation';
  const labels = history.map((r) => new Date(r.timestamp).toLocaleTimeString([], { hour12: false }));

  const ides = det.detected_ides || [];
  const compilers = det.detected_compilers || [];

  return (
    <div className="space-y-6">
      <div className="tech-card flex flex-wrap items-center justify-between gap-4 border-cyan-400/35 bg-gradient-to-r from-[#0a1a38] to-[#08202c]">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-cyan-500/20 border border-cyan-400/50 grid place-items-center text-cyan-300">
            <Code2 className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-lg font-extrabold text-white m-0">Coding Efficiency Dashboard</h2>
            <p className="text-xs text-cyan-200 m-0">
              Classification: <strong>{det.coding_substate || det.workload_category || 'Monitoring'}</strong>
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={() => onSelectMode('CODING MODE')} className="btn-tech border-cyan-400/50 bg-cyan-500/20 text-cyan-200">
            Activate CODING MODE
          </button>
          <button onClick={() => onPreviewPower('CODING MODE')} className="btn-tech btn-green">
            <ShieldCheck className="w-4 h-4" />
            Preview &amp; Apply Energy Profile
          </button>
        </div>
      </div>

      {/* 10 Required Coding Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-5 gap-4">
        <KpiCard label="CPU Usage" value={formatSensorValue(telemetry?.cpu_usage_pct, '%', 1, sens.cpu_usage)} status={sens.cpu_usage} accentClass="text-cyan-300" progressPct={telemetry?.cpu_usage_pct} />
        <KpiCard label="GPU Usage" value={formatSensorValue(telemetry?.gpu_usage_pct, '%', 1, sens.gpu_usage)} status={sens.gpu_usage} accentClass="text-indigo-300" progressPct={telemetry?.gpu_usage_pct} />
        <KpiCard label="CPU Temperature" value={formatSensorValue(telemetry?.cpu_temp_c, '°C', 1, sens.cpu_temp)} status={sens.cpu_temp} accentClass="text-amber-300" />
        <KpiCard label="GPU Temperature" value={formatSensorValue(telemetry?.gpu_temp_c, '°C', 1, sens.gpu_temp)} status={sens.gpu_temp} accentClass="text-orange-300" />
        <KpiCard label="RAM Usage" value={formatSensorValue(telemetry?.ram_usage_pct, '%', 1, sens.ram)} status={sens.ram} accentClass="text-sky-300" subtext={`${telemetry?.ram_used_gb ?? 0} / ${telemetry?.ram_total_gb ?? 0} GB`} />
        <KpiCard label="CPU Power" value={formatSensorValue(telemetry?.cpu_power_w, 'W', 2, sens.cpu_power)} status={sens.cpu_power} accentClass="text-emerald-300" />
        <KpiCard label="GPU Power" value={formatSensorValue(telemetry?.gpu_power_w, 'W', 2, sens.gpu_power)} status={sens.gpu_power} accentClass="text-emerald-300" />
        <KpiCard label="Total System Power" value={formatSensorValue(telemetry?.total_power_w, 'W', 2, sens.total_power)} status={sens.total_power} accentClass="text-emerald-400" />
        <KpiCard label="Energy Consumption" value={formatSensorValue(telemetry?.energy_wh, 'Wh', 4, isSim ? 'simulated' : 'estimated')} status={isSim ? 'simulated' : 'estimated'} accentClass="text-emerald-300" />
        <KpiCard label="Coding Workload Class" value={det.coding_substate || 'Idle / Reading'} status={isSim ? 'simulated' : 'measured'} accentClass="text-cyan-200" />
      </div>

      {/* Detected IDEs & Compilers + AI Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="tech-card space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-cyan-300">
            <Terminal className="w-4 h-4" />
            <span>Detected Development Environments &amp; Compilers</span>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="p-3 rounded-xl bg-slate-950/80 border border-slate-800">
              <div className="text-slate-400 mb-1.5">Active IDEs / Tools</div>
              {ides.length ? (
                <div className="flex flex-wrap gap-1.5">
                  {ides.map((n, i) => (
                    <span key={i} className="px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-200 border border-cyan-500/35">
                      {n}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-slate-500">No IDE process matched current sample</span>
              )}
            </div>
            <div className="p-3 rounded-xl bg-slate-950/80 border border-slate-800">
              <div className="text-slate-400 mb-1.5">Active Compilers / Builders</div>
              {compilers.length ? (
                <div className="flex flex-wrap gap-1.5">
                  {compilers.map((n, i) => (
                    <span key={i} className="px-2 py-0.5 rounded bg-emerald-500/20 text-emerald-200 border border-emerald-500/35">
                      {n}
                    </span>
                  ))}
                </div>
              ) : (
                <span className="text-slate-500">No active compilation burst detected</span>
              )}
            </div>
          </div>
        </div>

        <div className="tech-card space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-emerald-300">
            <Cpu className="w-4 h-4" />
            <span>AI Coding Efficiency Recommendations</span>
          </div>
          <ul className="space-y-2 text-xs m-0 p-0 list-none">
            {(ai?.recommendations || []).map((rec, i) => (
              <li key={i} className="p-3 rounded-xl bg-slate-950/80 border border-emerald-500/25 text-slate-200">
                {rec}
              </li>
            ))}
          </ul>
        </div>
      </div>

      {/* Coding Power & CPU History */}
      <div className="tech-card">
        <h3 className="text-sm font-bold text-emerald-300 mb-2">System Power &amp; CPU Compilation Demand</h3>
        <LiveLineChart
          labels={labels}
          datasets={[
            { label: 'Total Power (W)', data: history.map((r) => r.total_power_w), borderColor: '#10b981', tension: 0.3 },
            { label: 'CPU Usage (%)', data: history.map((r) => r.cpu_usage_pct), borderColor: '#00d4ff', tension: 0.3 },
          ]}
        />
      </div>
    </div>
  );
}
