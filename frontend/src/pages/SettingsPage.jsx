import React, { useEffect, useState } from 'react';
import { Settings as SettingsIcon, RotateCcw, Save } from 'lucide-react';
import { apiRequest } from '../services/api';

export default function SettingsPage({ settings, powerSchemes, onSaveSettings, onRestoreOriginal }) {
  const [form, setForm] = useState(null);
  const [gamingText, setGamingText] = useState('');
  const [codingText, setCodingText] = useState('');

  useEffect(() => {
    if (!settings) return;
    setForm({ ...settings });
    setGamingText((settings.gaming_apps || []).join(', '));
    setCodingText((settings.coding_apps || []).join(', '));
  }, [settings]);

  if (!form) return null;

  function handleSubmit(e) {
    e.preventDefault();
    onSaveSettings({
      auto_detection: form.auto_detection,
      manual_mode: form.manual_mode,
      ai_enabled: form.ai_enabled,
      simulation_mode: form.simulation_mode,
      simulation_scenario: form.simulation_scenario,
      refresh_interval_ms: Number(form.refresh_interval_ms),
      temp_warning_c: Number(form.temp_warning_c),
      lhm_url: form.lhm_url,
      presentmon_csv: form.presentmon_csv,
      enable_wmi_fallback: form.enable_wmi_fallback,
      gaming_apps: gamingText.split(',').map((s) => s.trim()).filter(Boolean),
      coding_apps: codingText.split(',').map((s) => s.trim()).filter(Boolean),
    });
  }

  return (
    <form onSubmit={handleSubmit} className="tech-card max-w-4xl space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-lg font-extrabold text-white m-0 flex items-center gap-2">
          <SettingsIcon className="w-5 h-5 text-cyan-400" />
          System Settings &amp; Application Preferences
        </h2>
        <button type="button" onClick={onRestoreOriginal} className="btn-tech btn-warn">
          <RotateCcw className="w-3.5 h-3.5" />
          Restore Original Power Profile
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
        <label className="flex items-center gap-2 p-3 rounded-xl bg-slate-950/75 border border-slate-800 cursor-pointer">
          <input type="checkbox" checked={form.auto_detection} onChange={(e) => setForm({ ...form, auto_detection: e.target.checked })} className="accent-cyan-400" />
          <span>Automatic Mode Detection (Multi-Signal)</span>
        </label>
        <label className="flex items-center gap-2 p-3 rounded-xl bg-slate-950/75 border border-slate-800 cursor-pointer">
          <input type="checkbox" checked={form.ai_enabled} onChange={(e) => setForm({ ...form, ai_enabled: e.target.checked })} className="accent-emerald-400" />
          <span>Enable AI Power Optimization Engine</span>
        </label>
        <label className="flex items-center gap-2 p-3 rounded-xl bg-slate-950/75 border border-slate-800 cursor-pointer">
          <input type="checkbox" checked={form.simulation_mode} onChange={(e) => setForm({ ...form, simulation_mode: e.target.checked })} className="accent-amber-400" />
          <span>Software Simulation Mode (Separate from Real Hardware)</span>
        </label>
        <label className="flex items-center gap-2 p-3 rounded-xl bg-slate-950/75 border border-slate-800 cursor-pointer">
          <input type="checkbox" checked={form.enable_wmi_fallback} onChange={(e) => setForm({ ...form, enable_wmi_fallback: e.target.checked })} className="accent-cyan-400" />
          <span>Windows WMI Thermal Zone Fallback</span>
        </label>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div>
          <label className="block text-xs text-slate-300 mb-1">Manual Mode Override</label>
          <select value={form.manual_mode} onChange={(e) => setForm({ ...form, manual_mode: e.target.value })} className="tech-input">
            <option value="GAMING MODE">GAMING MODE</option>
            <option value="CODING MODE">CODING MODE</option>
            <option value="BALANCED MODE">BALANCED MODE</option>
            <option value="POWER SAVER MODE">POWER SAVER MODE</option>
          </select>
        </div>
        <div>
          <label className="block text-xs text-slate-300 mb-1">Refresh Interval (ms)</label>
          <input type="number" min={800} max={10000} step={100} value={form.refresh_interval_ms} onChange={(e) => setForm({ ...form, refresh_interval_ms: e.target.value })} className="tech-input mono-num" />
        </div>
        <div>
          <label className="block text-xs text-slate-300 mb-1">Temperature Warning Threshold (°C)</label>
          <input type="number" min={50} max={100} step={1} value={form.temp_warning_c} onChange={(e) => setForm({ ...form, temp_warning_c: e.target.value })} className="tech-input mono-num" />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs text-slate-300 mb-1">LibreHardwareMonitor HTTP JSON URL (Optional)</label>
          <input type="text" value={form.lhm_url} onChange={(e) => setForm({ ...form, lhm_url: e.target.value })} className="tech-input mono-num" />
        </div>
        <div>
          <label className="block text-xs text-slate-300 mb-1">PresentMon FPS CSV Path (Optional)</label>
          <input type="text" value={form.presentmon_csv} onChange={(e) => setForm({ ...form, presentmon_csv: e.target.value })} placeholder="C:\PresentMon\capture.csv" className="tech-input mono-num" />
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div>
          <label className="block text-xs text-slate-300 mb-1">Gaming Process Preferences (comma-separated)</label>
          <textarea rows={3} value={gamingText} onChange={(e) => setGamingText(e.target.value)} className="tech-input text-xs" />
        </div>
        <div>
          <label className="block text-xs text-slate-300 mb-1">Coding / IDE / Compiler Preferences (comma-separated)</label>
          <textarea rows={3} value={codingText} onChange={(e) => setCodingText(e.target.value)} className="tech-input text-xs" />
        </div>
      </div>

      <div className="p-3 rounded-xl bg-slate-950/80 border border-slate-800 text-xs text-slate-300 flex flex-wrap justify-between gap-2">
        <span>Active OS Power Plan: <strong className="text-white">{powerSchemes?.active_name || 'Unavailable'}</strong></span>
        <span>Captured Original GUID: <strong className="mono-num text-cyan-300">{form.original_power_scheme_guid || 'None'}</strong></span>
      </div>

      <button type="submit" className="btn-tech btn-green">
        <Save className="w-4 h-4" />
        Save Settings to SQLite
      </button>
    </form>
  );
}
