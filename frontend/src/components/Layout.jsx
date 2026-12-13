import React, { useState } from 'react';
import {
  LayoutDashboard,
  Gamepad2,
  Code2,
  BrainCircuit,
  Cpu,
  BarChart3,
  TrendingUp,
  Settings,
  BookOpen,
  Download,
  FileSpreadsheet,
  Menu,
  X,
  RotateCcw,
} from 'lucide-react';
import { modeStyle } from '../services/api';

export const NAV_ITEMS = [
  { id: 'overview', label: 'Overview Dashboard', icon: LayoutDashboard },
  { id: 'gaming', label: 'Gaming Mode', icon: Gamepad2 },
  { id: 'coding', label: 'Coding Mode', icon: Code2 },
  { id: 'optimization', label: 'AI Optimization', icon: BrainCircuit },
  { id: 'monitoring', label: 'Hardware Monitoring', icon: Cpu },
  { id: 'analytics', label: 'Energy Analytics', icon: BarChart3 },
  { id: 'predictions', label: 'AI Predictions', icon: TrendingUp },
  { id: 'settings', label: 'Settings', icon: Settings },
  { id: 'about', label: 'About Project', icon: BookOpen },
];

export default function Layout({
  activePage,
  onNavigate,
  telemetry,
  ai,
  settings,
  wsConnected,
  powerSchemes,
  banner,
  onClearBanner,
  onToggleSimulation,
  onScenarioChange,
  onReset,
  children,
}) {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const isSim = Boolean(settings?.simulation_mode || telemetry?.source === 'simulation');
  const activeMode = ai?.active_mode || telemetry?.active_mode || 'BALANCED MODE';

  return (
    <div className="min-h-screen flex text-slate-100">
      {/* Mobile Overlay */}
      {drawerOpen && (
        <div
          className="fixed inset-0 bg-black/60 z-30 lg:hidden"
          onClick={() => setDrawerOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`fixed lg:sticky top-0 left-0 z-40 h-screen w-68 shrink-0 bg-[#060c1d]/95 border-r border-cyan-400/20 backdrop-blur-xl flex flex-col p-4 transition-transform duration-200 ${
          drawerOpen ? 'translate-x-0' : '-translate-x-full lg:translate-x-0'
        }`}
        style={{ width: 272 }}
      >
        <div className="flex items-center justify-between pb-4 mb-4 border-b border-slate-800/80">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-cyan-500/25 to-emerald-500/25 border border-cyan-400/50 grid place-items-center text-cyan-300 shadow-[0_0_18px_rgba(0,212,255,0.22)]">
              <Cpu className="w-5 h-5" />
            </div>
            <div>
              <div className="text-sm font-extrabold tracking-wide text-white leading-tight">SMARTER CHIPS</div>
              <div className="text-[11px] font-semibold text-cyan-400">Lower Power AI v2</div>
            </div>
          </div>
          <button className="lg:hidden text-slate-400 hover:text-white" onClick={() => setDrawerOpen(false)}>
            <X className="w-5 h-5" />
          </button>
        </div>

        <nav className="flex-1 overflow-y-auto space-y-1">
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => {
            const active = activePage === id;
            return (
              <button
                key={id}
                onClick={() => {
                  onNavigate(id);
                  setDrawerOpen(false);
                }}
                className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium border transition text-left ${
                  active
                    ? 'bg-gradient-to-r from-cyan-500/20 to-emerald-500/10 border-cyan-400/45 text-white shadow-[inset_3px_0_0_#00d4ff]'
                    : 'border-transparent text-slate-400 hover:text-white hover:bg-cyan-500/10'
                }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-cyan-300' : ''}`} />
                <span>{label}</span>
              </button>
            );
          })}
        </nav>

        <div className="mt-4 pt-4 border-t border-slate-800/80 space-y-2.5 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-slate-400">Active Mode</span>
            <span className={`px-2 py-0.5 rounded border text-[11px] font-bold ${modeStyle(activeMode)}`}>
              {activeMode}
            </span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-slate-400">OS Plan</span>
            <span className="text-slate-200 font-medium truncate max-w-[140px]">
              {powerSchemes?.active_name || 'Unavailable'}
            </span>
          </div>
          <div className="p-2.5 rounded-xl bg-slate-950/80 border border-slate-800 text-[11px] text-slate-400 leading-relaxed">
            Safe OS power-scheme &amp; AI advisor. Never modifies voltages, BIOS, or overclocking.
          </div>
        </div>
      </aside>

      {/* Main Content */}
      <div className="flex-1 min-w-0 flex flex-col">
        <header className="sticky top-0 z-20 bg-[#050a18]/90 backdrop-blur-xl border-b border-cyan-400/20 px-4 md:px-6 py-3.5 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setDrawerOpen(true)}
              className="lg:hidden btn-tech px-2.5 py-2"
              aria-label="Open Navigation"
            >
              <Menu className="w-4 h-4" />
            </button>
            <div>
              <h1 className="text-base md:text-xl font-extrabold tracking-wide text-white m-0">
                SMARTER CHIPS, LOWER POWER
              </h1>
              <p className="text-[11px] md:text-xs font-semibold tracking-wider text-cyan-300 m-0">
                AI-POWERED INTELLIGENT POWER OPTIMIZATION
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {/* WebSocket Status */}
            <span
              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-bold border ${
                wsConnected
                  ? 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40'
                  : 'bg-amber-500/15 text-amber-300 border-amber-500/40'
              }`}
            >
              <span className="w-2 h-2 rounded-full bg-current animate-pulse" />
              {wsConnected ? 'WS LIVE' : 'POLLING'}
            </span>

            {/* Simulation vs Real Hardware Badge */}
            <button
              onClick={onToggleSimulation}
              title="Click to switch between Real Hardware Monitoring and Software Simulation Mode"
              className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-[11px] font-bold border cursor-pointer transition ${
                isSim
                  ? 'bg-amber-500/20 text-amber-200 border-amber-400/50 hover:bg-amber-500/30'
                  : 'bg-cyan-500/15 text-cyan-200 border-cyan-400/45 hover:bg-cyan-500/25'
              }`}
            >
              {isSim ? 'SIMULATION MODE' : 'REAL HARDWARE'}
            </button>

            {isSim && (
              <select
                aria-label="Simulation Scenario"
                value={settings?.simulation_scenario || 'coding'}
                onChange={(e) => onScenarioChange(e.target.value)}
                className="bg-slate-900 border border-amber-400/40 rounded-xl px-2.5 py-1 text-xs text-amber-200"
              >
                <option value="coding">Sim: Coding IDE</option>
                <option value="coding_compile">Sim: Compilation Burst</option>
                <option value="gaming">Sim: Gaming GPU Load</option>
                <option value="balanced">Sim: General Usage</option>
                <option value="idle">Sim: System Idle</option>
                <option value="thermal_stress">Sim: Thermal Stress</option>
              </select>
            )}

            <button onClick={onReset} className="btn-tech" title="Reset SQLite history and energy counters">
              <RotateCcw className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">Reset</span>
            </button>
            <a href="/api/history/export.csv" className="btn-tech btn-green">
              <FileSpreadsheet className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">CSV</span>
            </a>
            <a href="/download-project.zip" className="btn-tech">
              <Download className="w-3.5 h-3.5" />
              <span className="hidden sm:inline">ZIP</span>
            </a>
          </div>
        </header>

        {banner && (
          <div
            className={`mx-4 md:mx-6 mt-4 px-4 py-2.5 rounded-xl border text-xs flex items-center justify-between ${
              banner.type === 'error'
                ? 'bg-red-950/70 border-red-500/50 text-red-200'
                : banner.type === 'success'
                ? 'bg-emerald-950/70 border-emerald-500/50 text-emerald-200'
                : 'bg-cyan-950/70 border-cyan-500/40 text-cyan-100'
            }`}
          >
            <span>{banner.text}</span>
            <button onClick={onClearBanner} className="underline ml-4">
              Dismiss
            </button>
          </div>
        )}

        <main className="p-4 md:p-6 max-w-[1540px] w-full mx-auto space-y-6">{children}</main>
      </div>
    </div>
  );
}
