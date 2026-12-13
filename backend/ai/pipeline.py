"""
ML Training Pipeline — Smarter Chips, Lower Power.

Implements the complete Scikit-learn pipeline:
  1. Data collection (real SQLite history if >= 40 records, else clearly labelled synthetic bootstrap)
  2. Data cleaning (imputing missing GPU/temperature sensors cleanly)
  3. Feature engineering (utilization ratios, thermal load index, mode encoding)
  4. Model training (RandomForestRegressor for power & next-interval CPU/GPU workload)
  5. Model evaluation (R², MAE, RMSE on holdout split)
  6. Model saving & loading via joblib (`backend/ai/models/`)
  7. Live prediction with confidence bounds
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.model_selection import train_test_split

from database import db

MODELS_DIR = Path(__file__).resolve().parent / "models"
POWER_MODEL_PATH = MODELS_DIR / "power_rf.joblib"
CPU_MODEL_PATH = MODELS_DIR / "cpu_next_rf.joblib"
GPU_MODEL_PATH = MODELS_DIR / "gpu_next_rf.joblib"
META_PATH = MODELS_DIR / "model_metadata.json"

WORKLOAD_MAP = {
    "Idle": 0,
    "General Usage": 1,
    "Coding": 2,
    "High Processing Workload": 3,
    "Gaming": 4,
}
MODE_MAP = {
    "POWER SAVER MODE": 0,
    "BALANCED MODE": 1,
    "CODING MODE": 2,
    "GAMING MODE": 3,
}

FEATURE_COLS = [
    "cpu_usage_pct",
    "gpu_usage_pct",
    "cpu_temp_c",
    "gpu_temp_c",
    "ram_usage_pct",
    "cpu_power_w",
    "gpu_power_w",
    "workload_code",
    "mode_code",
    "compute_intensity",
]


class PowerMLPipeline:
    """End-to-end Random Forest Regression training and inference pipeline."""

    MIN_REAL_SAMPLES = 40

    def __init__(self) -> None:
        MODELS_DIR.mkdir(parents=True, exist_ok=True)
        self.power_model: Optional[RandomForestRegressor] = None
        self.cpu_next_model: Optional[RandomForestRegressor] = None
        self.gpu_next_model: Optional[RandomForestRegressor] = None
        self.metadata: Dict[str, Any] = {}
        self.load_or_train()

    def _generate_synthetic_dataset(self, n_samples: int = 900) -> pd.DataFrame:
        """
        Generate a clearly labelled synthetic bootstrap dataset when insufficient
        real SQLite telemetry exists. Models Intel/AMD CPU + NVIDIA/discrete GPU
        energy profiles across Gaming, Coding, General, High-Processing, and Idle states.
        """
        rng = np.random.default_rng(42)
        categories = rng.choice(
            ["Idle", "General Usage", "Coding", "High Processing Workload", "Gaming"],
            size=n_samples,
            p=[0.15, 0.20, 0.30, 0.15, 0.20],
        )

        rows: List[Dict[str, Any]] = []
        for cat in categories:
            if cat == "Idle":
                cpu = rng.uniform(3, 14)
                gpu = rng.uniform(1, 7)
                ram = rng.uniform(28, 42)
                mode = rng.choice(["POWER SAVER MODE", "BALANCED MODE"])
            elif cat == "Coding":
                cpu = rng.uniform(18, 62)
                gpu = rng.uniform(4, 20)
                ram = rng.uniform(42, 68)
                mode = rng.choice(["CODING MODE", "BALANCED MODE"], p=[0.75, 0.25])
            elif cat == "High Processing Workload":
                cpu = rng.uniform(65, 96)
                gpu = rng.uniform(10, 45)
                ram = rng.uniform(55, 84)
                mode = rng.choice(["CODING MODE", "GAMING MODE"])
            elif cat == "Gaming":
                cpu = rng.uniform(45, 88)
                gpu = rng.uniform(62, 99)
                ram = rng.uniform(55, 86)
                mode = rng.choice(["GAMING MODE", "BALANCED MODE"], p=[0.8, 0.2])
            else:
                cpu = rng.uniform(15, 45)
                gpu = rng.uniform(8, 28)
                ram = rng.uniform(38, 62)
                mode = rng.choice(["BALANCED MODE", "POWER SAVER MODE"])

            mode_scale = {"POWER SAVER MODE": 0.74, "CODING MODE": 0.80, "BALANCED MODE": 0.86, "GAMING MODE": 0.94}[mode]
            cpu_power = (7.5 + (cpu / 100.0) * 44.0) * mode_scale + rng.normal(0, 1.2)
            gpu_power = (4.5 + (gpu / 100.0) * 85.0) * (mode_scale if mode != "GAMING MODE" else 0.96) + rng.normal(0, 2.0)
            cpu_power = float(np.clip(cpu_power, 4.0, 75.0))
            gpu_power = float(np.clip(gpu_power, 2.0, 130.0))

            cpu_temp = float(np.clip(36.0 + cpu_power * 0.95 + rng.normal(0, 2.5), 32.0, 95.0))
            gpu_temp = float(np.clip(34.0 + gpu_power * 0.52 + rng.normal(0, 2.5), 30.0, 92.0))
            total_power = float(np.clip(cpu_power + gpu_power + 9.5 + rng.normal(0, 1.5), 14.0, 220.0))

            # Next-interval workload targets with realistic inertia + small fluctuation
            next_cpu = float(np.clip(cpu + rng.normal(0, 4.5), 2.0, 99.0))
            next_gpu = float(np.clip(gpu + rng.normal(0, 4.0), 1.0, 99.0))

            rows.append(
                {
                    "cpu_usage_pct": round(cpu, 2),
                    "gpu_usage_pct": round(gpu, 2),
                    "cpu_temp_c": round(cpu_temp, 2),
                    "gpu_temp_c": round(gpu_temp, 2),
                    "ram_usage_pct": round(ram, 2),
                    "cpu_power_w": round(cpu_power, 2),
                    "gpu_power_w": round(gpu_power, 2),
                    "workload_category": cat,
                    "active_mode": mode,
                    "total_power_w": round(total_power, 2),
                    "next_cpu_pct": round(next_cpu, 2),
                    "next_gpu_pct": round(next_gpu, 2),
                }
            )
        return pd.DataFrame(rows)

    def _collect_real_dataframe(self) -> Optional[pd.DataFrame]:
        records = db.get_monitoring_history(window="all", limit=2000)
        if len(records) < self.MIN_REAL_SAMPLES:
            return None
        df = pd.DataFrame(records)
        df["next_cpu_pct"] = df["cpu_usage_pct"].shift(-1)
        df["next_gpu_pct"] = df["gpu_usage_pct"].shift(-1)
        df = df.dropna(subset=["next_cpu_pct"]).reset_index(drop=True)
        if len(df) < self.MIN_REAL_SAMPLES - 2:
            return None
        return df

    @staticmethod
    def clean_and_engineer(df: pd.DataFrame) -> pd.DataFrame:
        """Step 2 & 3: Data cleaning + feature engineering."""
        clean = df.copy()
        clean["gpu_usage_pct"] = pd.to_numeric(clean["gpu_usage_pct"], errors="coerce").fillna(0.0)
        clean["gpu_power_w"] = pd.to_numeric(clean["gpu_power_w"], errors="coerce").fillna(0.0)
        clean["cpu_temp_c"] = pd.to_numeric(clean["cpu_temp_c"], errors="coerce").fillna(52.0)
        clean["gpu_temp_c"] = pd.to_numeric(clean["gpu_temp_c"], errors="coerce").fillna(48.0)
        clean["ram_usage_pct"] = pd.to_numeric(clean["ram_usage_pct"], errors="coerce").fillna(50.0)
        clean["cpu_power_w"] = pd.to_numeric(clean["cpu_power_w"], errors="coerce").fillna(15.0)
        clean["next_gpu_pct"] = pd.to_numeric(clean["next_gpu_pct"], errors="coerce").fillna(0.0)

        clean["workload_code"] = clean["workload_category"].map(WORKLOAD_MAP).fillna(1).astype(int)
        clean["mode_code"] = clean["active_mode"].map(MODE_MAP).fillna(1).astype(int)
        clean["compute_intensity"] = (
            0.55 * clean["cpu_usage_pct"] + 0.45 * clean["gpu_usage_pct"]
        ).round(2)
        return clean

    def train(self, prefer_real: bool = True) -> Dict[str, Any]:
        """Execute full training, evaluation, and joblib model persistence."""
        real_df = self._collect_real_dataframe() if prefer_real else None
        if real_df is not None:
            raw_df = real_df
            dataset_source = "real_sqlite_history"
            limitations = (
                f"Trained on {len(raw_df)} collected SQLite monitoring records from this system."
            )
        else:
            raw_df = self._generate_synthetic_dataset(n_samples=900)
            dataset_source = "synthetic_bootstrap"
            limitations = (
                f"Fewer than {self.MIN_REAL_SAMPLES} real SQLite samples exist; using a clearly "
                "labelled 900-row synthetic bootstrap dataset. Re-train after collecting real hardware "
                "telemetry for host-specific power calibration."
            )

        df = self.clean_and_engineer(raw_df)
        X = df[FEATURE_COLS]
        y_power = df["total_power_w"]
        y_cpu = df["next_cpu_pct"]
        y_gpu = df["next_gpu_pct"]

        X_tr, X_te, yp_tr, yp_te, yc_tr, yc_te, yg_tr, yg_te = train_test_split(
            X, y_power, y_cpu, y_gpu, test_size=0.2, random_state=42
        )

        self.power_model = RandomForestRegressor(n_estimators=90, max_depth=10, random_state=42)
        self.power_model.fit(X_tr, yp_tr)
        p_preds = self.power_model.predict(X_te)

        self.cpu_next_model = RandomForestRegressor(n_estimators=70, max_depth=8, random_state=42)
        self.cpu_next_model.fit(X_tr, yc_tr)
        c_preds = self.cpu_next_model.predict(X_te)

        self.gpu_next_model = RandomForestRegressor(n_estimators=70, max_depth=8, random_state=42)
        self.gpu_next_model.fit(X_tr, yg_tr)
        g_preds = self.gpu_next_model.predict(X_te)

        importances = {
            col: round(float(imp) * 100.0, 2)
            for col, imp in zip(FEATURE_COLS, self.power_model.feature_importances_)
        }

        self.metadata = {
            "trained_at": datetime.now(timezone.utc).isoformat(),
            "algorithm": "RandomForestRegressor (Scikit-learn)",
            "dataset_source": dataset_source,
            "limitations": limitations,
            "training_rows": int(len(X_tr)),
            "test_rows": int(len(X_te)),
            "power_metrics": {
                "r2_score": round(float(r2_score(yp_te, p_preds)), 4),
                "mae_watts": round(float(mean_absolute_error(yp_te, p_preds)), 2),
                "rmse_watts": round(float(root_mean_squared_error(yp_te, p_preds)), 2),
            },
            "cpu_workload_metrics": {
                "mae_pct": round(float(mean_absolute_error(yc_te, c_preds)), 2),
            },
            "gpu_workload_metrics": {
                "mae_pct": round(float(mean_absolute_error(yg_te, g_preds)), 2),
            },
            "feature_importances_pct": importances,
            "model_files": {
                "power_model": str(POWER_MODEL_PATH),
                "cpu_model": str(CPU_MODEL_PATH),
                "gpu_model": str(GPU_MODEL_PATH),
            },
        }

        joblib.dump(self.power_model, POWER_MODEL_PATH)
        joblib.dump(self.cpu_next_model, CPU_MODEL_PATH)
        joblib.dump(self.gpu_next_model, GPU_MODEL_PATH)
        META_PATH.write_text(json.dumps(self.metadata, indent=2), encoding="utf-8")
        return self.metadata

    def load_or_train(self) -> None:
        if (
            POWER_MODEL_PATH.exists()
            and CPU_MODEL_PATH.exists()
            and GPU_MODEL_PATH.exists()
            and META_PATH.exists()
        ):
            try:
                self.power_model = joblib.load(POWER_MODEL_PATH)
                self.cpu_next_model = joblib.load(CPU_MODEL_PATH)
                self.gpu_next_model = joblib.load(GPU_MODEL_PATH)
                self.metadata = json.loads(META_PATH.read_text(encoding="utf-8"))
                return
            except Exception:
                pass
        self.train(prefer_real=True)

    def predict(self, sample: Dict[str, Any], workload_category: str, active_mode: str) -> Dict[str, Any]:
        """Predict total power (W) and next-interval CPU/GPU utilization with tree spread confidence."""
        if self.power_model is None:
            self.load_or_train()

        cpu_u = float(sample.get("cpu_usage_pct") or 0.0)
        gpu_u = float(sample.get("gpu_usage_pct") or 0.0)
        cpu_t = float(sample.get("cpu_temp_c") or 52.0)
        gpu_t = float(sample.get("gpu_temp_c") or 48.0)
        ram_u = float(sample.get("ram_usage_pct") or 50.0)
        cpu_p = float(sample.get("cpu_power_w") or 15.0)
        gpu_p = float(sample.get("gpu_power_w") or 0.0)

        row_df = pd.DataFrame(
            [
                {
                    "cpu_usage_pct": cpu_u,
                    "gpu_usage_pct": gpu_u,
                    "cpu_temp_c": cpu_t,
                    "gpu_temp_c": gpu_t,
                    "ram_usage_pct": ram_u,
                    "cpu_power_w": cpu_p,
                    "gpu_power_w": gpu_p,
                    "workload_code": WORKLOAD_MAP.get(workload_category, 1),
                    "mode_code": MODE_MAP.get(active_mode, 1),
                    "compute_intensity": round(0.55 * cpu_u + 0.45 * gpu_u, 2),
                }
            ]
        )

        # Estimate confidence from Random Forest tree variance
        tree_preds = np.array([t.predict(row_df.values)[0] for t in self.power_model.estimators_])
        pred_power = float(np.mean(tree_preds))
        rel_std = float(np.std(tree_preds) / max(1.0, pred_power))
        confidence = round(float(np.clip((1.0 - rel_std) * 100.0, 55.0, 98.5)), 1)

        pred_cpu = float(self.cpu_next_model.predict(row_df)[0])
        pred_gpu = float(self.gpu_next_model.predict(row_df)[0])

        return {
            "predicted_power_w": round(max(5.0, pred_power), 2),
            "predicted_cpu_pct": round(float(np.clip(pred_cpu, 1.0, 100.0)), 1),
            "predicted_gpu_pct": round(float(np.clip(pred_gpu, 0.0, 100.0)), 1),
            "confidence_pct": confidence,
            "model_source": self.metadata.get("dataset_source", "synthetic_bootstrap"),
        }
