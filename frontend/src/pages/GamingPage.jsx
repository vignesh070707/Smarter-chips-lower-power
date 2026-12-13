import React from 'react';
import { Gamepad2, Flame, ShieldCheck, AlertTriangle } from 'lucide-react';
import KpiCard from '../components/KpiCard';
import { LiveLineChart } from '../components/Charts';
import { formatSensorValue } from '../services/api';

export default function GamingPage({ telemetry, ai, history, onSelectMode, onPreviewPower }) {
  const sens = telemetry?.sensor_status || {};
  const det = ai?.detection || {};
  const isSim = telemetry?.source === 'simulation';
  const labels = history.map((r) => new Date(r.timestamp).toLocaleTimeString([], { hour12: false }));

  const bgApps = det.background_heavy_apps || [];
  const gamingRecs = (ai?.recommendations || []).length
    ? ai.recommendations
    : ['Gaming workload detected. Performance-oriented power profile recommended.'];

  return (
    <div className="space-y-6">
      <div className="tech-card flex flex-wrap items-center justify-between gap-4 border-indigo-400/35 bg-gradient-to-r from-[#0e1538] to-[#0a132c]">
        <div className="flex items-center gap-3">
          <div className="w-11 h-11 rounded-xl bg-indigo-500/20 border border-indigo-400/50 grid place-items-center text-indigo-300">
            <Gamepad2 className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-lg font-extrabold text-white m-0">Gaming Performance Dashboard</h2>
            <p className="text-xs text-indigo-200 m-0">
              Active Game / Workload: <strong>{det.detected_games?.[0] || det.active_app || 'Monitoring...'}</strong>
            </p>
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={() => onSelectMode('GAMING MODE')} className="btn-tech border-indigo-400/50 bg-indigo-500/20 text-indigo-200">
            Activate GAMING MODE
          </button>
          <button onClick={() => onPreviewPower('GAMING MODE')} className="btn-tech btn-green">
            <ShieldCheck className="w-4 h-4" />
            Preview &amp; Apply OS Profile
          </button>
        </div>
      </div>

      {/* 10 Required Gaming Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-5 gap-4">
        <KpiCard label="CPU Usage" value={formatSensorValue(telemetry?.cpu_usage_pct, '%', 1, sens.cpu_usage)} status={sens.cpu_usage} accentClass="text-cyan-300" progressPct={telemetry?.cpu_usage_pct} />
        <KpiCard label="GPU Usage" value={formatSensorValue(telemetry?.gpu_usage_pct, '%', 1, sens.gpu_usage)} status={sens.gpu_usage} accentClass="text-indigo-300" progressPct={telemetry?.gpu_usage_pct} />
        <KpiCard label="CPU Temperature" value={formatSensorValue(telemetry?.cpu_temp_c, '°C', 1, sens.cpu_temp)} status={sens.cpu_temp} accentClass="text-amber-300" />
        <KpiCard label="GPU Temperature" value={formatSensorValue(telemetry?.gpu_temp_c, '°C', 1, sens.gpu_temp)} status={sens.gpu_temp} accentClass="text-orange-300" />
        <KpiCard label="CPU Power" value={formatSensorValue(telemetry?.cpu_power_w, 'W', 2, sens.cpu_power)} status={sens.cpu_power} accentClass="text-emerald-300" />
        <KpiCard label="GPU Power" value={formatSensorValue(telemetry?.gpu_power_w, 'W', 2, sens.gpu_power)} status={sens.gpu_power} accentClass="text-emerald-300" />
        <KpiCard label="FPS" value={formatSensorValue(telemetry?.fps, 'FPS', 1, sens.fps)} status={sens.fps} accentClass="text-indigo-300" subtext="PresentMon sensor" />
        <KpiCard label="RAM Usage" value={formatSensorValue(telemetry?.ram_usage_pct, '%', 1, sens.ram)} status={sens.ram} accentClass="text-sky-300" subtext={`${telemetry?.ram_used_gb ?? 0} GB used`} />
        <KpiCard label="Energy Consumption" value={formatSensorValue(telemetry?.energy_wh, 'Wh', 4, isSim ? 'simulated' : 'estimated')} status={isSim ? 'simulated' : 'estimated'} accentClass="text-emerald-400" />
        <KpiCard label="Performance Score" value={`${ai?.performance_score ?? '--'} / 100`} status={isSim ? 'simulated' : 'estimated'} accentClass="text-cyan-300" />
      </div>

      {/* Gaming AI Recommendations + Background Resource Alert */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="tech-card space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-indigo-300">
            <Flame className="w-4 h-4 text-amber-400" />
            <span>AI Gaming Conditions &amp; Thermal Advisor</span>
          </div>
          <ul className="space-y-2 text-xs m-0 p-0 list-none">
            {gamingRecs.map((rec, i) => (
              <li key={i} className="p-3 rounded-xl bg-slate-950/80 border border-indigo-400/25 text-slate-200">
                {rec}
              </li>
            ))}
          </ul>
          <p className="text-[11px] text-slate-400 m-0">
            Safety Guarantee: No overclocking, undervolting, or unsafe hardware modifications are performed.
          </p>
        </div>

        <div className="tech-card space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-amber-300">
            <AlertTriangle className="w-4 h-4" />
            <span>Background Resource Consumers</span>
          </div>
          {bgApps.length === 0 ? (
            <div className="p-4 rounded-xl bg-emerald-950/30 border border-emerald-500/25 text-xs text-emerald-200">
              No heavy background browsers or updaters competing with gaming workload.
            </div>
          ) : (
            <table className="w-full text-xs">
              <thead>
                <tr className="text-slate-400 border-b border-slate-800">
                  <th className="text-left py-2">Process</th>
                  <th className="text-right py-2">CPU %</th>
                  <th className="text-right py-2">RAM %</th>
                </tr>
              </thead>
              <tbody>
                {bgApps.map((p) => (
                  <tr key={p.pid} className="border-b border-slate-800/60">
                    <td className="py-2 text-white font-medium">{p.name}</td>
                    <td className="py-2 text-right mono-num text-amber-300">{p.cpu_pct}%</td>
                    <td className="py-2 text-right mono-num text-slate-300">{p.ram_pct}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      </div>

      {/* Gaming Thermal & GPU History */}
      <div className="tech-card">
        <h3 className="text-sm font-bold text-amber-300 mb-2">CPU &amp; GPU Thermal History (°C)</h3>
        <LiveLineChart
          labels={labels}
          minY={25}
          maxY={100}
          datasets={[
            { label: 'CPU Temp (°C)', data: history.map((r) => r.cpu_temp_c), borderColor: '#f59e0b', tension: 0.3 },
            { label: 'GPU Temp (°C)', data: history.map((r) => r.gpu_temp_c), borderColor: '#ef4444', tension: 0.3 },
          ]}
        />
      </div>
    </div>
  );
}
