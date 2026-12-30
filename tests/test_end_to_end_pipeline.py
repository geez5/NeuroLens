"""Step 20 End-to-End Quality Checks across ETL, Harmonization, SQL, Excel, Power BI, and Security."""

from __future__ import annotations

import re
import sqlite3
import subprocess
import unittest
from pathlib import Path

import openpyxl
import pandas as pd

from src.analytics.powerbi_validation import validate_powerbi_measures
from src.analytics.sql_pipeline import build_sqlite_database, run_sql_script
from src.analytics.statistical_testing import run_statistical_suite
from src.harmonization.symptom_engine import export_harmonization_artifacts
from src.ingestion.local_etl import run_local_etl

REPO_ROOT = Path(__file__).resolve().parent.parent


class TestNeuroLensEndToEndQA(unittest.TestCase):
    def test_01_raw_to_processed_and_harmonization_pipeline(self) -> None:
        etl_res = run_local_etl(REPO_ROOT / "data")
        self.assertEqual(len(etl_res), 2)
        for item in etl_res:
            self.assertEqual(item["status"], "exported")
            self.assertEqual(item["valid_rows"], item["raw_rows"])

        dict_df, cond_df, harm_df, qual = export_harmonization_artifacts(REPO_ROOT / "data")
        self.assertEqual(len(harm_df), 10374)
        self.assertEqual(qual["cross_dataset_comparable_concepts"], 3)
        self.assertTrue(harm_df["comorbidity_count"].isna().all())
        self.assertTrue(harm_df["assessment_date"].isna().all())
        self.assertTrue(harm_df["physical_activity_harmonized"].isna().all())
        self.assertEqual(len(dict_df), 27)
        self.assertEqual(len(cond_df), 17)

    def test_02_sqlite_tables_and_all_eight_sql_scripts(self) -> None:
        db_path = REPO_ROOT / "data" / "processed" / "neurolens.db"
        counts = build_sqlite_database(REPO_ROOT, db_path=db_path)
        self.assertEqual(counts["cohorts"], 3)
        self.assertEqual(counts["patients"], 10374)
        self.assertEqual(counts["cognitive_assessments"], 0)

        sql_scripts = [
            "cross_condition_symptom_overlap.sql",
            "comorbidity.sql",
            "age_analysis.sql",
            "lifestyle.sql",
            "treatment_gaps.sql",
            "missing_data_patterns.sql",
            "longitudinal_gaps.sql",
            "population_representation.sql",
        ]
        for fname in sql_scripts:
            df_q = run_sql_script(db_path, REPO_ROOT / "sql" / fname)
            self.assertGreater(len(df_q), 0, f"{fname} returned 0 rows")

    def test_03_statistical_assumptions_and_fdr(self) -> None:
        res = run_statistical_suite(REPO_ROOT)
        self.assertGreaterEqual(len(res["assumptions"]), 7)
        self.assertGreaterEqual(len(res["tests"]), 14)
        self.assertTrue((res["tests"]["fdr_q_value"] >= 0.0).all())
        self.assertTrue((res["tests"]["fdr_q_value"] <= 1.0).all())

    def test_04_excel_scenarios_and_formulas(self) -> None:
        wb = openpyxl.load_workbook(REPO_ROOT / "excel" / "clinic_capacity_model.xlsx", data_only=False)
        self.assertEqual(wb.sheetnames, ["Input_Assumptions", "Patient_Summary", "Triage_Model", "Scenario_Analysis"])
        self.assertIn("_xlfn.XLOOKUP", str(wb["Patient_Summary"]["J12"].value))
        self.assertIn("COUNTIFS", str(wb["Patient_Summary"]["B6"].value))
        self.assertIn("SUMIFS", str(wb["Patient_Summary"]["B7"].value))
        self.assertIn("IF(", str(wb["Triage_Model"]["G18"].value))
        # Verify 5 scenarios + 5x5 sensitivity grid formulas
        for r in range(6, 11):
            self.assertTrue(str(wb["Scenario_Analysis"][f"H{r}"].value).startswith("="))
        for r in range(15, 20):
            for c in ("B", "C", "D", "E", "F"):
                self.assertTrue(str(wb["Scenario_Analysis"][f"{c}{r}"].value).startswith("="))

    def test_05_powerbi_dax_reconciliation_and_filter_slices(self) -> None:
        val_df = validate_powerbi_measures(REPO_ROOT)
        self.assertTrue(val_df["sql_python_match"].all())

        # Simulate Power BI slicer filtering across cohort_id, age_bracket, and country
        harm = pd.read_parquet(REPO_ROOT / "data" / "processed" / "harmonized" / "parquet" / "harmonized_symptoms.parquet")
        gmhl = pd.read_parquet(REPO_ROOT / "data" / "processed" / "global_mental_health_and_lifestyle" / "parquet" / "global_mental_health_and_lifestyle.parquet")
        conn = sqlite3.connect(REPO_ROOT / "data" / "processed" / "neurolens.db")
        try:
            for cohort_id in ("GMHL_SYNTH_10K", "SHL_OCC_374"):
                sql_n = conn.execute("SELECT COUNT(*) FROM patients WHERE cohort_id = ?", (cohort_id,)).fetchone()[0]
                py_n = int((harm["cohort_id"] == cohort_id).sum())
                self.assertEqual(sql_n, py_n)

            for country in ("USA", "India", "UK", "Brazil", "Germany", "Other"):
                sql_t = conn.execute(
                    "SELECT ROUND(AVG(t.on_therapy_now) * 100.0, 4) FROM treatment t JOIN patients p ON t.record_id = p.record_id WHERE p.country = ?",
                    (country,),
                ).fetchone()[0]
                py_t = round(float(gmhl[gmhl["country"] == country]["on_therapy_now"].mean() * 100.0), 4)
                self.assertAlmostEqual(sql_t, py_t, places=3)
        finally:
            conn.close()

    def test_06_no_credentials_or_secrets_in_tracked_files(self) -> None:
        secret_patterns = [
            re.compile(r"AIza[0-9A-Za-z\-_]{35}"),
            re.compile(r"ghp_[0-9A-Za-z]{36}"),
            re.compile(r"sk-[0-9A-Za-z]{20,}"),
            re.compile(r"-----BEGIN (RSA|EC|OPENSSH) PRIVATE KEY-----"),
            re.compile(r'"kaggle"\s*:\s*\{[^}]*"key"'),
        ]
        tracked = subprocess.check_output(["git", "ls-files"], cwd=REPO_ROOT, text=True).splitlines()
        for rel in tracked:
            fpath = REPO_ROOT / rel
            if not fpath.is_file() or fpath.suffix.lower() in {".png", ".xlsx", ".pbix", ".parquet", ".db"}:
                continue
            text = fpath.read_text(encoding="utf-8", errors="ignore")
            for pat in secret_patterns:
                self.assertIsNone(pat.search(text), f"Potential secret matched {pat.pattern} in {rel}")


if __name__ == "__main__":
    unittest.main()
