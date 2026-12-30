"""Build and query the NeuroLens SQLite analytical database."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd


def build_sqlite_database(repo_root: Path, db_path: Path | None = None) -> dict[str, int]:
    """Create and populate the 10-table NeuroLens SQLite database from processed Parquet & metadata."""
    data_root = repo_root / "data"
    processed_root = data_root / "processed"
    meta_root = data_root / "metadata"
    schema_path = repo_root / "sql" / "schema.sql"
    target_db = db_path or (processed_root / "neurolens.db")
    target_db.parent.mkdir(parents=True, exist_ok=True)

    mh = pd.read_parquet(processed_root / "global_mental_health_and_lifestyle" / "parquet" / "global_mental_health_and_lifestyle.parquet")
    sl = pd.read_parquet(processed_root / "sleep_health_and_lifestyle" / "parquet" / "sleep_health_and_lifestyle.parquet")
    sym_dict = pd.read_csv(meta_root / "symptom_dictionary.csv", keep_default_na=False)
    cond_map = pd.read_csv(meta_root / "symptom_condition_mapping.csv", keep_default_na=False)

    if target_db.exists():
        target_db.unlink()

    conn = sqlite3.connect(target_db)
    try:
        conn.executescript(schema_path.read_text(encoding="utf-8"))

        # 1. cohorts
        cohorts_df = pd.DataFrame([
            {
                "cohort_id": "GMHL_SYNTH_10K",
                "source_dataset": "global_mental_health_and_lifestyle",
                "provenance": "Synthetic mental health & lifestyle survey (MIT)",
                "license": "MIT",
                "has_longitudinal_visits": 0,
                "has_clinical_diagnosis_records": 0,
                "expected_row_count": len(mh),
            },
            {
                "cohort_id": "SHL_OCC_374",
                "source_dataset": "sleep_health_and_lifestyle",
                "provenance": "Occupational sleep & cardiovascular lifestyle dataset (CC0)",
                "license": "CC0: Public Domain",
                "has_longitudinal_visits": 0,
                "has_clinical_diagnosis_records": 0,
                "expected_row_count": len(sl),
            },
            {
                "cohort_id": "ADNI_PENDING_DUA",
                "source_dataset": "adni",
                "provenance": "Alzheimer's Disease Neuroimaging Initiative (LONI IDA; pending DUA download)",
                "license": "ADNI DUA",
                "has_longitudinal_visits": 1,
                "has_clinical_diagnosis_records": 1,
                "expected_row_count": 0,
            },
        ])
        cohorts_df.to_sql("cohorts", conn, if_exists="append", index=False)

        # 2. patients
        mh_patients = pd.DataFrame({
            "record_id": mh["record_id"],
            "cohort_id": mh["cohort_id"],
            "age": mh["age"],
            "age_bracket": mh["age_bracket"],
            "gender": mh["gender_clean"],
            "country": mh["country"],
            "education": mh["education"],
            "marital_status": mh["marital_status"],
            "income_level": mh["income_level"],
            "employment_status": mh["employment_status"],
            "occupation": None,
        })
        sl_patients = pd.DataFrame({
            "record_id": sl["record_id"],
            "cohort_id": sl["cohort_id"],
            "age": sl["age"],
            "age_bracket": sl["age_bracket"],
            "gender": sl["gender"],
            "country": None,
            "education": None,
            "marital_status": None,
            "income_level": None,
            "employment_status": None,
            "occupation": sl["occupation_clean"],
        })
        pd.concat([mh_patients, sl_patients], ignore_index=True).to_sql("patients", conn, if_exists="append", index=False)

        # 3. assessments
        mh_assess = pd.DataFrame({
            "assessment_id": "ASSESS_" + mh["record_id"].astype(str),
            "record_id": mh["record_id"],
            "cohort_id": mh["cohort_id"],
            "assessment_date": None,
            "assessment_date_source": mh["assessment_date_source"],
            "diagnosis_evidence_type": mh["diagnosis_evidence_type"],
            "data_completeness_score": mh["data_completeness_score"],
            "is_valid_record": mh["is_valid_record"],
        })
        sl_assess = pd.DataFrame({
            "assessment_id": "ASSESS_" + sl["record_id"].astype(str),
            "record_id": sl["record_id"],
            "cohort_id": sl["cohort_id"],
            "assessment_date": None,
            "assessment_date_source": sl["assessment_date_source"],
            "diagnosis_evidence_type": sl["diagnosis_evidence_type"],
            "data_completeness_score": sl["data_completeness_score"],
            "is_valid_record": sl["is_valid_record"],
        })
        pd.concat([mh_assess, sl_assess], ignore_index=True).to_sql("assessments", conn, if_exists="append", index=False)

        # 4. conditions (faithful single-label / self-report representation)
        mh_cond_label = mh.apply(
            lambda r: (
                "Self-Reported Prior Diagnosis"
                if r["previously_diagnosed"] == 1
                else ("Self-Reported Mental Health Issue (No Prior Dx)" if r["has_mental_health_issue"] == 1 else "No Reported Condition")
            ),
            axis=1,
        )
        mh_conds = pd.DataFrame({
            "condition_record_id": "COND_" + mh["record_id"].astype(str),
            "record_id": mh["record_id"],
            "cohort_id": mh["cohort_id"],
            "condition_label": mh_cond_label,
            "condition_source": "previously_diagnosed + has_mental_health_issue",
            "is_clinical_diagnosis": 0,
            "diagnosis_evidence_type": mh["diagnosis_evidence_type"],
        })
        sl_cond_label = sl["sleep_disorder_clean"].replace({"None": "No Reported Condition"})
        sl_conds = pd.DataFrame({
            "condition_record_id": "COND_" + sl["record_id"].astype(str),
            "record_id": sl["record_id"],
            "cohort_id": sl["cohort_id"],
            "condition_label": sl_cond_label,
            "condition_source": "sleep_disorder_clean",
            "is_clinical_diagnosis": 0,
            "diagnosis_evidence_type": sl["diagnosis_evidence_type"],
        })
        pd.concat([mh_conds, sl_conds], ignore_index=True).to_sql("conditions", conn, if_exists="append", index=False)

        # 5. symptom_mappings
        cond_lookup = cond_map.set_index("standardized_symptom").to_dict(orient="index")
        mapping_rows = []
        for i, row in sym_dict.iterrows():
            # Match conceptual condition row where possible
            cname = row["standardized_symptom"]
            matched = cond_lookup.get(cname) or cond_lookup.get(
                "Restlessness (conceptual gap)" if "Restlessness" in cname else "", {}
            )
            mapping_rows.append({
                "mapping_id": f"MAP_{i + 1:03d}",
                "concept_id": row["concept_id"],
                "standardized_symptom": cname,
                "hitop_rdoc_domain": row["hitop_rdoc_domain"],
                "source_dataset": row["source_dataset"],
                "source_column": row["source_column"],
                "source_instrument": row["source_instrument"],
                "original_scale": row["original_scale"],
                "equivalence_tier": row["equivalence_tier"],
                "mapping_confidence": row["mapping_confidence"],
                "is_ambiguous_or_unmapped": int(row["is_ambiguous_or_unmapped"]),
                "adhd_mapped": matched.get("ADHD", "Unmapped"),
                "anxiety_mapped": matched.get("Anxiety", "Unmapped"),
                "depression_mapped": matched.get("Depression", "Unmapped"),
                "sleep_disorders_mapped": matched.get("Sleep_Disorders", "Unmapped"),
                "ocd_mapped": matched.get("OCD", "Unmapped"),
                "adrd_mci_mapped": matched.get("ADRD_MCI", "Unmapped"),
            })
        pd.DataFrame(mapping_rows).to_sql("symptom_mappings", conn, if_exists="append", index=False)

        # 6. symptoms (tidy long observations for all mapped symptom/stress/sleep severity fields)
        mh_symptom_specs = [
            ("SYM_DEPR_MOOD", "Depressed mood / sadness", "feeling_sad_down", "0-10", 10.0, 0.0, 6.0),
            ("SYM_ANHEDONIA", "Anhedonia / loss of interest", "loss_of_interest", "0-10", 10.0, 0.0, 6.0),
            ("SYM_SLEEP_DISTURBANCE", "Sleep disturbance", "sleep_trouble", "0-10", 10.0, 0.0, 6.0),
            ("SYM_FATIGUE", "Fatigue / low energy", "fatigue", "0-10", 10.0, 0.0, 6.0),
            ("SYM_APPETITE", "Appetite disturbance", "poor_appetite_or_overeating", "0-10", 10.0, 0.0, 6.0),
            ("SYM_WORTHLESSNESS", "Worthlessness / negative self-view", "feeling_worthless", "0-10", 10.0, 0.0, 6.0),
            ("SYM_CONC_DIFF", "Concentration difficulty", "concentration_difficulty", "0-10", 10.0, 0.0, 6.0),
            ("SYM_ANXIETY", "Anxiety / nervousness", "anxious_nervous", "0-10", 10.0, 0.0, 6.0),
            ("SYM_MOOD_LABILITY", "Mood lability", "mood_swings", "0-10", 10.0, 0.0, 6.0),
            ("SYM_IRRITABILITY", "Irritability", "irritability", "0-10", 10.0, 0.0, 6.0),
            ("SYM_OBSESSIONS", "Obsessive thoughts", "obsessive_thoughts", "0-10", 10.0, 0.0, 6.0),
            ("SYM_COMPULSIONS", "Compulsive behavior", "compulsive_behavior", "0-10", 10.0, 0.0, 6.0),
            ("SYM_PANIC", "Panic attacks", "panic_attacks", "0-4 count", 4.0, 0.0, 1.0),
            ("SYM_STRESS_PERCEIVED", "Perceived stress", "work_stress_level", "1-10", 9.0, 1.0, 7.0),
            ("SYM_LONELINESS", "Loneliness", "loneliness", "1-10", 9.0, 1.0, 7.0),
        ]
        symptom_frames = []
        for cid, cname, col, scale, denom, offset, elev_thresh in mh_symptom_specs:
            vals = mh[col].astype(float)
            symptom_frames.append(pd.DataFrame({
                "record_id": mh["record_id"],
                "cohort_id": mh["cohort_id"],
                "concept_id": cid,
                "standardized_symptom": cname,
                "raw_column": col,
                "raw_value": vals,
                "raw_scale": scale,
                "normalized_value": ((vals - offset) / denom).round(4) if cid != "SYM_PANIC" else None,
                "is_elevated_symptom": (vals >= elev_thresh).astype(int),
            }))

        # Sleep Health sleep disturbance (reverse-coded quality) and stress
        sl_qual = sl["quality_of_sleep"].astype(float)
        symptom_frames.append(pd.DataFrame({
            "record_id": sl["record_id"],
            "cohort_id": sl["cohort_id"],
            "concept_id": "SYM_SLEEP_DISTURBANCE",
            "standardized_symptom": "Sleep disturbance",
            "raw_column": "quality_of_sleep",
            "raw_value": sl_qual,
            "raw_scale": "1-10 nominal / 4-9 observed (higher=better)",
            "normalized_value": ((10.0 - sl_qual) / 9.0).round(4),
            "is_elevated_symptom": (sl_qual <= 5.0).astype(int),
        }))
        sl_stress = sl["stress_level"].astype(float)
        symptom_frames.append(pd.DataFrame({
            "record_id": sl["record_id"],
            "cohort_id": sl["cohort_id"],
            "concept_id": "SYM_STRESS_PERCEIVED",
            "standardized_symptom": "Perceived stress",
            "raw_column": "stress_level",
            "raw_value": sl_stress,
            "raw_scale": "1-10 nominal / 3-8 observed (higher=worse)",
            "normalized_value": ((sl_stress - 1.0) / 9.0).round(4),
            "is_elevated_symptom": (sl_stress >= 7.0).astype(int),
        }))
        pd.concat(symptom_frames, ignore_index=True).to_sql("symptoms", conn, if_exists="append", index=False)

        # 7. lifestyle
        mh_life = pd.DataFrame({
            "record_id": mh["record_id"],
            "cohort_id": mh["cohort_id"],
            "sleep_hours_raw": mh["sleep_hours_night_raw"],
            "sleep_hours_harmonized": mh["sleep_hours_night"],
            "sleep_category": mh["sleep_category"],
            "sleep_impairment_norm": (mh["sleep_trouble"].astype(float) / 10.0).round(4),
            "stress_raw": mh["work_stress_level_raw"],
            "stress_norm": ((mh["work_stress_level"].astype(float) - 1.0) / 9.0).round(4),
            "screen_time_hours_day": mh["screen_time_hours_day"],
            "screen_time_category": mh["screen_time_category"],
            "social_media_hours_day": mh["social_media_hours_day"],
            "exercise_per_week": mh["exercise_per_week"],
            "exercise_sessions_per_week_est": mh["exercise_sessions_per_week_est"],
            "physical_activity_level_raw": None,
            "daily_steps": None,
            "caffeine_drinks_day": mh["caffeine_drinks_day"],
            "alcohol_frequency": mh["alcohol_frequency"],
            "smoking": mh["smoking"],
            "diet_quality": mh["diet_quality"],
            "work_hours_per_week": mh["work_hours_per_week"],
            "remote_work": mh["remote_work"],
            "bmi_category_clean": None,
            "systolic_bp": None,
            "diastolic_bp": None,
            "heart_rate": None,
        })
        sl_life = pd.DataFrame({
            "record_id": sl["record_id"],
            "cohort_id": sl["cohort_id"],
            "sleep_hours_raw": sl["sleep_duration_raw"],
            "sleep_hours_harmonized": sl["sleep_duration"],
            "sleep_category": sl["sleep_category"],
            "sleep_impairment_norm": ((10.0 - sl["quality_of_sleep"].astype(float)) / 9.0).round(4),
            "stress_raw": sl["stress_level_raw"],
            "stress_norm": ((sl["stress_level"].astype(float) - 1.0) / 9.0).round(4),
            "screen_time_hours_day": None,
            "screen_time_category": sl["screen_time_category"],
            "social_media_hours_day": None,
            "exercise_per_week": None,
            "exercise_sessions_per_week_est": None,
            "physical_activity_level_raw": sl["physical_activity_level_raw"],
            "daily_steps": sl["daily_steps"],
            "caffeine_drinks_day": None,
            "alcohol_frequency": None,
            "smoking": None,
            "diet_quality": None,
            "work_hours_per_week": None,
            "remote_work": None,
            "bmi_category_clean": sl["bmi_category_clean"],
            "systolic_bp": sl["systolic_bp"],
            "diastolic_bp": sl["diastolic_bp"],
            "heart_rate": sl["heart_rate"],
        })
        pd.concat([mh_life, sl_life], ignore_index=True).to_sql("lifestyle", conn, if_exists="append", index=False)

        # 8. treatment (Mental Health dataset records treatment/support; Sleep dataset uncollected -> NULL)
        mh_treat = pd.DataFrame({
            "record_id": mh["record_id"],
            "cohort_id": mh["cohort_id"],
            "previously_diagnosed": mh["previously_diagnosed"],
            "ever_sought_treatment": mh["ever_sought_treatment"],
            "on_therapy_now": mh["on_therapy_now"],
            "on_medication": mh["on_medication"],
            "company_mental_health_support": mh["company_mental_health_support"],
            "discuss_mental_health": mh["discuss_mental_health"],
            "financial_stress": mh["financial_stress"],
            "has_mental_health_issue": mh["has_mental_health_issue"],
            "self_harm_thoughts": mh["self_harm_thoughts"],
            "suicidal_thoughts": mh["suicidal_thoughts"],
        })
        sl_treat = pd.DataFrame({
            "record_id": sl["record_id"],
            "cohort_id": sl["cohort_id"],
            "previously_diagnosed": None,
            "ever_sought_treatment": None,
            "on_therapy_now": None,
            "on_medication": None,
            "company_mental_health_support": None,
            "discuss_mental_health": None,
            "financial_stress": None,
            "has_mental_health_issue": sl["has_sleep_disorder"],
            "self_harm_thoughts": None,
            "suicidal_thoughts": None,
        })
        pd.concat([mh_treat, sl_treat], ignore_index=True).to_sql("treatment", conn, if_exists="append", index=False)

        # 9. cognitive_assessments stays empty (0 rows) until ADNI DUA tables are added

        # 10. data_quality
        mh_dq = pd.DataFrame({
            "quality_id": "DQ_" + mh["record_id"].astype(str),
            "record_id": mh["record_id"],
            "cohort_id": mh["cohort_id"],
            "data_completeness_score": mh["data_completeness_score"],
            "is_valid_record": mh["is_valid_record"],
            "validation_issues": mh["validation_issues"],
            "assessment_date_available": 0,
            "comorbidity_evaluable": 0,
            "comorbidity_count": None,
            "comorbidity_status": mh["comorbidity_status"],
            "symptom_burden": mh["symptom_burden"],
        })
        sl_dq = pd.DataFrame({
            "quality_id": "DQ_" + sl["record_id"].astype(str),
            "record_id": sl["record_id"],
            "cohort_id": sl["cohort_id"],
            "data_completeness_score": sl["data_completeness_score"],
            "is_valid_record": sl["is_valid_record"],
            "validation_issues": sl["validation_issues"],
            "assessment_date_available": 0,
            "comorbidity_evaluable": 0,
            "comorbidity_count": None,
            "comorbidity_status": sl["comorbidity_status"],
            "symptom_burden": None,
        })
        pd.concat([mh_dq, sl_dq], ignore_index=True).to_sql("data_quality", conn, if_exists="append", index=False)

        conn.commit()

        tables = [
            "cohorts",
            "patients",
            "assessments",
            "conditions",
            "symptoms",
            "symptom_mappings",
            "lifestyle",
            "treatment",
            "cognitive_assessments",
            "data_quality",
        ]
        counts = {
            t: int(conn.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0])
            for t in tables
        }
        return counts
    finally:
        conn.close()


def run_sql_script(db_path: Path, sql_path: Path) -> pd.DataFrame:
    """Execute a SQL file against SQLite and return the result as a DataFrame."""
    query = sql_path.read_text(encoding="utf-8")
    conn = sqlite3.connect(db_path)
    try:
        return pd.read_sql_query(query, conn)
    finally:
        conn.close()
