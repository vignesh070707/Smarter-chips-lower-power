"""
SQLite Persistence Layer for Smarter Chips, Lower Power.

Stores:
  - monitoring_records
  - ai_predictions
  - optimization_recommendations
  - user_settings (including original Windows power scheme GUID & app preferences)

Supports time-windowed analytics (1m, 5m, 30m, 1h), mode comparison,
and full CSV export.
"""

from __future__ import annotations

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

DB_DIR = Path(__file__).resolve().parent
DEFAULT_DB_PATH = DB_DIR / "power_optimization_v2.db"


def get_db_path() -> Path:
    override = os.getenv("SC_DB_PATH")
    return Path(override) if override else DEFAULT_DB_PATH


DEFAULT_GAMING_APPS = [
    "cyberpunk", "valorant", "cs2", "dota2", "gta", "eldenring", "fortnite",
    "minecraft", "roblox", "steam", "epicgameslauncher", "unreal", "unity",
    "cyberrunner", "witcher", "overwatch", "apex", "r5apex",
]

DEFAULT_CODING_APPS = [
    "code.exe", "devenv.exe", "idea64.exe", "pycharm64.exe", "studio64.exe",
    "eclipse.exe", "clion64.exe", "goland64.exe", "webstorm64.exe", "sublime_text.exe",
    "cursor.exe", "windsurf.exe", "python.exe", "node.exe", "javac.exe",
    "gcc.exe", "g++.exe", "clang.exe", "rustc.exe", "cargo.exe", "msbuild.exe",
    "gradle", "mvn", "tsc", "dotnet.exe", "git.exe",
]


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def get_connection() -> Generator[sqlite3.Connection, None, None]:
    db_path = get_db_path()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db(original_scheme_guid: Optional[str] = None) -> None:
    """Create SQLite tables and seed default user settings if missing."""
    with get_connection() as conn:
        cur = conn.cursor()
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS monitoring_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                source TEXT NOT NULL,
                cpu_usage_pct REAL NOT NULL,
                cpu_temp_c REAL,
                cpu_clock_mhz REAL,
                cpu_power_w REAL NOT NULL,
                gpu_usage_pct REAL,
                gpu_temp_c REAL,
                gpu_clock_mhz REAL,
                gpu_power_w REAL,
                gpu_mem_pct REAL,
                ram_used_gb REAL NOT NULL,
                ram_total_gb REAL NOT NULL,
                ram_usage_pct REAL NOT NULL,
                baseline_power_w REAL NOT NULL,
                total_power_w REAL NOT NULL,
                predicted_power_w REAL,
                energy_wh REAL NOT NULL,
                battery_pct REAL,
                charging INTEGER,
                fps REAL,
                workload_category TEXT NOT NULL,
                active_mode TEXT NOT NULL,
                ai_enabled INTEGER NOT NULL,
                performance_score REAL NOT NULL,
                energy_saved_pct REAL NOT NULL,
                efficiency_pct REAL NOT NULL,
                active_app TEXT
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS ai_predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                predicted_cpu_pct REAL NOT NULL,
                predicted_gpu_pct REAL NOT NULL,
                predicted_power_w REAL NOT NULL,
                temp_trend TEXT NOT NULL,
                overheating_risk TEXT NOT NULL,
                recommended_mode TEXT NOT NULL,
                confidence_pct REAL NOT NULL,
                model_source TEXT NOT NULL
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS optimization_recommendations (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                mode TEXT NOT NULL,
                workload_category TEXT NOT NULL,
                recommendation_text TEXT NOT NULL,
                rationale TEXT NOT NULL,
                preview_action TEXT
            )
            """
        )
        cur.execute(
            """
            CREATE TABLE IF NOT EXISTS user_settings (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                auto_detection INTEGER NOT NULL DEFAULT 1,
                manual_mode TEXT NOT NULL DEFAULT 'CODING MODE',
                ai_enabled INTEGER NOT NULL DEFAULT 1,
                simulation_mode INTEGER NOT NULL DEFAULT 0,
                simulation_scenario TEXT NOT NULL DEFAULT 'coding',
                refresh_interval_ms INTEGER NOT NULL DEFAULT 1500,
                temp_warning_c REAL NOT NULL DEFAULT 78.0,
                lhm_url TEXT NOT NULL DEFAULT 'http://localhost:8085/data.json',
                presentmon_csv TEXT NOT NULL DEFAULT '',
                enable_wmi_fallback INTEGER NOT NULL DEFAULT 0,
                original_power_scheme_guid TEXT,
                gaming_apps_json TEXT NOT NULL,
                coding_apps_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )

        row = cur.execute("SELECT id, original_power_scheme_guid FROM user_settings WHERE id = 1").fetchone()
        if row is None:
            cur.execute(
                """
                INSERT INTO user_settings (
                    id, auto_detection, manual_mode, ai_enabled, simulation_mode,
                    simulation_scenario, refresh_interval_ms, temp_warning_c,
                    lhm_url, presentmon_csv, enable_wmi_fallback,
                    original_power_scheme_guid, gaming_apps_json, coding_apps_json, updated_at
                ) VALUES (1, 1, 'CODING MODE', 1, 0, 'coding', 1500, 78.0,
                          'http://localhost:8085/data.json', '', 0, ?, ?, ?, ?)
                """,
                (
                    original_scheme_guid,
                    json.dumps(DEFAULT_GAMING_APPS),
                    json.dumps(DEFAULT_CODING_APPS),
                    utc_now_iso(),
                ),
            )
        elif row["original_power_scheme_guid"] is None and original_scheme_guid:
            cur.execute(
                "UPDATE user_settings SET original_power_scheme_guid = ? WHERE id = 1",
                (original_scheme_guid,),
            )


