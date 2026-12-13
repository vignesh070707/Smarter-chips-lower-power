import React, { useEffect, useState } from 'react';
import { BrainCircuit, RefreshCw, RotateCcw, ShieldCheck } from 'lucide-react';
import { ComparisonBarChart } from '../components/Charts';
import { apiRequest } from '../services/api';

export default function OptimizationPage({
  ai,
  settings,
  onSelectMode,
  onToggleAi,
  onToggleAuto,
  onPreviewPower,
  onRestoreOriginal,
  onNotify,
}) {
  const [pipeline, setPipeline] = useState(null);
  const [retraining, setRetraining] = useState(false);

  async function loadPipeline() {
    const res = await apiRequest('/api/ai/pipeline');
    setPipeline(res);
  }

  useEffect(() => {
    loadPipeline().catch(() => {});
  }, []);

  async function handleRetrain() {
    setRetraining(true);
    try {
      const res = await apiRequest('/api/ai/retrain?prefer_real=true', { method: 'POST' });
      setPipeline((prev) => ({ ...(prev || {}), metadata: res.metadata }));
      onNotify(res.message, 'success');
    } finally {
      setRetraining(false);
    }
  }

  const meta = pipeline?.metadata || {};
  const fi = meta.feature_importances_pct || {};

  return (
    <div className="space-y-6">
      <div className="tech-card flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="text-lg font-extrabold text-white m-0 flex items-center gap-2">
            <BrainCircuit className="w-5 h-5 text-cyan-400" />
            AI Power Optimization &amp; Safe OS Control
          </h2>
          <p className="text-xs text-slate-400 m-0 mt-0.5">
            Random Forest Regression training pipeline + 4 safe Windows operating profiles
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <button onClick={onToggleAi} className={`btn-tech ${settings?.ai_enabled ? 'btn-green' : 'btn-warn'}`}>
            AI Optimization: {settings?.ai_enabled ? 'ON' : 'OFF'}
          </button>
          <button onClick={onToggleAuto} className="btn-tech">
            Auto Detection: {settings?.auto_detection ? 'ON' : 'OFF'}
          </button>
          <button onClick={onRestoreOriginal} className="btn-tech btn-warn">
            <RotateCcw className="w-3.5 h-3.5" />
            Restore Original Power Profile
          </button>
        </div>
      </div>

      {/* 4 Operating Profiles with Preview -> Confirm -> Apply */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        {[
          {
            mode: 'GAMING MODE',
            desc: 'Performance-oriented profile preserving GPU/CPU throughput, monitoring thermals, and flagging background apps.',
            border: 'border-indigo-400/40',
          },
          {
            mode: 'CODING MODE',
            desc: 'Energy-efficient IDE profile maintaining compilation bursts while curbing unnecessary GPU & idle power.',
            border: 'border-cyan-400/40',
          },
          {
            mode: 'BALANCED MODE',
            desc: 'Dynamic everyday balance between system responsiveness and energy conservation.',
            border: 'border-sky-400/40',
          },
          {
            mode: 'POWER SAVER MODE',
            desc: 'Maximizes battery life and reduces background energy consumption while preserving essential tasks.',
            border: 'border-emerald-400/40',
          },
        ].map((p) => {
          const isCurrent = ai?.active_mode === p.mode;
          return (
            <div key={p.mode} className={`tech-card flex flex-col justify-between ${isCurrent ? p.border : ''}`}>
              <div>
                <div className="flex items-center justify-between mb-2">
                  <span className="font-bold text-sm text-white">{p.mode}</span>
                  {isCurrent && (
                    <span className="text-[10px] px-2 py-0.5 rounded bg-cyan-500/20 text-cyan-300 border border-cyan-400/40 font-bold">
                      ACTIVE
                    </span>
                  )}
                </div>
                <p className="text-xs text-slate-300 leading-relaxed">{p.desc}</p>
              </div>
              <div className="flex gap-2 mt-3">
                <button onClick={() => onSelectMode(p.mode)} className="btn-tech flex-1">
                  Select Mode
                </button>
                <button onClick={() => onPreviewPower(p.mode)} className="btn-tech btn-green">
                  <ShieldCheck className="w-3.5 h-3.5" />
                  Preview OS
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* ML Training Pipeline Details */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <div className="tech-card space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-sm font-bold text-cyan-300 m-0">ML Pipeline Diagnostics</h3>
            <button onClick={handleRetrain} className="btn-tech" disabled={retraining}>
              <RefreshCw className={`w-3.5 h-3.5 ${retraining ? 'animate-spin' : ''}`} />
              {retraining ? 'Training...' : 'Retrain RF'}
            </button>
          </div>
          <div className="space-y-2 text-xs">
            <div className="p-2.5 rounded-xl bg-slate-950/75 border border-slate-800">
              <div className="text-slate-400">Algorithm</div>
              <div className="text-white font-semibold">{meta.algorithm || 'RandomForestRegressor'}</div>
            </div>
            <div className="p-2.5 rounded-xl bg-slate-950/75 border border-slate-800">
              <div className="text-slate-400">Training Dataset Source</div>
              <div className="text-amber-300 font-semibold">{meta.dataset_source || 'synthetic_bootstrap'}</div>
              <div className="text-[11px] text-slate-400 mt-1">{meta.limitations}</div>
            </div>
            <div className="grid grid-cols-3 gap-2 text-center">
              <div className="p-2 rounded-xl bg-slate-950/80 border border-emerald-500/30">
                <div className="text-[10px] text-slate-400">R² Score</div>
                <div className="mono-num font-bold text-emerald-400">{meta.power_metrics?.r2_score ?? '--'}</div>
              </div>
              <div className="p-2 rounded-xl bg-slate-950/80 border border-cyan-500/30">
                <div className="text-[10px] text-slate-400">Power MAE</div>
                <div className="mono-num font-bold text-cyan-300">{meta.power_metrics?.mae_watts ?? '--'} W</div>
              </div>
              <div className="p-2 rounded-xl bg-slate-950/80 border border-slate-700">
                <div className="text-[10px] text-slate-400">Train Rows</div>
                <div className="mono-num font-bold text-white">{meta.training_rows ?? '--'}</div>
              </div>
            </div>
          </div>
        </div>

        <div className="tech-card lg:col-span-2">
          <h3 className="text-sm font-bold text-cyan-300 mb-2">Random Forest Feature Importance (%)</h3>
          <ComparisonBarChart
            horizontal
            labels={Object.keys(fi)}
            datasets={[
              {
                label: 'Feature Importance (%)',
                data: Object.values(fi),
                backgroundColor: '#00d4ff',
                borderRadius: 6,
              },
            ]}
          />
        </div>
      </div>
    </div>
  );
}
