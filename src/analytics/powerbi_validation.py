"""Step 18: Cross-validate Power BI DAX measure values across SQLite and Python Parquet."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pandas as pd


def validate_powerbi_measures(repo_root: Path) -> pd.DataFrame:
    """Compute all Step 17 DAX measures independently via SQLite and Python Parquet and verify parity."""
    db_path = repo_root / "data" / "processed" / "neurolens.db"
    harm_pq = repo_root / "data" / "processed" / "harmonized" / "parquet" / "harmonized_symptoms.parquet"
    gmhl_pq = repo_root / "data" / "processed" / "global_mental_health_and_lifestyle" / "parquet" / "global_mental_health_and_lifestyle.parquet"
    dict_csv = repo_root / "data" / "metadata" / "symptom_dictionary.csv"

    harm = pd.read_parquet(harm_pq)
    gmhl = pd.read_parquet(gmhl_pq)
    sdict = pd.read_csv(dict_csv, keep_default_na=False)

    conn = sqlite3.connect(db_path)
    try:
        sql_total = int(conn.execute("SELECT COUNT(DISTINCT record_id) FROM patients").fetchone()[0])
        sql_active_concepts = int(conn.execute("SELECT COUNT(DISTINCT concept_id) FROM symptom_mappings WHERE source_dataset != 'none_in_collected_sources'").fetchone()[0])
        sql_comp_concepts = int(conn.execute("SELECT COUNT(DISTINCT concept_id) FROM symptom_mappings WHERE equivalence_tier IN ('equivalent', 'partially_equivalent')").fetchone()[0])
        sql_harm_cov = round(sql_comp_concepts / sql_active_concepts * 100.0, 2)
        sql_row_harm_cov = round(float(conn.execute("SELECT AVG(CASE WHEN sleep_hours_harmonized IS NOT NULL AND stress_norm IS NOT NULL THEN 1.0 ELSE 0.0 END) * 100.0 FROM lifestyle").fetchone()[0]), 2)
        sql_comp_rate = round(float(conn.execute("SELECT AVG(data_completeness_score) * 100.0 FROM data_quality").fetchone()[0]), 2)
        sql_therapy_rate = round(float(conn.execute("SELECT AVG(on_therapy_now) * 100.0 FROM treatment WHERE on_therapy_now IS NOT NULL").fetchone()[0]), 2)
        sql_sought_rate = round(float(conn.execute("SELECT AVG(ever_sought_treatment) * 100.0 FROM treatment WHERE ever_sought_treatment IS NOT NULL").fetchone()[0]), 2)
        sql_active_care = round(float(conn.execute("SELECT AVG(CASE WHEN on_therapy_now=1 OR on_medication=1 THEN 1.0 ELSE 0.0 END) * 100.0 FROM treatment WHERE on_therapy_now IS NOT NULL").fetchone()[0]), 2)
        sql_comorb_eval = int(conn.execute("SELECT COUNT(*) FROM data_quality WHERE comorbidity_count IS NOT NULL").fetchone()[0])
        sql_high_burden = round(float(conn.execute("SELECT AVG(CASE WHEN symptom_burden >= 66.0 THEN 1.0 ELSE 0.0 END) * 100.0 FROM data_quality WHERE symptom_burden IS NOT NULL").fetchone()[0]), 2)
        sql_high_burden_60 = round(float(conn.execute("SELECT AVG(CASE WHEN symptom_burden >= 60.0 THEN 1.0 ELSE 0.0 END) * 100.0 FROM data_quality WHERE symptom_burden IS NOT NULL").fetchone()[0]), 2)
    finally:
        conn.close()

    # Python Parquet calculation
    py_total = int(harm["record_id"].nunique())
    active_d = sdict[sdict["source_dataset"] != "none_in_collected_sources"]
    comp_d = active_d[active_d["equivalence_tier"].isin(["equivalent", "partially_equivalent"])]
    py_harm_cov = round(comp_d["concept_id"].nunique() / active_d["concept_id"].nunique() * 100.0, 2)
    py_row_harm_cov = round(float((harm["sleep_hours_harmonized"].notna() & harm["stress_norm"].notna()).mean() * 100.0), 2)
    py_comp_rate = round(float(harm["data_completeness_score"].mean() * 100.0), 2)
    py_therapy_rate = round(float(gmhl["on_therapy_now"].mean() * 100.0), 2)
    py_sought_rate = round(float(gmhl["ever_sought_treatment"].mean() * 100.0), 2)
    py_active_care = round(float(((gmhl["on_therapy_now"] == 1) | (gmhl["on_medication"] == 1)).mean() * 100.0), 2)
    py_comorb_eval = int(harm["comorbidity_count"].notna().sum())
    py_high_burden = round(float((harm["symptom_burden_0_100"].dropna() >= 66.0).mean() * 100.0), 2)
    py_high_burden_60 = round(float((harm["symptom_burden_0_100"].dropna() >= 60.0).mean() * 100.0), 2)

    rows = [
        ("Total Participants", sql_total, py_total, "count", "GMHL (10,000) + SHL (374); ADNI pending (0)"),
        ("Symptom Harmonization Coverage (Concept Overlap %)", sql_harm_cov, py_harm_cov, "%", "3 of 22 active standardized concepts comparable across both cohorts"),
        ("Row-Level Sleep/Stress Harmonization Coverage (%)", sql_row_harm_cov, py_row_harm_cov, "%", "10,374 of 10,374 rows with harmonized sleep & stress"),
        ("Data Completeness Rate (%)", sql_comp_rate, py_comp_rate, "%", "Mean core schema completeness across source fields"),
        ("Therapy Access Rate (%)", sql_therapy_rate, py_therapy_rate, "%", "1,910 / 10,000 on_therapy_now=1 in GMHL (SHL uncollected)"),
        ("Ever Sought Treatment Rate (%)", sql_sought_rate, py_sought_rate, "%", "3,622 / 10,000 ever_sought_treatment=1 in GMHL"),
        ("Any Active Care Rate (Therapy or Meds %)", sql_active_care, py_active_care, "%", "3,394 / 10,000 on therapy or medication in GMHL"),
        ("Comorbidity Rate (Evaluable Multi-Dx Records)", sql_comorb_eval, py_comorb_eval, "evaluable_n", "0 evaluable multi-diagnosis records -> DAX returns BLANK()"),
        ("High Symptom Burden Rate (>=66/100 %)", sql_high_burden, py_high_burden, "%", "High tier (>=66) among 10,000 GMHL respondents"),
        ("Elevated Symptom Burden Rate (>=60/100 %)", sql_high_burden_60, py_high_burden_60, "%", "Sensitivity threshold (>=60) among 10,000 GMHL respondents"),
    ]

    val_df = pd.DataFrame(rows, columns=["measure_name", "sql_value", "python_value", "unit", "notes"])
    val_df["sql_python_match"] = val_df["sql_value"] == val_df["python_value"]
    out_csv = repo_root / "outputs" / "summary_tables" / "powerbi_dax_validation.csv"
    val_df.to_csv(out_csv, index=False)
    return val_df


if __name__ == "__main__":
    df = validate_powerbi_measures(Path("."))
    print(df.to_string(index=False))
