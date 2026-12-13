"""Comprehensive test suite for Smarter Chips, Lower Power v2 (Gaming & Coding)."""

from __future__ import annotations

import os
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
for entry in (str(PROJECT_ROOT), str(BACKEND_DIR)):
    if entry not in sys.path:
        sys.path.insert(0, entry)

_TMP_DB = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_TMP_DB.close()
os.environ["SC_DB_PATH"] = _TMP_DB.name

try:
    from fastapi.testclient import TestClient  # noqa: E402
    from backend.app import app, advisor, hardware_monitor, ml_pipeline, simulator  # noqa: E402
    from backend.database import db  # noqa: E402
except ModuleNotFoundError as exc:
    raise SystemExit(
        f"Missing dependency ({exc}). Run with project .venv:\n"
        "  .\\.venv\\Scripts\\python.exe -m unittest discover -s tests -v"
    ) from exc


class TestSmarterChipsV2(unittest.TestCase):
    @classmethod
    def tearDownClass(cls) -> None:
        try:
            os.unlink(_TMP_DB.name)
        except OSError:
            pass

    def setUp(self) -> None:
        self.client = TestClient(app)
        db.clear_monitoring_history()
        db.update_settings({"auto_detection": True, "ai_enabled": True, "simulation_mode": False})

    def test_hardware_monitor_provenance(self) -> None:
        snap = hardware_monitor.collect()
        self.assertEqual(snap["source"], "hardware")
        self.assertIn("sensor_status", snap)
        self.assertEqual(snap["sensor_status"]["cpu_usage"], "measured")
        self.assertIn(snap["sensor_status"]["cpu_temp"], ("measured", "unavailable"))

    def test_simulation_gaming_and_coding_modes(self) -> None:
        g = simulator.step(scenario="gaming", active_mode="GAMING MODE", ai_enabled=True)
        self.assertEqual(g["source"], "simulation")
        self.assertGreater(g["gpu_usage_pct"], 20.0)

        c = simulator.step(scenario="coding_compile", active_mode="CODING MODE", ai_enabled=True)
        self.assertEqual(c["source"], "simulation")
        self.assertGreater(c["cpu_usage_pct"], 25.0)

    def test_multi_signal_auto_mode_detection(self) -> None:
        gaming_sample = {
            "cpu_usage_pct": 66.0,
            "gpu_usage_pct": 88.0,
            "ram_usage_pct": 70.0,
            "fps": 105.0,
            "processes": [{"pid": 1, "name": "Cyberpunk2077.exe", "cpu_pct": 42.0, "ram_pct": 25.0}],
        }
        det_g = advisor.detect_workload(gaming_sample, db.DEFAULT_GAMING_APPS, db.DEFAULT_CODING_APPS)
        self.assertEqual(det_g["workload_category"], "Gaming")

        coding_sample = {
            "cpu_usage_pct": 42.0,
            "gpu_usage_pct": 8.0,
            "ram_usage_pct": 54.0,
            "fps": None,
            "processes": [
                {"pid": 2, "name": "Code.exe", "cpu_pct": 14.0, "ram_pct": 12.0},
                {"pid": 3, "name": "cl.exe", "cpu_pct": 22.0, "ram_pct": 4.0},
            ],
        }
        det_c = advisor.detect_workload(coding_sample, db.DEFAULT_GAMING_APPS, db.DEFAULT_CODING_APPS)
        self.assertEqual(det_c["workload_category"], "Coding")
        self.assertEqual(det_c["coding_substate"], "Active Compilation / Build")

    def test_ml_pipeline_train_and_predict(self) -> None:
        meta = ml_pipeline.train(prefer_real=False)
        self.assertIn("power_metrics", meta)
        self.assertGreater(meta["power_metrics"]["r2_score"], 0.70)
        pred = ml_pipeline.predict(
            {"cpu_usage_pct": 50, "gpu_usage_pct": 70, "cpu_temp_c": 65, "gpu_temp_c": 66, "ram_usage_pct": 60, "cpu_power_w": 28, "gpu_power_w": 62},
            workload_category="Gaming",
            active_mode="GAMING MODE",
        )
        self.assertGreater(pred["predicted_power_w"], 10.0)
        self.assertGreaterEqual(pred["confidence_pct"], 55.0)

    def test_rest_apis_database_csv_and_power_restore(self) -> None:
        self.assertEqual(self.client.get("/api/health").status_code, 200)

        # Switch to simulation mode and tick Gaming & Coding
        self.client.post("/api/settings", json={"simulation_mode": True, "simulation_scenario": "gaming"})
        t1 = self.client.post("/api/monitoring/tick")
        self.assertEqual(t1.status_code, 200)
        self.assertEqual(t1.json()["telemetry"]["source"], "simulation")

        # Preview & Confirmation Gate
        prev = self.client.post("/api/control/preview", json={"mode": "CODING MODE", "confirmed": False})
        self.assertEqual(prev.status_code, 200)
        self.assertTrue(prev.json()["requires_confirmation"])

        unconfirmed = self.client.post("/api/control/apply", json={"mode": "CODING MODE", "confirmed": False})
        self.assertEqual(unconfirmed.status_code, 200)
        self.assertFalse(unconfirmed.json()["applied"])

        # Restore endpoint
        rest = self.client.post("/api/control/restore", json={"confirmed": True})
        self.assertEqual(rest.status_code, 200)

        # Analytics & Predictions
        an = self.client.get("/api/analytics?window=30m&source=all")
        self.assertEqual(an.status_code, 200)
        self.assertGreaterEqual(an.json()["analytics"]["total_records"], 1)

        pr = self.client.get("/api/predictions")
        self.assertEqual(pr.status_code, 200)
        self.assertGreaterEqual(len(pr.json()["predictions"]), 1)

        # CSV & ZIP export
        csv_r = self.client.get("/api/history/export.csv")
        self.assertEqual(csv_r.status_code, 200)
        self.assertIn(b"workload_category,active_mode", csv_r.content)

        zip_r = self.client.get("/download-project.zip")
        self.assertEqual(zip_r.status_code, 200)
        self.assertTrue(zip_r.content.startswith(b"PK"))


if __name__ == "__main__":
    unittest.main()
