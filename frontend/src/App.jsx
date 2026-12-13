import React, { useEffect, useRef, useState } from 'react';
import Layout from './components/Layout';
import PowerControlModal from './components/PowerControlModal';
import OverviewPage from './pages/OverviewPage';
import GamingPage from './pages/GamingPage';
import CodingPage from './pages/CodingPage';
import OptimizationPage from './pages/OptimizationPage';
import MonitoringPage from './pages/MonitoringPage';
import AnalyticsPage from './pages/AnalyticsPage';
import PredictionsPage from './pages/PredictionsPage';
import SettingsPage from './pages/SettingsPage';
import AboutPage from './pages/AboutPage';
import { apiRequest, getTelemetryWsUrl } from './services/api';

const PAGE_ROUTES = {
  '/': 'overview',
  '/gaming': 'gaming',
  '/coding': 'coding',
  '/optimization': 'optimization',
  '/monitoring': 'monitoring',
  '/analytics': 'analytics',
  '/predictions': 'predictions',
  '/settings': 'settings',
  '/about': 'about',
};

export default function App() {
  const [activePage, setActivePage] = useState(() => PAGE_ROUTES[window.location.pathname] || 'overview');
  const [telemetry, setTelemetry] = useState(null);
  const [ai, setAi] = useState(null);
  const [history, setHistory] = useState([]);
  const [settings, setSettings] = useState(null);
  const [powerSchemes, setPowerSchemes] = useState(null);
  const [wsConnected, setWsConnected] = useState(false);
  const [banner, setBanner] = useState(null);
  const [previewModal, setPreviewModal] = useState(null);
  const [applyingPower, setApplyingPower] = useState(false);
  const wsRef = useRef(null);

  function notify(text, type = 'info') {
    setBanner({ text, type });
  }

  function applyPayload(data) {
    if (!data) return;
    if (data.telemetry) setTelemetry(data.telemetry);
    if (data.ai) setAi(data.ai);
    if (data.settings) setSettings(data.settings);
    if (data.power_schemes) setPowerSchemes(data.power_schemes);
    if (Array.isArray(data.history)) {
      setHistory(data.history);
    } else if (data.telemetry) {
      setHistory((prev) => [...prev.slice(-59), data.telemetry]);
    }
  }

  function navigate(pageId) {
    setActivePage(pageId);
    const path = Object.entries(PAGE_ROUTES).find(([, id]) => id === pageId)?.[0] || '/';
    window.history.pushState({}, '', path);
  }

  useEffect(() => {
    const onPop = () => setActivePage(PAGE_ROUTES[window.location.pathname] || 'overview');
    window.addEventListener('popstate', onPop);
    return () => window.removeEventListener('popstate', onPop);
  }, []);

  useEffect(() => {
    let active = true;
    let pollTimer = null;
    let reconnectTimer = null;

    apiRequest('/api/monitoring/live?window=5m')
      .then((res) => {
        if (active) applyPayload(res);
      })
      .catch((err) => notify(err.message, 'error'));

    function connectWs() {
      try {
        const ws = new WebSocket(getTelemetryWsUrl());
        wsRef.current = ws;

        ws.onopen = () => {
          if (!active) return;
          setWsConnected(true);
          if (pollTimer) {
            clearInterval(pollTimer);
            pollTimer = null;
          }
        };

        ws.onmessage = (evt) => {
          if (!active) return;
          try {
            const payload = JSON.parse(evt.data);
            applyPayload(payload);
          } catch (_) {}
        };

        ws.onclose = () => {
          if (!active) return;
          setWsConnected(false);
          if (!pollTimer) {
            pollTimer = setInterval(() => {
              apiRequest('/api/monitoring/tick', { method: 'POST' })
                .then((res) => active && applyPayload(res))
                .catch(() => {});
            }, 2000);
          }
          reconnectTimer = setTimeout(connectWs, 3500);
        };

        ws.onerror = () => {
          ws.close();
        };
      } catch (_) {
        setWsConnected(false);
      }
    }

    connectWs();

    return () => {
      active = false;
      if (pollTimer) clearInterval(pollTimer);
      if (reconnectTimer) clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, []);

  async function handleSelectMode(mode) {
    try {
      const res = await apiRequest('/api/control/mode', {
        method: 'POST',
        body: JSON.stringify({ mode, auto_detection: false }),
      });
      setSettings(res.settings);
      const tick = await apiRequest('/api/monitoring/tick', { method: 'POST' });
      applyPayload(tick);
      notify(`Switched manual mode preference to ${mode}.`, 'success');
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleToggleAuto() {
    if (!settings) return;
    const next = !settings.auto_detection;
    const res = await apiRequest('/api/control/mode', {
      method: 'POST',
      body: JSON.stringify({ auto_detection: next }),
    });
    setSettings(res.settings);
    const tick = await apiRequest('/api/monitoring/tick', { method: 'POST' });
    applyPayload(tick);
    notify(`Automatic mode detection ${next ? 'enabled' : 'disabled'}.`, 'info');
  }

  async function handleToggleAi() {
    if (!settings) return;
    const next = !settings.ai_enabled;
    const res = await apiRequest('/api/control/mode', {
      method: 'POST',
      body: JSON.stringify({ ai_enabled: next }),
    });
    setSettings(res.settings);
    const tick = await apiRequest('/api/monitoring/tick', { method: 'POST' });
    applyPayload(tick);
    notify(`AI Power Optimization ${next ? 'enabled' : 'paused'}.`, 'info');
  }

  async function handleToggleSimulation() {
    if (!settings) return;
    const next = !settings.simulation_mode;
    const res = await apiRequest('/api/settings', {
      method: 'POST',
      body: JSON.stringify({ simulation_mode: next }),
    });
    setSettings(res.settings);
    const tick = await apiRequest('/api/monitoring/tick', { method: 'POST' });
    applyPayload(tick);
    notify(
      next
        ? 'Software Simulation Mode enabled (kept separate from real hardware).'
        : 'Real Hardware Monitoring active.',
      'info'
    );
  }

  async function handleScenarioChange(scenario) {
    const res = await apiRequest('/api/settings', {
      method: 'POST',
      body: JSON.stringify({ simulation_scenario: scenario }),
    });
    setSettings(res.settings);
    const tick = await apiRequest('/api/monitoring/tick', { method: 'POST' });
    applyPayload(tick);
    notify(`Simulation scenario switched to "${scenario}".`, 'info');
  }

  async function handleReset() {
    const res = await apiRequest('/api/reset', { method: 'POST' });
    setHistory([]);
    applyPayload(res);
    notify(res.message, 'success');
  }

  async function handlePreviewPower(mode) {
    try {
      const preview = await apiRequest('/api/control/preview', {
        method: 'POST',
        body: JSON.stringify({ mode, confirmed: false }),
      });
      setPreviewModal(preview);
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleConfirmApply() {
    if (!previewModal) return;
    setApplyingPower(true);
    try {
      const res = await apiRequest('/api/control/apply', {
        method: 'POST',
        body: JSON.stringify({ mode: previewModal.requested_mode, confirmed: true }),
      });
      setPreviewModal(null);
      const live = await apiRequest('/api/monitoring/live?window=5m');
      applyPayload(live);
      notify(res.message, res.applied ? 'success' : 'info');
    } catch (err) {
      notify(err.message, 'error');
    } finally {
      setApplyingPower(false);
    }
  }

  async function handleRestoreOriginal() {
    try {
      const res = await apiRequest('/api/control/restore', {
        method: 'POST',
        body: JSON.stringify({ confirmed: true }),
      });
      const live = await apiRequest('/api/monitoring/live?window=5m');
      applyPayload(live);
      notify(res.message, res.restored ? 'success' : 'info');
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  async function handleSaveSettings(payload) {
    try {
      const res = await apiRequest('/api/settings', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      setSettings(res.settings);
      const tick = await apiRequest('/api/monitoring/tick', { method: 'POST' });
      applyPayload(tick);
      notify(res.message, 'success');
    } catch (err) {
      notify(err.message, 'error');
    }
  }

  return (
    <>
      <Layout
        activePage={activePage}
        onNavigate={navigate}
        telemetry={telemetry}
        ai={ai}
        settings={settings}
        wsConnected={wsConnected}
        powerSchemes={powerSchemes}
        banner={banner}
        onClearBanner={() => setBanner(null)}
        onToggleSimulation={handleToggleSimulation}
        onScenarioChange={handleScenarioChange}
        onReset={handleReset}
      >
        {activePage === 'overview' && (
          <OverviewPage
            telemetry={telemetry}
            ai={ai}
            history={history}
            settings={settings}
            powerSchemes={powerSchemes}
            onSelectMode={handleSelectMode}
            onToggleAuto={handleToggleAuto}
            onToggleAi={handleToggleAi}
            onPreviewPower={handlePreviewPower}
          />
        )}
        {activePage === 'gaming' && (
          <GamingPage
            telemetry={telemetry}
            ai={ai}
            history={history}
            onSelectMode={handleSelectMode}
            onPreviewPower={handlePreviewPower}
          />
        )}
        {activePage === 'coding' && (
          <CodingPage
            telemetry={telemetry}
            ai={ai}
            history={history}
            onSelectMode={handleSelectMode}
            onPreviewPower={handlePreviewPower}
          />
        )}
        {activePage === 'optimization' && (
          <OptimizationPage
            ai={ai}
            settings={settings}
            onSelectMode={handleSelectMode}
            onToggleAi={handleToggleAi}
            onToggleAuto={handleToggleAuto}
            onPreviewPower={handlePreviewPower}
            onRestoreOriginal={handleRestoreOriginal}
            onNotify={notify}
          />
        )}
        {activePage === 'monitoring' && <MonitoringPage telemetry={telemetry} />}
        {activePage === 'analytics' && <AnalyticsPage />}
        {activePage === 'predictions' && <PredictionsPage ai={ai} />}
        {activePage === 'settings' && (
          <SettingsPage
            settings={settings}
            powerSchemes={powerSchemes}
            onSaveSettings={handleSaveSettings}
            onRestoreOriginal={handleRestoreOriginal}
          />
        )}
        {activePage === 'about' && <AboutPage />}
      </Layout>

      <PowerControlModal
        preview={previewModal}
        busy={applyingPower}
        onConfirm={handleConfirmApply}
        onCancel={() => setPreviewModal(null)}
      />
    </>
  );
}
