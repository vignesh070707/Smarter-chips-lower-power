import React, { useEffect, useState } from 'react';
import { TrendingUp } from 'lucide-react';
import { LiveLineChart } from '../components/Charts';
import { apiRequest, modeStyle } from '../services/api';

export default function PredictionsPage({ ai }) {
  const [data, setData] = useState({ predictions: [], ml_metadata: {} });

  useEffect(() => {
    apiRequest('/api/predictions').then(setData).catch(() => {});
  }, [ai?.prediction?.predicted_power_w]);

  const pred = ai?.prediction || {};
  const list = data.predictions || [];
  const labels = list.map((p) => new Date(p.timestamp).toLocaleTimeString([], { hour12: false }));

  return (
    <div className="space-y-6">
      <div className="tech-card flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-lg font-extrabold text-white m-0 flex items-center gap-2">
            <TrendingUp className="w-5 h-5 text-cyan-400" />
            Predictive AI Forecasting
          </h2>
          <p className="text-xs text-slate-400 m-0 mt-0.5">
            Next-interval CPU/GPU workload, expected power draw, thermal trend, and overheating risk
          </p>
        </div>
        <span className="text-xs px-3 py-1 rounded-full bg-cyan-500/15 text-cyan-300 border border-cyan-500/35">
          Model Source: {pred.model_source || data.ml_metadata?.dataset_source || 'synthetic_bootstrap'}
        </span>
      </div>

      {/* 6 Required Predictive Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
        <div className="tech-card">
          <div className="text-xs text-slate-400">Predicted Next CPU Workload</div>
          <div className="mono-num text-2xl font-bold text-cyan-300 mt-1">{pred.predicted_cpu_pct ?? '--'} %</div>
          <div className="text-[11px] text-slate-400 mt-1">Confidence: {pred.confidence_pct ?? '--'}%</div>
        </div>
        <div className="tech-card">
          <div className="text-xs text-slate-400">Predicted Next GPU Workload</div>
          <div className="mono-num text-2xl font-bold text-indigo-300 mt-1">{pred.predicted_gpu_pct ?? '--'} %</div>
          <div className="text-[11px] text-slate-400 mt-1">RandomForestRegressor</div>
        </div>
        <div className="tech-card">
          <div className="text-xs text-slate-400">Expected Power Consumption</div>
          <div className="mono-num text-2xl font-bold text-emerald-400 mt-1">{pred.predicted_power_w ?? '--'} W</div>
          <div className="text-[11px] text-slate-400 mt-1">Confidence: {pred.confidence_pct ?? '--'}%</div>
        </div>
        <div className="tech-card">
          <div className="text-xs text-slate-400">Temperature Trend</div>
          <div className="text-xl font-bold text-amber-300 mt-1">{pred.temp_trend || '--'}</div>
        </div>
        <div className="tech-card">
          <div className="text-xs text-slate-400">Overheating Risk</div>
          <div className={`text-xl font-bold mt-1 ${pred.overheating_risk === 'High' ? 'text-red-400' : pred.overheating_risk === 'Elevated' ? 'text-amber-300' : 'text-emerald-400'}`}>
            {pred.overheating_risk || '--'}
          </div>
        </div>
        <div className="tech-card">
          <div className="text-xs text-slate-400">AI Recommended Operating Mode</div>
          <div className="mt-2">
            <span className={`px-3 py-1 rounded-lg text-xs font-bold border ${modeStyle(pred.recommended_mode)}`}>
              {pred.recommended_mode || '--'}
            </span>
          </div>
        </div>
      </div>

      <div className="tech-card">
        <h3 className="text-sm font-bold text-cyan-300 mb-2">Predicted CPU, GPU &amp; Power Trajectory</h3>
        <LiveLineChart
          labels={labels}
          datasets={[
            { label: 'Pred CPU (%)', data: list.map((p) => p.predicted_cpu_pct), borderColor: '#00d4ff', tension: 0.3 },
            { label: 'Pred GPU (%)', data: list.map((p) => p.predicted_gpu_pct), borderColor: '#818cf8', tension: 0.3 },
            { label: 'Pred Power (W)', data: list.map((p) => p.predicted_power_w), borderColor: '#10b981', tension: 0.3 },
          ]}
        />
      </div>
    </div>
  );
}
