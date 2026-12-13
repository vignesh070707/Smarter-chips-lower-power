import React from 'react';

const STATUS_STYLES = {
  measured: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
  estimated: 'bg-amber-500/15 text-amber-300 border-amber-500/35',
  simulated: 'bg-cyan-500/15 text-cyan-300 border-cyan-500/35',
  unavailable: 'bg-slate-800 text-slate-400 border-slate-700',
};

const STATUS_LABELS = {
  measured: 'Measured',
  estimated: 'Estimated',
  simulated: 'Simulated',
  unavailable: 'Unavailable',
};

export default function KpiCard({
  label,
  value,
  subtext,
  status = 'measured',
  accentClass = 'text-white',
  progressPct = null,
}) {
  const isUnavailable = value === 'Sensor unavailable' || status === 'unavailable';
  return (
    <div className="tech-card relative overflow-hidden flex flex-col justify-between">
      <div className="absolute inset-x-0 top-0 h-0.5 bg-gradient-to-r from-transparent via-cyan-400/70 to-emerald-400/70" />
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <span className="text-xs font-medium text-slate-400">{label}</span>
        <span className={`text-[10px] px-1.5 py-0.5 rounded border font-semibold uppercase ${STATUS_STYLES[status] || STATUS_STYLES.measured}`}>
          {STATUS_LABELS[status] || status}
        </span>
      </div>

      <div className={`mono-num font-bold tracking-tight ${isUnavailable ? 'text-sm text-slate-400 py-1' : `text-2xl ${accentClass}`}`}>
        {value}
      </div>

      {progressPct !== null && !isUnavailable && (
        <div className="w-full h-1.5 rounded-full bg-slate-800 overflow-hidden mt-2">
          <div
            className="h-full bg-gradient-to-r from-cyan-400 to-emerald-400 transition-all duration-300"
            style={{ width: `${Math.min(100, Math.max(0, Number(progressPct)))}%` }}
          />
        </div>
      )}

      {subtext && <div className="text-[11px] text-slate-400 mt-1.5">{subtext}</div>}
    </div>
  );
}
