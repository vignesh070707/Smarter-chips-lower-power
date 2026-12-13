import React, { useEffect, useState } from 'react';
import { BarChart3, Download } from 'lucide-react';
import { LiveLineChart, ComparisonBarChart } from '../components/Charts';
import { apiRequest } from '../services/api';

const WINDOWS = [
  { id: '1m', label: 'Last minute' },
  { id: '5m', label: 'Last 5 minutes' },
  { id: '30m', label: 'Last 30 minutes' },
  { id: '1h', label: 'Last hour' },
];

export default function AnalyticsPage() {
  const [windowFilter, setWindowFilter] = useState('30m');
  const [sourceFilter, setSourceFilter] = useState('all');
  const [data, setData] = useState(null);

  async function fetchAnalytics(w = windowFilter, s = sourceFilter) {
    const res = await apiRequest(`/api/analytics?window=${w}&source=${s}`);
    setData(res);
  }

  useEffect(() => {
    fetchAnalytics();
  }, [windowFilter, sourceFilter]);

  const a = data?.analytics || {};
  const hist = data?.history || [];
  const modes = a.mode_comparison || [];
  const labels = hist.map((r) => new Date(r.timestamp).toLocaleTimeString([], { hour12: false }));

  const gamingAvg = modes.find((m) => m.mode === 'GAMING MODE')?.avg_power_w || 0;
  const codingAvg = modes.find((m) => m.mode === 'CODING MODE')?.avg_power_w || 0;

  return (
    <div className="space-y-6">
      <div className="tech-card flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-extrabold text-white m-0 flex items-center gap-2">
            <BarChart3 className="w-5 h-5 text-emerald-400" />
            Energy Analytics &amp; Mode Comparison
          </h2>
          <p className="text-xs text-slate-400 m-0 mt-0.5">
            Energy (Wh) = Power (W) × Time (s) / 3600 • Energy Savings (%) = ((Baseline − Optimized) / Baseline) × 100
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {WINDOWS.map((w) => (
            <button
              key={w.id}
              onClick={() => setWindowFilter(w.id)}
              className={`btn-tech ${windowFilter === w.id ? 'border-cyan-400 bg-cyan-500/20 text-white' : ''}`}
            >
              {w.label}
            </button>
          ))}
          <select
            value={sourceFilter}
            onChange={(e) => setSourceFilter(e.target.value)}
            className="bg-slate-900 border border-cyan-400/30 rounded-xl px-3 py-2 text-xs text-slate-100"
          >
            <option value="all">All Sources</option>
            <option value="hardware">Real Hardware Only</option>
            <option value="simulation">Simulation Only</option>
          </select>
          <a href={`/api/history/export.csv?window=${windowFilter}&source=${sourceFilter}`} className="btn-tech btn-green">
            <Download className="w-3.5 h-3.5" />
            Export CSV
          </a>
        </div>
      </div>

      {/* Aggregate Efficiency Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        <div className="tech-card">
          <div className="text-xs text-slate-400">Power Before Optimization</div>
          <div className="mono-num text-2xl font-bold text-amber-300 mt-1">{a.avg_baseline_power_w ?? 0} W</div>
        </div>
        <div className="tech-card">
          <div className="text-xs text-slate-400">Power After Optimization</div>
          <div className="mono-num text-2xl font-bold text-emerald-400 mt-1">{a.avg_optimized_power_w ?? 0} W</div>
        </div>
        <div className="tech-card">
          <div className="text-xs text-slate-400">Energy Saved (%)</div>
          <div className="mono-num text-2xl font-bold text-emerald-300 mt-1">{a.overall_energy_saved_pct ?? 0}%</div>
        </div>
        <div className="tech-card">
          <div className="text-xs text-slate-400">Avg Efficiency / Perf</div>
          <div className="mono-num text-2xl font-bold text-cyan-300 mt-1">{a.avg_efficiency_pct ?? 0}%</div>
          <div className="text-[11px] text-slate-400">Perf Score: {a.avg_performance_score ?? 0}/100</div>
        </div>
        <div className="tech-card">
          <div className="text-xs text-slate-400">Session Energy / Avg Temp</div>
          <div className="mono-num text-2xl font-bold text-white mt-1">{a.session_energy_wh ?? 0} Wh</div>
          <div className="text-[11px] text-slate-400">Avg Temp: {a.avg_temp_c ? `${a.avg_temp_c} °C` : 'Unavailable'}</div>
        </div>
      </div>

      {/* Required Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
        <div className="tech-card">
          <h3 className="text-sm font-bold text-cyan-300 mb-2">Power Consumption History: Baseline vs Optimized (W)</h3>
          <LiveLineChart
            labels={labels}
            datasets={[
              { label: 'Baseline Power (W)', data: hist.map((r) => r.baseline_power_w), borderColor: '#f59e0b', borderDash: [5, 4], tension: 0.3 },
              { label: 'Optimized Power (W)', data: hist.map((r) => r.total_power_w), borderColor: '#10b981', backgroundColor: 'rgba(16,185,129,0.16)', fill: true, tension: 0.3 },
            ]}
          />
        </div>
        <div className="tech-card">
          <h3 className="text-sm font-bold text-cyan-300 mb-2">Predicted vs Actual Power Consumption (W)</h3>
          <LiveLineChart
            labels={labels}
            datasets={[
              { label: 'Actual / Est. Power (W)', data: hist.map((r) => r.total_power_w), borderColor: '#10b981', tension: 0.3 },
              { label: 'AI Predicted Power (W)', data: hist.map((r) => r.predicted_power_w), borderColor: '#00d4ff', borderDash: [4, 4], tension: 0.3 },
            ]}
          />
        </div>
        <div className="tech-card">
          <h3 className="text-sm font-bold text-indigo-300 mb-2">Gaming vs Coding Power Comparison (W)</h3>
          <ComparisonBarChart
            labels={['GAMING MODE', 'CODING MODE']}
            datasets={[
              {
                label: 'Average Power (W)',
                data: [gamingAvg, codingAvg],
                backgroundColor: ['#6366f1', '#00d4ff'],
                borderRadius: 8,
              },
            ]}
          />
        </div>
        <div className="tech-card">
          <h3 className="text-sm font-bold text-emerald-300 mb-2">Energy Savings Comparison Across Modes (%)</h3>
          <ComparisonBarChart
            labels={modes.map((m) => m.mode)}
            datasets={[
              {
                label: 'Avg Energy Saved (%)',
                data: modes.map((m) => m.avg_saved_pct),
                backgroundColor: ['#10b981', '#00d4ff', '#38bdf8', '#6366f1'],
                borderRadius: 8,
              },
            ]}
          />
        </div>
        <div className="tech-card lg:col-span-2">
          <h3 className="text-sm font-bold text-sky-300 mb-2">RAM Utilization History (%)</h3>
          <LiveLineChart
            labels={labels}
            minY={0}
            maxY={100}
            datasets={[
              { label: 'RAM Usage (%)', data: hist.map((r) => r.ram_usage_pct), borderColor: '#38bdf8', backgroundColor: 'rgba(56,189,248,0.14)', fill: true, tension: 0.3 },
            ]}
          />
        </div>
      </div>
    </div>
  );
}
