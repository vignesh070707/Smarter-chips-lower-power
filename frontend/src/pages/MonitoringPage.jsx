import React from 'react';
import { Cpu, HardDrive, Activity } from 'lucide-react';
import KpiCard from '../components/KpiCard';
import { formatSensorValue } from '../services/api';

export default function MonitoringPage({ telemetry }) {
  const sens = telemetry?.sensor_status || {};
  const cores = telemetry?.cpu_per_core_pct || [];
  const procs = telemetry?.processes || [];
  const fans = telemetry?.fans_rpm || [];
  const sysTemps = telemetry?.system_temps || [];

  return (
    <div className="space-y-6">
      <div className="tech-card flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-extrabold text-white m-0 flex items-center gap-2">
            <Cpu className="w-5 h-5 text-cyan-400" />
            Hardware &amp; Sensor Telemetry Matrix
          </h2>
          <p className="text-xs text-slate-400 m-0 mt-0.5">
            OS: <strong className="text-slate-200">{telemetry?.os_info || 'Detecting...'}</strong> • Source:{' '}
            <strong className="text-cyan-300">{telemetry?.source || '--'}</strong>
          </p>
        </div>
        <span className="text-xs text-slate-400">
          Every sensor clearly distinguishes <strong className="text-emerald-300">Measured</strong>,{' '}
          <strong className="text-amber-300">Estimated</strong>, or{' '}
          <strong className="text-slate-300">Sensor unavailable</strong>.
        </span>
      </div>

      {/* Detailed Hardware Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard label="CPU Clock Frequency" value={formatSensorValue(telemetry?.cpu_clock_mhz, 'MHz', 0, sens.cpu_clock)} status={sens.cpu_clock} accentClass="text-cyan-300" subtext={`${telemetry?.cpu_logical_cores ?? '--'} logical cores`} />
        <KpiCard label="GPU Clock & Memory" value={formatSensorValue(telemetry?.gpu_clock_mhz, 'MHz', 0, sens.gpu_clock)} status={sens.gpu_clock} accentClass="text-indigo-300" subtext={telemetry?.gpu_mem_pct != null ? `VRAM: ${telemetry.gpu_mem_used_mb}/${telemetry.gpu_mem_total_mb} MB (${telemetry.gpu_mem_pct}%)` : 'GPU VRAM unavailable'} />
        <KpiCard label="RAM Breakdown" value={`${telemetry?.ram_used_gb ?? 0} / ${telemetry?.ram_total_gb ?? 0} GB`} status={sens.ram} accentClass="text-sky-300" subtext={`Available: ${telemetry?.ram_available_gb ?? 0} GB (${telemetry?.ram_usage_pct ?? 0}%)`} />
        <KpiCard label="Fan RPM / Cooling" value={fans.length ? `${fans[0].rpm} RPM` : 'Sensor unavailable'} status={sens.fans_rpm} accentClass="text-emerald-300" subtext={sysTemps.length ? `${sysTemps[0].name}: ${sysTemps[0].temp_c}°C` : 'System temp sensor N/A'} />
      </div>

      {/* Per-Core CPU Utilization + Sensor Provenance */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="tech-card space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-cyan-300">
            <Activity className="w-4 h-4" />
            <span>CPU Per-Core Utilization ({cores.length} cores)</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {cores.map((pct, idx) => (
              <div key={idx} className="p-2.5 rounded-xl bg-slate-950/75 border border-slate-800">
                <div className="flex justify-between text-xs mb-1">
                  <span className="text-slate-400">Core {idx}</span>
                  <span className="mono-num text-cyan-300 font-bold">{pct}%</span>
                </div>
                <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden">
                  <div className="h-full bg-cyan-400 transition-all duration-300" style={{ width: `${Math.min(100, pct)}%` }} />
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="tech-card space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-emerald-300">
            <HardDrive className="w-4 h-4" />
            <span>Sensor Provenance &amp; Availability</span>
          </div>
          <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 text-xs">
            {Object.entries(sens).map(([k, v]) => (
              <div key={k} className="flex items-center justify-between p-2 rounded-lg bg-slate-950/75 border border-slate-800">
                <span className="text-slate-300 truncate">{k}</span>
                <span
                  className={`text-[10px] font-bold uppercase ${
                    v === 'measured'
                      ? 'text-emerald-400'
                      : v === 'estimated'
                      ? 'text-amber-300'
                      : v === 'simulated'
                      ? 'text-cyan-300'
                      : 'text-slate-500'
                  }`}
                >
                  {v}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Live Running Processes */}
      <div className="tech-card overflow-x-auto">
        <h3 className="text-sm font-bold text-white mb-3">Active Running Applications &amp; Processes</h3>
        <table className="w-full text-xs">
          <thead>
            <tr className="text-cyan-300 border-b border-slate-800">
              <th className="text-left py-2 px-3">PID</th>
              <th className="text-left py-2 px-3">Process Name</th>
              <th className="text-right py-2 px-3">CPU %</th>
              <th className="text-right py-2 px-3">RAM %</th>
            </tr>
          </thead>
          <tbody>
            {procs.map((p) => (
              <tr key={p.pid} className="border-b border-slate-800/60 hover:bg-cyan-500/5">
                <td className="py-2 px-3 mono-num text-slate-400">{p.pid}</td>
                <td className="py-2 px-3 font-medium text-white">{p.name}</td>
                <td className="py-2 px-3 text-right mono-num text-cyan-300">{p.cpu_pct}%</td>
                <td className="py-2 px-3 text-right mono-num text-slate-300">{p.ram_pct}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
