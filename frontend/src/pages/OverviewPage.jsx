import React from 'react';
import { Sparkles, ShieldCheck, Activity } from 'lucide-react';
import KpiCard from '../components/KpiCard';
import { LiveLineChart } from '../components/Charts';
import { formatSensorValue, modeStyle } from '../services/api';

export default function OverviewPage({
  telemetry,
  ai,
  history,
  settings,
  powerSchemes,
  onSelectMode,
  onToggleAuto,
  onToggleAi,
  onPreviewPower,
}) {
  const sens = telemetry?.sensor_status || {};
  const det = ai?.detection || {};
  const pred = ai?.prediction || {};
  const isSim = telemetry?.source === 'simulation';

  const labels = (history || []).map((r) => new Date(r.timestamp).toLocaleTimeString([], { hour12: false }));

  return (
    <div className="space-y-6">
      {/* Status Banner Strip */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-4">
        <div className="tech-card lg:col-span-7 flex flex-col justify-between gap-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <Activity className="w-4 h-4 text-cyan-400" />
              <span className="text-xs font-bold uppercase tracking-wider text-cyan-300">
                Active Intelligence &amp; Operating Profile
              </span>
            </div>
            <span className={`px-3 py-1 rounded-lg text-xs font-bold border ${modeStyle(ai?.active_mode)}`}>
              {ai?.active_mode || 'BALANCED MODE'}
            </span>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
            <div className="p-2.5 rounded-xl bg-slate-950/75 border border-slate-800">
              <div className="text-slate-400">Detected Workload</div>
              <div className="text-white font-bold mt-0.5">{det.workload_category || '--'}</div>
              <div className="text-[11px] text-cyan-300">{det.confidence_pct || 0}% conf.</div>
            </div>
            <div className="p-2.5 rounded-xl bg-slate-950/75 border border-slate-800">
              <div className="text-slate-400">AI Optimization</div>
              <div className={`font-bold mt-0.5 ${settings?.ai_enabled ? 'text-emerald-400' : 'text-amber-300'}`}>
                {settings?.ai_enabled ? 'ENABLED' : 'PAUSED'}
              </div>
              <div className="text-[11px] text-slate-400">{settings?.auto_detection ? 'Auto Mode ON' : 'Manual Mode'}</div>
            </div>
            <div className="p-2.5 rounded-xl bg-slate-950/75 border border-slate-800">
              <div className="text-slate-400">Sensor Source</div>
              <div className={`font-bold mt-0.5 ${isSim ? 'text-amber-300' : 'text-cyan-300'}`}>
                {isSim ? 'SIMULATION MODE' : 'REAL HARDWARE'}
              </div>
              <div className="text-[11px] text-slate-400 truncate">{telemetry?.os_info || 'Windows'}</div>
            </div>
            <div className="p-2.5 rounded-xl bg-slate-950/75 border border-slate-800">
              <div className="text-slate-400">OS Power Profile</div>
              <div className="text-white font-bold mt-0.5 truncate">{powerSchemes?.active_name || 'Unavailable'}</div>
              <div className="text-[11px] text-emerald-300">{ai?.energy_saved_pct ?? 0}% est. saved</div>
            </div>
          </div>

          <div className="flex flex-wrap gap-2 pt-1">
            <button onClick={onToggleAuto} className={`btn-tech ${settings?.auto_detection ? 'border-cyan-400 bg-cyan-500/20 text-white' : ''}`}>
              Auto Detect: {settings?.auto_detection ? 'ON' : 'OFF'}
            </button>
            <button onClick={onToggleAi} className={`btn-tech ${settings?.ai_enabled ? 'btn-green' : 'btn-warn'}`}>
              AI Engine: {settings?.ai_enabled ? 'ON' : 'OFF'}
            </button>
            {['GAMING MODE', 'CODING MODE', 'BALANCED MODE', 'POWER SAVER MODE'].map((m) => (
              <button
                key={m}
                onClick={() => onSelectMode(m)}
                className={`btn-tech ${!settings?.auto_detection && settings?.manual_mode === m ? 'border-cyan-400 bg-cyan-500/25 text-white' : ''}`}
              >
                {m.replace(' MODE', '')}
              </button>
            ))}
            <button onClick={() => onPreviewPower(ai?.active_mode || 'BALANCED MODE')} className="btn-tech btn-green">
              <ShieldCheck className="w-3.5 h-3.5" />
              Preview OS Apply
            </button>
          </div>
        </div>

        {/* AI Recommendation Card */}
        <div className="tech-card lg:col-span-5 flex flex-col justify-between border-cyan-400/35 bg-gradient-to-br from-[#0b1634] to-[#081b28]">
          <div>
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center gap-2 text-cyan-300 font-bold text-sm">
                <Sparkles className="w-4 h-4" />
                <span>AI Live Recommendation</span>
              </div>
              <span className="text-[11px] px-2 py-0.5 rounded bg-cyan-500/15 text-cyan-300 border border-cyan-500/30">
                Next Power: {pred.predicted_power_w ?? '--'} W
              </span>
            </div>
            <div className="p-3 rounded-xl bg-slate-950/75 border border-cyan-500/25 text-sm font-semibold text-white mb-2.5">
              {ai?.primary_recommendation || 'Analyzing system workload and power sensors...'}
            </div>
            <p className="text-xs text-slate-300 leading-relaxed m-0">{ai?.rationale}</p>
          </div>

          <div className="flex flex-wrap gap-2 mt-3 pt-2.5 border-t border-slate-800/80 text-[11px] text-slate-400">
            <span>Active App: <strong className="text-slate-200">{det.active_app || '--'}</strong></span>
            <span>•</span>
            <span>Overheat Risk: <strong className="text-amber-300">{pred.overheating_risk || '--'}</strong></span>
          </div>
        </div>
      </div>

      {/* 11 Real-Time Monitoring Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 xl:grid-cols-6 gap-4">
        <KpiCard
          label="CPU Usage"
          value={formatSensorValue(telemetry?.cpu_usage_pct, '%', 1, sens.cpu_usage)}
          status={sens.cpu_usage}
          accentClass="text-cyan-300"
          progressPct={telemetry?.cpu_usage_pct}
          subtext={telemetry?.cpu_clock_mhz ? `${telemetry.cpu_clock_mhz} MHz` : 'Clock unavailable'}
        />
        <KpiCard
          label="GPU Usage"
          value={formatSensorValue(telemetry?.gpu_usage_pct, '%', 1, sens.gpu_usage)}
          status={sens.gpu_usage}
          accentClass="text-indigo-300"
          progressPct={telemetry?.gpu_usage_pct}
          subtext={telemetry?.gpu_name || 'No NVIDIA GPU'}
        />
        <KpiCard
          label="CPU Temperature"
          value={formatSensorValue(telemetry?.cpu_temp_c, '°C', 1, sens.cpu_temp)}
          status={sens.cpu_temp}
          accentClass="text-amber-300"
          subtext={`Warn limit: ${settings?.temp_warning_c ?? 78}°C`}
        />
        <KpiCard
          label="GPU Temperature"
          value={formatSensorValue(telemetry?.gpu_temp_c, '°C', 1, sens.gpu_temp)}
          status={sens.gpu_temp}
          accentClass="text-orange-300"
          subtext={telemetry?.gpu_fan_pct != null ? `Fan: ${telemetry.gpu_fan_pct}%` : 'Fan sensor N/A'}
        />
        <KpiCard
          label="RAM Usage"
          value={formatSensorValue(telemetry?.ram_usage_pct, '%', 1, sens.ram)}
          status={sens.ram}
          accentClass="text-sky-300"
          progressPct={telemetry?.ram_usage_pct}
          subtext={`${telemetry?.ram_used_gb ?? 0} / ${telemetry?.ram_total_gb ?? 0} GB`}
        />
        <KpiCard
          label="CPU Power"
          value={formatSensorValue(telemetry?.cpu_power_w, 'W', 2, sens.cpu_power)}
          status={sens.cpu_power}
          accentClass="text-emerald-300"
          subtext={sens.cpu_power === 'measured' ? 'Direct sensor' : 'Utilization estimate'}
        />
        <KpiCard
          label="GPU Power"
          value={formatSensorValue(telemetry?.gpu_power_w, 'W', 2, sens.gpu_power)}
          status={sens.gpu_power}
          accentClass="text-emerald-300"
          subtext={telemetry?.gpu_clock_mhz ? `${telemetry.gpu_clock_mhz} MHz` : 'NVML power rail'}
        />
        <KpiCard
          label="Total System Power"
          value={formatSensorValue(telemetry?.total_power_w, 'W', 2, sens.total_power)}
          status={sens.total_power}
          accentClass="text-emerald-400"
          subtext={`Baseline: ${ai?.baseline_power_w ?? '--'} W`}
        />
        <KpiCard
          label="Energy Consumption"
          value={formatSensorValue(telemetry?.energy_wh, 'Wh', 4, isSim ? 'simulated' : 'estimated')}
          status={isSim ? 'simulated' : 'estimated'}
          accentClass="text-emerald-300"
          subtext="E = P(W) × t(s) / 3600"
        />
        <KpiCard
          label="Battery Level"
          value={formatSensorValue(telemetry?.battery_pct, '%', 0, sens.battery)}
          status={sens.battery}
          accentClass="text-cyan-200"
          progressPct={telemetry?.battery_pct}
          subtext={telemetry?.charging === true ? 'AC Plugged In' : telemetry?.charging === false ? 'On Battery' : 'Desktop / N/A'}
        />
        <KpiCard
          label="FPS (Frame Rate)"
          value={formatSensorValue(telemetry?.fps, 'FPS', 1, sens.fps)}
          status={sens.fps}
          accentClass="text-indigo-300"
          subtext="PresentMon optional"
        />
        <KpiCard
          label="Performance Score"
          value={`${ai?.performance_score ?? '--'} / 100`}
          status={isSim ? 'simulated' : 'estimated'}
          accentClass="text-cyan-300"
          subtext={`Efficiency: ${ai?.efficiency_pct ?? '--'}%`}
        />
      </div>

      {/* Live Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="tech-card">
          <h3 className="text-sm font-bold text-cyan-300 mb-2">Total System Power: Actual vs Predicted (W)</h3>
          <LiveLineChart
            labels={labels}
            datasets={[
              {
                label: 'Actual / Est. Power (W)',
                data: history.map((r) => r.total_power_w),
                borderColor: '#10b981',
                backgroundColor: 'rgba(16, 185, 129, 0.16)',
                fill: true,
                tension: 0.3,
                pointRadius: 1.5,
              },
              {
                label: 'RF Predicted Power (W)',
                data: history.map((r) => r.predicted_power_w),
                borderColor: '#00d4ff',
                borderDash: [5, 4],
                tension: 0.3,
                pointRadius: 1,
              },
            ]}
          />
        </div>
        <div className="tech-card">
          <h3 className="text-sm font-bold text-cyan-300 mb-2">CPU &amp; GPU Utilization Over Time (%)</h3>
          <LiveLineChart
            labels={labels}
            minY={0}
            maxY={100}
            datasets={[
              {
                label: 'CPU Usage (%)',
                data: history.map((r) => r.cpu_usage_pct),
                borderColor: '#00d4ff',
                backgroundColor: 'rgba(0, 212, 255, 0.12)',
                fill: true,
                tension: 0.3,
                pointRadius: 1.5,
              },
              {
                label: 'GPU Usage (%)',
                data: history.map((r) => r.gpu_usage_pct ?? 0),
                borderColor: '#818cf8',
                tension: 0.3,
                pointRadius: 1.5,
              },
            ]}
          />
        </div>
      </div>
    </div>
  );
}
