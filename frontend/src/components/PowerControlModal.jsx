import React from 'react';
import { ShieldAlert, CheckCircle2, X } from 'lucide-react';

export default function PowerControlModal({ preview, onConfirm, onCancel, busy }) {
  if (!preview) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="tech-card max-w-lg w-full border-cyan-400/50 space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-cyan-300 font-bold text-base">
            <ShieldAlert className="w-5 h-5 text-amber-400" />
            <span>Preview OS Power Profile Change</span>
          </div>
          <button onClick={onCancel} className="text-slate-400 hover:text-white">
            <X className="w-5 h-5" />
          </button>
        </div>

        <p className="text-xs text-slate-300 m-0">{preview.summary}</p>

        <div className="grid grid-cols-2 gap-3 text-xs">
          <div className="p-3 rounded-xl bg-slate-950/80 border border-slate-800">
            <div className="text-slate-400">Current Active Plan</div>
            <div className="text-white font-semibold mt-0.5">{preview.current_scheme_name || 'Unknown'}</div>
          </div>
          <div className="p-3 rounded-xl bg-slate-950/80 border border-cyan-500/35">
            <div className="text-cyan-300">Target Plan ({preview.requested_mode})</div>
            <div className="text-white font-semibold mt-0.5">{preview.target_scheme_name}</div>
          </div>
        </div>

        <div className="p-3 rounded-xl bg-slate-950/80 border border-slate-800 text-xs space-y-1.5">
          <div className="font-semibold text-slate-200">Planned Safe Actions:</div>
          <ul className="list-disc pl-4 text-slate-300 space-y-1 m-0">
            {(preview.planned_actions || []).map((a, idx) => (
              <li key={idx}>{a}</li>
            ))}
          </ul>
        </div>

        <div className="p-2.5 rounded-lg bg-emerald-950/40 border border-emerald-500/30 text-[11px] text-emerald-200">
          {preview.safety_guarantee}
        </div>

        <div className="flex items-center justify-end gap-2 pt-2">
          <button onClick={onCancel} className="btn-tech" disabled={busy}>
            Cancel
          </button>
          <button onClick={onConfirm} className="btn-tech btn-green" disabled={busy}>
            <CheckCircle2 className="w-4 h-4" />
            {busy ? 'Applying...' : 'Confirm & Apply Safe Profile'}
          </button>
        </div>
      </div>
    </div>
  );
}
