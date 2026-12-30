"""Unit tests for longitudinal ADNI cognitive analytics module (uses ephemeral test fixtures only)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from src.analytics.adni_cognitive import analyze_adni_table, run_cognitive_analytics


class TestAdniCognitiveAnalytics(unittest.TestCase):
    def test_empty_adni_dir_returns_pending_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            res = run_cognitive_analytics(root / "data", root / "outputs")
            self.assertEqual(res["status"], "PENDING_PERMITTED_ADNI_DATA")
            self.assertEqual(res["adni_files_found"], 0)
            self.assertTrue((root / "data" / "metadata" / "adni_longitudinal_readiness.json").exists())

    def test_analyze_adni_table_all_steps_on_fixture(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            adni_dir = root / "data" / "raw" / "adni"
            adni_dir.mkdir(parents=True)
            csv_path = adni_dir / "ADNIMERGE_fixture.csv"

            fixture = pd.DataFrame([
                {"PTID": "001_S_0001", "EXAMDATE": "2020-01-10", "VISCODE": "bl", "DX": "CN", "MMSE": 29, "CDRSB": 0.0, "ADAS13": 6.0},
                {"PTID": "001_S_0001", "EXAMDATE": "2021-01-10", "VISCODE": "m12", "DX": "CN", "MMSE": 28, "CDRSB": 0.5, "ADAS13": 7.0},
                {"PTID": "001_S_0002", "EXAMDATE": "2020-02-01", "VISCODE": "bl", "DX": "MCI", "MMSE": 26, "CDRSB": 1.5, "ADAS13": 14.0},
                {"PTID": "001_S_0002", "EXAMDATE": "2021-02-01", "VISCODE": "m12", "DX": "MCI", "MMSE": 24, "CDRSB": 2.5, "ADAS13": 18.0},
                {"PTID": "001_S_0003", "EXAMDATE": "2020-03-01", "VISCODE": "bl", "DX": "AD", "MMSE": 21, "CDRSB": 5.0, "ADAS13": 27.0},
            ])
            fixture.to_csv(csv_path, index=False)

            charts_dir = root / "outputs" / "charts"
            summary_dir = root / "outputs" / "summary_tables"
            res = analyze_adni_table(csv_path, charts_dir=charts_dir, summary_dir=summary_dir)

            self.assertEqual(res["status"], "analyzed")
            self.assertEqual(res["unique_participants"], 3)
            self.assertEqual(res["single_visit_participants"], 1)
            self.assertEqual(res["multi_visit_participants"], 2)
            self.assertIn("MMSE", res["cognitive_variables_found"])
            self.assertTrue((charts_dir / "adni_cognitive_trajectories.png").exists())
            self.assertTrue((summary_dir / "adni_missing_followups.csv").exists())
            self.assertTrue((summary_dir / "adni_within_participant_changes.csv").exists())
            self.assertTrue((summary_dir / "adni_diagnostic_group_summary.csv").exists())


if __name__ == "__main__":
    unittest.main()
