"""
FastAPI Backend & WebSocket Server — Smarter Chips, Lower Power.

Serves:
  - Real-time WebSocket stream (/ws/telemetry)
  - REST APIs for Hardware Monitoring, Software Simulation, Gaming/Coding Modes,
    Random Forest ML Pipeline, Safe Windows Power Control (preview/confirm/restore),
    Energy Analytics, SQLite CSV Export, and Project ZIP Download
  - Compiled React + Tailwind + Chart.js SPA (frontend/dist)
"""

from __future__ import annotations

import asyncio
import csv
import io
import os
import sys
import zipfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from ai.optimizer import IntelligentPowerAdvisor
from ai.pipeline import PowerMLPipeline
from database import db
from hardware.monitor import HardwareMonitor
from hardware.power_control import WindowsPowerController
from hardware.simulator import SoftwareTelemetrySimulator

FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"
VALID_MODES = ("GAMING MODE", "CODING MODE", "BALANCED MODE", "POWER SAVER MODE")
VALID_SCENARIOS = ("coding", "coding_compile", "gaming", "balanced", "idle", "thermal_stress")

power_controller = WindowsPowerController()
_initial_schemes = power_controller.list_power_schemes()
db.init_db(original_scheme_guid=_initial_schemes.get("active_guid"))

hardware_monitor = HardwareMonitor()
simulator = SoftwareTelemetrySimulator()
ml_pipeline = PowerMLPipeline()
advisor = IntelligentPowerAdvisor(ml_pipeline)

_last_logged_mode: Optional[str] = None
_tick_counter = 0


def collect_and_process_tick() -> Dict[str, Any]:
    """Collect one real or simulated telemetry sample, run AI analysis, and persist to SQLite."""
    global _last_logged_mode, _tick_counter
    _tick_counter += 1
    settings = db.get_settings()

    if settings["simulation_mode"]:
        active_hint = settings["manual_mode"]
        sample = simulator.step(
            scenario=settings["simulation_scenario"],
            active_mode=active_hint,
            ai_enabled=settings["ai_enabled"],
        )
    else:
        sample = hardware_monitor.collect(
            lhm_url=settings["lhm_url"],
            presentmon_csv=settings["presentmon_csv"],
            enable_wmi_fallback=settings["enable_wmi_fallback"],
        )

    schemes = power_controller.list_power_schemes()
    preview = power_controller.preview_mode_change(
        settings["manual_mode"] if not settings["auto_detection"] else "BALANCED MODE"
    )
    ai_out = advisor.evaluate(
        sample,
        settings,
        preview_action=preview.get("target_scheme_name", ""),
    )

    active_mode = ai_out["active_mode"]
    det = ai_out["detection"]
    pred = ai_out["prediction"]

    record = {
        "timestamp": sample["timestamp"],
        "source": sample["source"],
        "cpu_usage_pct": sample["cpu_usage_pct"],
        "cpu_temp_c": sample.get("cpu_temp_c"),
        "cpu_clock_mhz": sample.get("cpu_clock_mhz"),
        "cpu_power_w": sample["cpu_power_w"],
        "gpu_usage_pct": sample.get("gpu_usage_pct"),
        "gpu_temp_c": sample.get("gpu_temp_c"),
        "gpu_clock_mhz": sample.get("gpu_clock_mhz"),
        "gpu_power_w": sample.get("gpu_power_w"),
        "gpu_mem_pct": sample.get("gpu_mem_pct"),
        "ram_used_gb": sample["ram_used_gb"],
        "ram_total_gb": sample["ram_total_gb"],
        "ram_usage_pct": sample["ram_usage_pct"],
        "baseline_power_w": ai_out["baseline_power_w"],
        "total_power_w": sample["total_power_w"],
        "predicted_power_w": pred["predicted_power_w"],
        "energy_wh": sample["energy_wh"],
        "battery_pct": sample.get("battery_pct"),
        "charging": sample.get("charging"),
        "fps": sample.get("fps"),
        "workload_category": det["workload_category"],
        "active_mode": active_mode,
        "ai_enabled": settings["ai_enabled"],
        "performance_score": ai_out["performance_score"],
        "energy_saved_pct": ai_out["energy_saved_pct"],
        "efficiency_pct": ai_out["efficiency_pct"],
        "active_app": det["active_app"],
    }

    db.insert_monitoring_record(record)
    db.insert_prediction(
        {
            "timestamp": sample["timestamp"],
            "predicted_cpu_pct": pred["predicted_cpu_pct"],
            "predicted_gpu_pct": pred["predicted_gpu_pct"],
            "predicted_power_w": pred["predicted_power_w"],
            "temp_trend": pred["temp_trend"],
            "overheating_risk": pred["overheating_risk"],
            "recommended_mode": pred["recommended_mode"],
            "confidence_pct": pred["confidence_pct"],
            "model_source": pred["model_source"],
        }
    )

    if active_mode != _last_logged_mode or (_tick_counter % 8 == 0):
        db.insert_recommendation(
            {
                "timestamp": sample["timestamp"],
                "mode": active_mode,
                "workload_category": det["workload_category"],
                "recommendation_text": ai_out["primary_recommendation"],
                "rationale": ai_out["rationale"],
                "preview_action": preview.get("target_scheme_name", ""),
            }
        )
        _last_logged_mode = active_mode

    return {
        "telemetry": {**sample, **record},
        "ai": ai_out,
        "power_schemes": schemes,
        "settings": settings,
    }


