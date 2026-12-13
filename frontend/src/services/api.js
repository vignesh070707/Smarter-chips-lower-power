export async function apiRequest(url, options = {}) {
  const resp = await fetch(url, {
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  });
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) {
    throw new Error(data.detail || data.error || `HTTP ${resp.status}`);
  }
  return data;
}

export function getTelemetryWsUrl() {
  const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  return `${proto}//${window.location.host}/ws/telemetry`;
}

export function formatSensorValue(value, unit = '', decimals = 1, status = 'measured') {
  if (value === null || value === undefined || Number.isNaN(Number(value)) || status === 'unavailable') {
    return 'Sensor unavailable';
  }
  const num = Number(value).toFixed(decimals);
  return unit ? `${num} ${unit}` : num;
}

export function modeStyle(mode) {
  switch ((mode || '').toUpperCase()) {
    case 'GAMING MODE':
      return 'bg-indigo-500/20 text-indigo-300 border-indigo-400/50';
    case 'CODING MODE':
      return 'bg-cyan-500/20 text-cyan-300 border-cyan-400/50';
    case 'POWER SAVER MODE':
      return 'bg-emerald-500/20 text-emerald-300 border-emerald-400/50';
    default:
      return 'bg-sky-500/20 text-sky-200 border-sky-400/40';
  }
}