def get_settings() -> Dict[str, Any]:
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM user_settings WHERE id = 1").fetchone()
    if row is None:
        init_db()
        return get_settings()
    return {
        "auto_detection": bool(row["auto_detection"]),
        "manual_mode": row["manual_mode"],
        "ai_enabled": bool(row["ai_enabled"]),
        "simulation_mode": bool(row["simulation_mode"]),
        "simulation_scenario": row["simulation_scenario"],
        "refresh_interval_ms": int(row["refresh_interval_ms"]),
        "temp_warning_c": float(row["temp_warning_c"]),
        "lhm_url": row["lhm_url"],
        "presentmon_csv": row["presentmon_csv"],
        "enable_wmi_fallback": bool(row["enable_wmi_fallback"]),
        "original_power_scheme_guid": row["original_power_scheme_guid"],
        "gaming_apps": json.loads(row["gaming_apps_json"]),
        "coding_apps": json.loads(row["coding_apps_json"]),
        "updated_at": row["updated_at"],
    }


def update_settings(updates: Dict[str, Any]) -> Dict[str, Any]:
    current = get_settings()
    merged = {**current, **updates}
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE user_settings
            SET auto_detection = ?, manual_mode = ?, ai_enabled = ?,
                simulation_mode = ?, simulation_scenario = ?,
                refresh_interval_ms = ?, temp_warning_c = ?,
                lhm_url = ?, presentmon_csv = ?, enable_wmi_fallback = ?,
                original_power_scheme_guid = ?,
                gaming_apps_json = ?, coding_apps_json = ?, updated_at = ?
            WHERE id = 1
            """,
            (
                1 if merged["auto_detection"] else 0,
                merged["manual_mode"],
                1 if merged["ai_enabled"] else 0,
                1 if merged["simulation_mode"] else 0,
                merged["simulation_scenario"],
                int(merged["refresh_interval_ms"]),
                float(merged["temp_warning_c"]),
                str(merged["lhm_url"]),
                str(merged["presentmon_csv"]),
                1 if merged["enable_wmi_fallback"] else 0,
                merged.get("original_power_scheme_guid"),
                json.dumps(merged["gaming_apps"]),
                json.dumps(merged["coding_apps"]),
                utc_now_iso(),
            ),
        )
    return get_settings()


def insert_monitoring_record(rec: Dict[str, Any]) -> int:
    with get_connection() as conn:
        cur = conn.execute(
            """
            INSERT INTO monitoring_records (
                timestamp, source, cpu_usage_pct, cpu_temp_c, cpu_clock_mhz, cpu_power_w,
                gpu_usage_pct, gpu_temp_c, gpu_clock_mhz, gpu_power_w, gpu_mem_pct,
                ram_used_gb, ram_total_gb, ram_usage_pct, baseline_power_w, total_power_w,
                predicted_power_w, energy_wh, battery_pct, charging, fps,
                workload_category, active_mode, ai_enabled, performance_score,
                energy_saved_pct, efficiency_pct, active_app
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                rec["timestamp"],
                rec["source"],
                rec["cpu_usage_pct"],
                rec.get("cpu_temp_c"),
                rec.get("cpu_clock_mhz"),
                rec["cpu_power_w"],
                rec.get("gpu_usage_pct"),
                rec.get("gpu_temp_c"),
                rec.get("gpu_clock_mhz"),
                rec.get("gpu_power_w"),
                rec.get("gpu_mem_pct"),
                rec["ram_used_gb"],
                rec["ram_total_gb"],
                rec["ram_usage_pct"],
                rec["baseline_power_w"],
                rec["total_power_w"],
                rec.get("predicted_power_w"),
                rec["energy_wh"],
                rec.get("battery_pct"),
                None if rec.get("charging") is None else (1 if rec["charging"] else 0),
                rec.get("fps"),
                rec["workload_category"],
                rec["active_mode"],
                1 if rec.get("ai_enabled", True) else 0,
                rec["performance_score"],
                rec["energy_saved_pct"],
                rec["efficiency_pct"],
                rec.get("active_app"),
            ),
        )
        return int(cur.lastrowid)