app = FastAPI(
    title="Smarter Chips, Lower Power – Intelligent Power Optimization",
    version="2.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class ModeRequest(BaseModel):
    mode: Optional[str] = None
    auto_detection: Optional[bool] = None
    ai_enabled: Optional[bool] = None


class PowerApplyRequest(BaseModel):
    mode: str
    confirmed: bool = False


class RestoreRequest(BaseModel):
    confirmed: bool = True


class SettingsPatch(BaseModel):
    auto_detection: Optional[bool] = None
    manual_mode: Optional[str] = None
    ai_enabled: Optional[bool] = None
    simulation_mode: Optional[bool] = None
    simulation_scenario: Optional[str] = None
    refresh_interval_ms: Optional[int] = None
    temp_warning_c: Optional[float] = None
    lhm_url: Optional[str] = None
    presentmon_csv: Optional[str] = None
    enable_wmi_fallback: Optional[bool] = None
    gaming_apps: Optional[List[str]] = None
    coding_apps: Optional[List[str]] = None


# ---------------------------------------------------------------------------
# Health & Live Monitoring APIs
# ---------------------------------------------------------------------------

@app.get("/api/health")
def api_health():
    return {
        "status": "ok",
        "project": "Smarter Chips, Lower Power – Intelligent Power Optimization",
        "database": str(db.get_db_path()),
        "ml_model": ml_pipeline.metadata,
        "power_schemes": power_controller.list_power_schemes(),
        "timestamp": db.utc_now_iso(),
    }


@app.get("/api/monitoring/live")
def api_monitoring_live(window: str = Query("30m"), source: str = Query("all")):
    tick = collect_and_process_tick()
    src_filter = source if source in ("hardware", "simulation") else None
    history = db.get_monitoring_history(window=window, limit=240, source_filter=src_filter)
    analytics = db.get_mode_analytics(source_filter=src_filter)
    recommendations = db.get_recent_recommendations(limit=12)
    return {
        **tick,
        "history": history,
        "analytics": analytics,
        "recommendation_history": recommendations,
    }


@app.post("/api/monitoring/tick")
def api_monitoring_tick():
    return collect_and_process_tick()


@app.websocket("/ws/telemetry")
async def websocket_telemetry(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            payload = collect_and_process_tick()
            history = db.get_monitoring_history(window="5m", limit=60)
            await websocket.send_json({**payload, "history": history})
            interval_s = max(0.8, min(10.0, payload["settings"]["refresh_interval_ms"] / 1000.0))
            await asyncio.sleep(interval_s)
    except WebSocketDisconnect:
        return
    except Exception:
        return


# ---------------------------------------------------------------------------
# Analytics, Predictions & ML Training Pipeline APIs
# ---------------------------------------------------------------------------

@app.get("/api/analytics")
def api_analytics(window: str = Query("30m"), source: str = Query("all")):
    src_filter = source if source in ("hardware", "simulation") else None
    history = db.get_monitoring_history(window=window, limit=600, source_filter=src_filter)
    analytics = db.get_mode_analytics(source_filter=src_filter)
    return {
        "window": window,
        "source_filter": source,
        "analytics": analytics,
        "history": history,
        "formulas": {
            "energy_wh": "Energy (Wh) = Power (W) × Time (seconds) / 3600",
            "energy_savings_pct": "Energy Savings (%) = ((Baseline Power - Optimized Power) / Baseline Power) × 100",
        },
    }


@app.get("/api/predictions")
def api_predictions():
    return {
        "predictions": db.get_recent_predictions(limit=40),
        "ml_metadata": ml_pipeline.metadata,
    }


@app.get("/api/ai/pipeline")
def api_ai_pipeline():
    return {
        "metadata": ml_pipeline.metadata,
        "recommendations": db.get_recent_recommendations(limit=15),
    }


@app.post("/api/ai/retrain")
def api_ai_retrain(prefer_real: bool = Query(True)):
    meta = ml_pipeline.train(prefer_real=prefer_real)
    return {"message": "Random Forest models retrained and saved to joblib.", "metadata": meta}


# ---------------------------------------------------------------------------
# Power Control & Modes (Preview -> Confirm -> Apply -> Restore)
# ---------------------------------------------------------------------------

@app.post("/api/control/mode")
def api_set_mode(body: ModeRequest):
    updates: Dict[str, Any] = {}
    if body.auto_detection is not None:
        updates["auto_detection"] = body.auto_detection
    if body.ai_enabled is not None:
        updates["ai_enabled"] = body.ai_enabled
    if body.mode is not None:
        mode_up = body.mode.upper().strip()
        if mode_up not in VALID_MODES:
            raise HTTPException(status_code=400, detail=f"Invalid mode. Choose from {VALID_MODES}")
        updates["manual_mode"] = mode_up
        if body.auto_detection is None:
            updates["auto_detection"] = False

    if not updates:
        raise HTTPException(status_code=400, detail="Provide mode, auto_detection, or ai_enabled.")

    new_settings = db.update_settings(updates)
    target_mode = new_settings["manual_mode"]
    preview = power_controller.preview_mode_change(target_mode)
    return {
        "message": "Mode preference updated. Preview OS power plan before applying.",
        "settings": new_settings,
        "preview": preview,
    }


@app.post("/api/control/preview")
def api_preview_power(body: PowerApplyRequest):
    mode_up = body.mode.upper().strip()
    if mode_up not in VALID_MODES:
        raise HTTPException(status_code=400, detail=f"Invalid mode. Choose from {VALID_MODES}")
    return power_controller.preview_mode_change(mode_up)


@app.post("/api/control/apply")
def api_apply_power(body: PowerApplyRequest):
    mode_up = body.mode.upper().strip()
    if mode_up not in VALID_MODES:
        raise HTTPException(status_code=400, detail=f"Invalid mode. Choose from {VALID_MODES}")
    result = power_controller.apply_mode_change(mode_up, confirmed=body.confirmed)
    if result.get("applied"):
        db.update_settings({"manual_mode": mode_up, "auto_detection": False})
    return result


@app.post("/api/control/restore")
def api_restore_power(body: RestoreRequest):
    settings = db.get_settings()
    orig_guid = settings.get("original_power_scheme_guid")
    return power_controller.restore_scheme(orig_guid, confirmed=body.confirmed)


# ---------------------------------------------------------------------------
# Settings, Reset, CSV Export, Documentation & ZIP Download
# ---------------------------------------------------------------------------

@app.get("/api/settings")
def api_get_settings():
    return {
        "settings": db.get_settings(),
        "power_schemes": power_controller.list_power_schemes(),
    }


@app.post("/api/settings")
def api_update_settings(body: SettingsPatch):
    updates: Dict[str, Any] = {}
    data = body.model_dump(exclude_none=True)

    if "manual_mode" in data:
        m = data["manual_mode"].upper().strip()
        if m not in VALID_MODES:
            raise HTTPException(status_code=400, detail=f"Invalid manual_mode: {m}")
        data["manual_mode"] = m
    if "simulation_scenario" in data:
        sc = data["simulation_scenario"].lower().strip()
        if sc not in VALID_SCENARIOS:
            raise HTTPException(status_code=400, detail=f"Invalid simulation_scenario: {sc}")
        data["simulation_scenario"] = sc
    if "refresh_interval_ms" in data and not (800 <= data["refresh_interval_ms"] <= 10000):
        raise HTTPException(status_code=400, detail="refresh_interval_ms must be between 800 and 10000.")
    if "temp_warning_c" in data and not (50.0 <= data["temp_warning_c"] <= 100.0):
        raise HTTPException(status_code=400, detail="temp_warning_c must be between 50 and 100 °C.")

    updates.update(data)
    saved = db.update_settings(updates)
    return {"message": "Settings saved to SQLite.", "settings": saved}


@app.post("/api/reset")
def api_reset():
    db.clear_monitoring_history()
    hardware_monitor.reset_energy()
    simulator.reset()
    tick = collect_and_process_tick()
    return {"message": "SQLite history and energy counters reset.", **tick}


@app.get("/api/history/export.csv")
def api_export_csv(window: str = Query("all"), source: str = Query("all")):
    src_filter = source if source in ("hardware", "simulation") else None
    rows = db.get_monitoring_history(window=window, limit=5000, source_filter=src_filter)
    buf = io.StringIO()
    fields = [
        "id", "timestamp", "source", "cpu_usage_pct", "cpu_temp_c", "cpu_clock_mhz",
        "cpu_power_w", "gpu_usage_pct", "gpu_temp_c", "gpu_clock_mhz", "gpu_power_w",
        "gpu_mem_pct", "ram_used_gb", "ram_total_gb", "ram_usage_pct",
        "baseline_power_w", "total_power_w", "predicted_power_w", "energy_wh",
        "battery_pct", "charging", "fps", "workload_category", "active_mode",
        "ai_enabled", "performance_score", "energy_saved_pct", "efficiency_pct", "active_app",
    ]
    writer = csv.DictWriter(buf, fieldnames=fields, extrasaction="ignore")
    writer.writeheader()
    for r in rows:
        writer.writerow(r)

    return Response(
        buf.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=smarter_chips_power_history.csv"},
    )


@app.get("/api/docs")
def api_docs():
    doc_path = PROJECT_ROOT / "docs" / "PROJECT_DOCUMENTATION.md"
    return {"markdown": doc_path.read_text(encoding="utf-8") if doc_path.exists() else ""}


@app.get("/download-project.zip")
def download_project_zip():
    buf = io.BytesIO()
    skip_dirs = {".venv", "node_modules", "__pycache__", ".git", ".pytest_cache", "dist"}
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        for root, dirs, files in os.walk(PROJECT_ROOT):
            dirs[:] = [d for d in dirs if d not in skip_dirs]
            for fn in files:
                if fn.endswith((".db", ".pyc", ".zip")):
                    continue
                fp = Path(root) / fn
                arc = Path("smarter-chips-lower-power") / fp.relative_to(PROJECT_ROOT)
                zf.write(fp, arc.as_posix())
    buf.seek(0)
    return Response(
        buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": "attachment; filename=smarter-chips-lower-power.zip"},
    )


# ---------------------------------------------------------------------------
# Serve Built React SPA (frontend/dist)
# ---------------------------------------------------------------------------

if FRONTEND_DIST.exists() and (FRONTEND_DIST / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")


@app.get("/{full_path:path}")
def serve_spa(full_path: str):
    if full_path.startswith("api/") or full_path.startswith("ws/"):
        return JSONResponse({"error": "Not found"}, status_code=404)
    index_file = FRONTEND_DIST / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return JSONResponse(
        {
            "message": "React frontend build not found. Run 'npm run build' in frontend/.",
            "api_health": "/api/health",
        },
        status_code=200,
    )


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", "5050"))
    print(f"[Server] Smarter Chips, Lower Power (FastAPI + WebSocket) on http://127.0.0.1:{port}")
    uvicorn.run(app, host="127.0.0.1", port=port)
