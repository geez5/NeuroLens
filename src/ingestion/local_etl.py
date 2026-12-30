"""Local pandas + PyArrow ETL & feature engineering runner mirroring the PySpark pipeline."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from src.harmonization.features import (
    CORE_SYMPTOM_COLS,
    classify_age_bracket,
    classify_screen_time_category,
    classify_sleep_category,
)
from src.ingestion.schemas import RAW_DATASET_SPECS
from src.preprocessing.cleaning import to_snake_case

NA_TOKENS = {"", "na", "n/a", "null", "nan"}


def _clean_string_series(series: pd.Series, preserve_none: bool = False) -> pd.Series:
    s = series.astype(str).str.strip()
    if preserve_none:
        mask_na = series.isna() | s.str.lower().isin(NA_TOKENS)
    else:
        mask_na = series.isna() | s.str.lower().isin(NA_TOKENS | {"none"})
    return s.where(~mask_na, other=pd.NA)


def _apply_range_rules(
    df: pd.DataFrame,
    rules: list[tuple[str, float, float]],
    issues_per_row: list[list[str]],
    preserve_raw: bool = True,
) -> pd.DataFrame:
    extra_cols: dict[str, Any] = {}
    for col, lo, hi in rules:
        if preserve_raw:
            extra_cols[f"{col}_raw"] = df[col]
        numeric_col = pd.to_numeric(df[col], errors="coerce")
        invalid_mask = numeric_col.notna() & ((numeric_col < lo) | (numeric_col > hi))
        for idx in df.index[invalid_mask]:
            issues_per_row[idx].append(f"{col}_out_of_range")
        cleaned = numeric_col.where(~invalid_mask, other=np.nan)
        df[col] = cleaned
        extra_cols[f"{col}_is_missing"] = cleaned.isna().astype(int)
    return pd.concat([df, pd.DataFrame(extra_cols, index=df.index)], axis=1)


def _apply_categorical_checks(
    df: pd.DataFrame,
    domains: dict[str, set[str]],
    issues_per_row: list[list[str]],
) -> None:
    for col, allowed in domains.items():
        bad_mask = df[col].notna() & (~df[col].isin(allowed))
        for idx in df.index[bad_mask]:
            issues_per_row[idx].append(f"{col}_unexpected_category")


def process_mental_health_local(csv_path: Path, cohort_id: str = "GMHL_SYNTH_10K") -> tuple[pd.DataFrame, dict[str, Any]]:
    """Run cleaning, validation, lineage, and Step 7 feature engineering on Mental Health CSV."""
    df = pd.read_csv(csv_path, keep_default_na=False)
    df.columns = [to_snake_case(c) for c in df.columns]
    raw_count = len(df)
    core_cols = list(df.columns)

    df = df.drop_duplicates().reset_index(drop=True)
    dedup_count = len(df)

    string_cols = [
        "gender",
        "country",
        "education",
        "marital_status",
        "income_level",
        "employment_status",
        "remote_work",
        "company_mental_health_support",
        "exercise_per_week",
        "alcohol_frequency",
        "smoking",
        "diet_quality",
        "discuss_mental_health",
    ]
    raw_string_cols: dict[str, Any] = {}
    for col in string_cols:
        df[col] = _clean_string_series(df[col], preserve_none=False)
        raw_string_cols[f"{col}_raw"] = df[col]

    exercise_map = {"Never": 0.0, "1-2 times": 1.5, "3-4 times": 3.5, "5+ times": 5.5}
    raw_string_cols["gender_clean"] = df["gender"].fillna("Missing")
    raw_string_cols["exercise_sessions_per_week_est"] = df["exercise_per_week"].map(exercise_map)
    df = pd.concat([df, pd.DataFrame(raw_string_cols, index=df.index)], axis=1)

    issues: list[list[str]] = [[] for _ in range(len(df))]
    range_rules = [
        ("age", 18, 100),
        ("work_hours_per_week", 0, 112),
        ("job_satisfaction", 1, 10),
        ("work_stress_level", 1, 10),
        ("work_life_balance", 1, 10),
        ("ever_bullied_at_work", 0, 1),
        ("sleep_hours_night", 0.0, 24.0),
        ("caffeine_drinks_day", 0, 20),
        ("screen_time_hours_day", 0.0, 24.0),
        ("social_media_hours_day", 0.0, 24.0),
        ("hobby_time_hours_week", 0, 100),
        ("financial_stress", 1, 10),
        ("feeling_sad_down", 0, 10),
        ("loss_of_interest", 0, 10),
        ("sleep_trouble", 0, 10),
        ("fatigue", 0, 10),
        ("poor_appetite_or_overeating", 0, 10),
        ("feeling_worthless", 0, 10),
        ("concentration_difficulty", 0, 10),
        ("anxious_nervous", 0, 10),
        ("panic_attacks", 0, 4),
        ("mood_swings", 0, 10),
        ("irritability", 0, 10),
        ("obsessive_thoughts", 0, 10),
        ("compulsive_behavior", 0, 10),
        ("self_harm_thoughts", 0, 1),
        ("suicidal_thoughts", 0, 1),
        ("family_history_mental_illness", 0, 1),
        ("previously_diagnosed", 0, 1),
        ("ever_sought_treatment", 0, 1),
        ("on_therapy_now", 0, 1),
        ("on_medication", 0, 1),
        ("trauma_history", 0, 1),
        ("social_support", 1, 10),
        ("close_friends_count", 0, 50),
        ("feel_understood", 1, 10),
        ("loneliness", 1, 10),
        ("has_mental_health_issue", 0, 1),
    ]
    df = _apply_range_rules(df, range_rules, issues, preserve_raw=True)

    categorical_domains = {
        "gender": {"Female", "Male", "Non-binary", "Prefer not to say"},
        "income_level": {"Low", "Middle", "High"},
        "remote_work": {"No", "Hybrid", "Yes"},
        "company_mental_health_support": {"No", "Not sure", "Yes"},
        "exercise_per_week": {"Never", "1-2 times", "3-4 times", "5+ times"},
        "alcohol_frequency": {"Never", "Rarely", "Weekly", "Daily"},
        "smoking": {"Never", "Former", "Current"},
        "diet_quality": {"Poor", "Average", "Good", "Excellent"},
        "discuss_mental_health": {"Never", "Rarely", "Sometimes", "Yes easily"},
    }
    _apply_categorical_checks(df, categorical_domains, issues)

    sym_mat = df[list(CORE_SYMPTOM_COLS)].astype(float)
    symptom_burden = (sym_mat.mean(axis=1, skipna=True) * 10.0).round(2)
    now_utc = datetime.now(timezone.utc).isoformat()

    engineered_df = pd.DataFrame(
        {
            "validation_issues": ["|".join(x) for x in issues],
            "is_valid_record": [1 if len(x) == 0 else 0 for x in issues],
            "source_dataset": "global_mental_health_and_lifestyle",
            "cohort_id": cohort_id,
            "etl_pipeline_version": "1.0.0",
            "ingested_at_utc": now_utc,
            "record_id": [f"{cohort_id}_{i + 1}" for i in range(len(df))],
            "age_bracket": df["age"].apply(classify_age_bracket),
            "sleep_category": df["sleep_hours_night"].apply(classify_sleep_category),
            "screen_time_category": df["screen_time_hours_day"].apply(classify_screen_time_category),
            "symptom_burden": symptom_burden,
            "symptom_burden_tier": np.where(
                symptom_burden.isna(),
                "Not Collected",
                np.where(
                    symptom_burden < 33.0,
                    "Low (<33)",
                    np.where(symptom_burden < 66.0, "Moderate (33-66)", "High (>=66)"),
                ),
            ),
            "data_completeness_score": df[core_cols].notna().mean(axis=1).round(4),
            "diagnosis_evidence_type": np.where(
                df["previously_diagnosed"] == 1,
                "self_reported_prior_diagnosis",
                np.where(
                    df["has_mental_health_issue"] == 1,
                    "self_reported_symptoms_only",
                    "no_reported_condition",
                ),
            ),
            "assessment_date": pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]"),
            "assessment_date_source": "not_available_in_source",
            "comorbidity_count": pd.Series([pd.NA] * len(df), index=df.index, dtype="Int64"),
            "comorbidity_status": "not_evaluable_single_label_dataset",
        },
        index=df.index,
    )
    df = pd.concat([df, engineered_df], axis=1)

    stats = {
        "dataset": "global_mental_health_and_lifestyle",
        "cohort_id": cohort_id,
        "raw_rows": raw_count,
        "dedup_rows": dedup_count,
        "duplicates_removed": raw_count - dedup_count,
        "valid_rows": int(df["is_valid_record"].sum()),
        "cleaned_columns": int(df.shape[1]),
    }
    return df, stats


def process_sleep_health_local(csv_path: Path, cohort_id: str = "SHL_OCC_374") -> tuple[pd.DataFrame, dict[str, Any]]:
    """Run cleaning, validation, lineage, and Step 7 feature engineering on Sleep Health CSV."""
    df = pd.read_csv(csv_path, keep_default_na=False)
    df.columns = [to_snake_case(c) for c in df.columns]
    raw_count = len(df)
    core_cols = list(df.columns)

    df = df.drop_duplicates().drop_duplicates(subset=["person_id"]).reset_index(drop=True)
    dedup_count = len(df)

    for col in ["gender", "occupation", "bmi_category", "blood_pressure"]:
        df[col] = _clean_string_series(df[col], preserve_none=False)
    df["sleep_disorder"] = _clean_string_series(df["sleep_disorder"], preserve_none=True)

    bp_parts = df["blood_pressure"].astype(str).str.extract(r"^(\d{2,3})/(\d{2,3})$")
    bp_valid = bp_parts[0].notna() & bp_parts[1].notna()
    sleep_disorder_clean = np.where(
        df["sleep_disorder"].isna() | (df["sleep_disorder"].astype(str).str.strip().str.lower() == "none"),
        "None",
        df["sleep_disorder"].astype(str).str.strip(),
    )

    prep_cols: dict[str, Any] = {
        f"{col}_raw": df[col]
        for col in [
            "age",
            "gender",
            "occupation",
            "bmi_category",
            "blood_pressure",
            "sleep_disorder",
            "sleep_duration",
            "quality_of_sleep",
            "stress_level",
            "physical_activity_level",
            "heart_rate",
            "daily_steps",
        ]
    }
    prep_cols.update({
        "bmi_category_clean": df["bmi_category"].replace({"Normal Weight": "Normal"}).fillna("Missing"),
        "occupation_clean": df["occupation"].fillna("Missing"),
        "sleep_disorder_clean": sleep_disorder_clean,
        "has_sleep_disorder": (sleep_disorder_clean != "None").astype(int),
        "systolic_bp": pd.to_numeric(bp_parts[0], errors="coerce"),
        "diastolic_bp": pd.to_numeric(bp_parts[1], errors="coerce"),
    })
    df = pd.concat([df, pd.DataFrame(prep_cols, index=df.index)], axis=1)

    issues: list[list[str]] = [[] for _ in range(len(df))]
    for idx in df.index[~bp_valid]:
        issues[idx].append("blood_pressure_invalid_format")

    range_rules = [
        ("age", 18, 100),
        ("sleep_duration", 0.0, 24.0),
        ("quality_of_sleep", 1, 10),
        ("physical_activity_level", 0, 300),
        ("stress_level", 1, 10),
        ("heart_rate", 30, 220),
        ("daily_steps", 0, 50000),
        ("systolic_bp", 60, 260),
        ("diastolic_bp", 30, 160),
    ]
    df = _apply_range_rules(df, range_rules, issues, preserve_raw=False)

    bp_order_bad = df["systolic_bp"].notna() & df["diastolic_bp"].notna() & (df["systolic_bp"] <= df["diastolic_bp"])
    for idx in df.index[bp_order_bad]:
        issues[idx].append("systolic_le_diastolic")

    _apply_categorical_checks(
        df,
        {
            "gender": {"Male", "Female"},
            "bmi_category_clean": {"Normal", "Overweight", "Obese"},
            "sleep_disorder_clean": {"None", "Insomnia", "Sleep Apnea"},
        },
        issues,
    )

    now_utc = datetime.now(timezone.utc).isoformat()
    engineered_df = pd.DataFrame(
        {
            "validation_issues": ["|".join(x) for x in issues],
            "is_valid_record": [1 if len(x) == 0 else 0 for x in issues],
            "source_dataset": "sleep_health_and_lifestyle",
            "cohort_id": cohort_id,
            "etl_pipeline_version": "1.0.0",
            "ingested_at_utc": now_utc,
            "record_id": df["person_id"].apply(lambda x: f"{cohort_id}_{int(x)}"),
            "age_bracket": df["age"].apply(classify_age_bracket),
            "sleep_category": df["sleep_duration"].apply(classify_sleep_category),
            "screen_time_category": "Not Collected",
            "symptom_burden": pd.Series([np.nan] * len(df), index=df.index, dtype="float64"),
            "symptom_burden_tier": "Not Collected",
            "data_completeness_score": df[core_cols].notna().mean(axis=1).round(4),
            "diagnosis_evidence_type": np.where(
                df["sleep_disorder_clean"] != "None",
                "unverified_condition_label",
                "no_reported_condition",
            ),
            "assessment_date": pd.Series(pd.NaT, index=df.index, dtype="datetime64[ns]"),
            "assessment_date_source": "not_available_in_source",
            "comorbidity_count": pd.Series([pd.NA] * len(df), index=df.index, dtype="Int64"),
            "comorbidity_status": "not_evaluable_single_label_dataset",
        },
        index=df.index,
    )
    df = pd.concat([df, engineered_df], axis=1)

    stats = {
        "dataset": "sleep_health_and_lifestyle",
        "cohort_id": cohort_id,
        "raw_rows": raw_count,
        "dedup_rows": dedup_count,
        "duplicates_removed": raw_count - dedup_count,
        "valid_rows": int(df["is_valid_record"].sum()),
        "cleaned_columns": int(df.shape[1]),
    }
    return df, stats


def run_local_etl(data_root: Path) -> list[dict[str, Any]]:
    """Run local ETL + feature engineering and export Parquet and CSV outputs."""
    processed_root = data_root / "processed"
    results = []

    runners = {
        "global_mental_health_and_lifestyle": process_mental_health_local,
        "sleep_health_and_lifestyle": process_sleep_health_local,
    }

    for key, spec in RAW_DATASET_SPECS.items():
        csv_path = data_root / spec.relative_csv_path
        if not csv_path.exists():
            results.append({"dataset": key, "status": "skipped_missing", "path": str(csv_path)})
            continue

        df, stats = runners[key](csv_path, cohort_id=spec.cohort_id)
        out_dir = processed_root / spec.output_subdir
        pq_dir = out_dir / "parquet"
        csv_dir = out_dir / "csv"
        pq_dir.mkdir(parents=True, exist_ok=True)
        csv_dir.mkdir(parents=True, exist_ok=True)

        pq_file = pq_dir / f"{spec.output_subdir}.parquet"
        csv_file = csv_dir / f"{spec.output_subdir}.csv"
        df.to_parquet(pq_file, index=False)
        df.to_csv(csv_file, index=False)

        stats.update({
            "status": "exported",
            "parquet_file": str(pq_file),
            "csv_file": str(csv_file),
        })
        results.append(stats)

    pd.DataFrame(results).to_csv(processed_root / "etl_run_summary.csv", index=False)
    return results