def insert_prediction(pred: Dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO ai_predictions (
                timestamp, predicted_cpu_pct, predicted_gpu_pct, predicted_power_w,
                temp_trend, overheating_risk, recommended_mode, confidence_pct, model_source
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                pred["timestamp"],
                pred["predicted_cpu_pct"],
                pred["predicted_gpu_pct"],
                pred["predicted_power_w"],
                pred["temp_trend"],
                pred["overheating_risk"],
                pred["recommended_mode"],
                pred["confidence_pct"],
                pred["model_source"],
            ),
        )


def insert_recommendation(rec: Dict[str, Any]) -> None:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO optimization_recommendations (
                timestamp, mode, workload_category, recommendation_text, rationale, preview_action
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                rec["timestamp"],
                rec["mode"],
                rec["workload_category"],
                rec["recommendation_text"],
                rec["rationale"],
                rec.get("preview_action", ""),
            ),
        )


def get_monitoring_history(
    window: str = "30m",
    limit: int = 300,
    source_filter: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Retrieve historical monitoring records filtered by time window ('1m', '5m', '30m', '1h', 'all')."""
    window_map = {"1m": 1, "5m": 5, "30m": 30, "1h": 60}
    clauses: List[str] = []
    params: List[Any] = []

    if window in window_map:
        cutoff = (datetime.now(timezone.utc) - timedelta(minutes=window_map[window])).isoformat()
        clauses.append("timestamp >= ?")
        params.append(cutoff)

    if source_filter and source_filter in ("hardware", "simulation"):
        clauses.append("source = ?")
        params.append(source_filter)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    query = f"SELECT * FROM monitoring_records {where_sql} ORDER BY id DESC LIMIT ?"
    params.append(max(1, min(limit, 5000)))

    with get_connection() as conn:
        rows = conn.execute(query, tuple(params)).fetchall()
    return [dict(r) for r in reversed(rows)]


def get_recent_predictions(limit: int = 30) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM ai_predictions ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in reversed(rows)]


def get_recent_recommendations(limit: int = 20) -> List[Dict[str, Any]]:
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM optimization_recommendations ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(r) for r in rows]


def get_mode_analytics(source_filter: Optional[str] = None) -> Dict[str, Any]:
    """Compare power, temperature, performance, and energy savings across all 4 operating modes."""
    where_sql = ""
    params: List[Any] = []
    if source_filter in ("hardware", "simulation"):
        where_sql = "WHERE source = ?"
        params.append(source_filter)

    with get_connection() as conn:
        agg = conn.execute(
            f"""
            SELECT
                COUNT(*) AS total_records,
                AVG(baseline_power_w) AS avg_baseline_w,
                AVG(total_power_w) AS avg_optimized_w,
                AVG(energy_saved_pct) AS avg_saved_pct,
                AVG(efficiency_pct) AS avg_efficiency_pct,
                AVG(performance_score) AS avg_perf_score,
                AVG(COALESCE(cpu_temp_c, gpu_temp_c)) AS avg_temp_c,
                MAX(energy_wh) AS max_energy_wh
            FROM monitoring_records
            {where_sql}
            """,
            tuple(params),
        ).fetchone()

        modes = conn.execute(
            f"""
            SELECT
                active_mode AS mode,
                COUNT(*) AS samples,
                AVG(baseline_power_w) AS avg_baseline_w,
                AVG(total_power_w) AS avg_power_w,
                AVG(cpu_power_w) AS avg_cpu_power_w,
                AVG(COALESCE(gpu_power_w, 0.0)) AS avg_gpu_power_w,
                AVG(COALESCE(cpu_temp_c, gpu_temp_c, 0.0)) AS avg_temp_c,
                AVG(energy_saved_pct) AS avg_saved_pct,
                AVG(performance_score) AS avg_perf_score
            FROM monitoring_records
            {where_sql}
            GROUP BY active_mode
            """,
            tuple(params),
        ).fetchall()

    avg_base = float(agg["avg_baseline_w"] or 0.0)
    avg_opt = float(agg["avg_optimized_w"] or 0.0)
    overall_saved_pct = ((avg_base - avg_opt) / avg_base * 100.0) if avg_base > 0 else 0.0

    return {
        "total_records": int(agg["total_records"] or 0),
        "avg_baseline_power_w": round(avg_base, 2),
        "avg_optimized_power_w": round(avg_opt, 2),
        "overall_energy_saved_pct": round(max(0.0, overall_saved_pct), 2),
        "avg_efficiency_pct": round(float(agg["avg_efficiency_pct"] or 0.0), 2),
        "avg_performance_score": round(float(agg["avg_perf_score"] or 0.0), 2),
        "avg_temp_c": round(float(agg["avg_temp_c"] or 0.0), 1) if agg["avg_temp_c"] else None,
        "session_energy_wh": round(float(agg["max_energy_wh"] or 0.0), 5),
        "mode_comparison": [
            {
                "mode": m["mode"],
                "samples": int(m["samples"]),
                "avg_baseline_w": round(float(m["avg_baseline_w"] or 0.0), 2),
                "avg_power_w": round(float(m["avg_power_w"] or 0.0), 2),
                "avg_cpu_power_w": round(float(m["avg_cpu_power_w"] or 0.0), 2),
                "avg_gpu_power_w": round(float(m["avg_gpu_power_w"] or 0.0), 2),
                "avg_temp_c": round(float(m["avg_temp_c"] or 0.0), 1),
                "avg_saved_pct": round(float(m["avg_saved_pct"] or 0.0), 2),
                "avg_perf_score": round(float(m["avg_perf_score"] or 0.0), 1),
            }
            for m in modes
        ],
    }


def clear_monitoring_history() -> None:
    with get_connection() as conn:
        conn.execute("DELETE FROM monitoring_records")
        conn.execute("DELETE FROM ai_predictions")
        conn.execute("DELETE FROM optimization_recommendations")
