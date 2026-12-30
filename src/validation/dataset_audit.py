"""Reusable dataset auditing and data-dictionary utilities for NeuroLens."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd


@dataclass(frozen=True)
class DatasetSpec:
    """Metadata specification for a NeuroLens dataset."""

    key: str
    display_name: str
    relative_path: str
    source_url: str
    license_name: str
    status: str
    provenance: str
    instruments: str
    research_questions: str


DATASET_SPECS: list[DatasetSpec] = [
    DatasetSpec(
        key="global_mental_health_and_lifestyle",
        display_name="Global Mental Health & Lifestyle Survey",
        relative_path="raw/global_mental_health_and_lifestyle/mental_health.csv",
        source_url="https://www.kaggle.com/datasets/dhrubangtalukdar/global-mental-health-and-lifestyle-survey-dataset",
        license_name="MIT",
        status="collected",
        provenance="Synthetic survey dataset designed for ML and research (per Kaggle description)",
        instruments=(
            "Ad-hoc 0-10 self-reported symptom scales (sadness, anhedonia, sleep trouble, fatigue, "
            "appetite, worthlessness, concentration, anxiety, mood swings, irritability, obsessive/compulsive), "
            "0-4 panic frequency, binary self-harm/suicidal/diagnosis/treatment flags, 1-10 work/social scales"
        ),
        research_questions=(
            "Transdiagnostic symptom co-occurrence and network bridges; lifestyle/work/digital-use correlates; "
            "treatment gaps (diagnosed vs. sought treatment vs. therapy/medication) stratified by country & income"
        ),
    ),
    DatasetSpec(
        key="sleep_health_and_lifestyle",
        display_name="Sleep Health & Lifestyle Dataset",
        relative_path="raw/sleep_health_and_lifestyle/Sleep_health_and_lifestyle_dataset.csv",
        source_url="https://www.kaggle.com/datasets/uom190346a/sleep-health-and-lifestyle-dataset",
        license_name="CC0: Public Domain",
        status="collected",
        provenance="Tabular occupational & sleep lifestyle dataset (374 rows; Kaggle card notes ~400)",
        instruments=(
            "Self-reported sleep duration (hours), Quality of Sleep (4-9 ordinal), Stress Level (3-8 ordinal), "
            "Physical Activity Level (30-90), Daily Steps, Heart Rate (bpm), Blood Pressure ('sys/dia' string), "
            "BMI Category, categorical Sleep Disorder label (None / Insomnia / Sleep Apnea)"
        ),
        research_questions=(
            "Sleep duration/quality vs. stress, activity, cardiovascular markers, and sleep disorder risk; "
            "cross-dataset sleep harmonization with Global Mental Health & Lifestyle"
        ),
    ),
    DatasetSpec(
        key="mental_health_risk_assessment",
        display_name="Mental Health Risk Assessment",
        relative_path="raw/mental_health_risk_assessment/",
        source_url="https://www.kaggle.com/datasets/algozee/mental-health-disorder-risk-assessment-dataset",
        license_name="Unknown (inaccessible)",
        status="unavailable (HTTP 404/403 on Kaggle)",
        provenance="Kaggle endpoint returned 404 page / 403 API datasets.get denied",
        instruments="N/A (file not retrievable)",
        research_questions="Pending replacement or user-provided export",
    ),
    DatasetSpec(
        key="adni",
        display_name="ADNI (Alzheimer's Disease Neuroimaging Initiative)",
        relative_path="raw/adni/",
        source_url="https://adni.loni.usc.edu/",
        license_name="ADNI Data Use Agreement (DUA; academic/research only, no redistribution)",
        status="pending_manual_dua_download",
        provenance="Multicenter longitudinal clinical, cognitive, imaging, and biomarker cohort (LONI IDA)",
        instruments=(
            "Standardized clinical & cognitive batteries: MMSE, CDR, ADAS-Cog, MoCA, FAQ, ECog, "
            "GDS, APOE genotype, CSF/plasma Abeta & tau, MRI/PET biomarkers, consensus DX"
        ),
        research_questions=(
            "Longitudinal cognitive decline trajectories across CN/MCI/AD; conversion predictors; "
            "informant-self discordance; longitudinal missingness & attrition modeling"
        ),
    ),
]


COLUMN_CLASSIFICATION: dict[tuple[str, str], tuple[str, str, str]] = {
    # (dataset_key, column_name): (domain_category, measurement_type, harmonization_notes)
    # Global Mental Health & Lifestyle
    ("global_mental_health_and_lifestyle", "Age"): ("Demographic", "Demographic", "Integer years (18-75); harmonizable directly with Sleep dataset Age"),
    ("global_mental_health_and_lifestyle", "Gender"): ("Demographic", "Demographic", "4 categories (Female, Male, Non-binary, Prefer not to say)"),
    ("global_mental_health_and_lifestyle", "Country"): ("Demographic", "Demographic", "6 buckets (USA, India, Other, UK, Brazil, Germany)"),
    ("global_mental_health_and_lifestyle", "Education"): ("Demographic", "Socioeconomic", "Ordinal 5 levels (High School to PhD)"),
    ("global_mental_health_and_lifestyle", "Marital_Status"): ("Demographic", "Demographic", "4 categories"),
    ("global_mental_health_and_lifestyle", "Income_Level"): ("Socioeconomic", "Socioeconomic", "3-tier ordinal (Low, Middle, High)"),
    ("global_mental_health_and_lifestyle", "Employment_Status"): ("Socioeconomic", "Socioeconomic", "5 categories"),
    ("global_mental_health_and_lifestyle", "Work_Hours_Per_Week"): ("Work & Stress", "Lifestyle / Exposure", "Numeric 0-74 hrs/week"),
    ("global_mental_health_and_lifestyle", "Remote_Work"): ("Work & Stress", "Lifestyle / Exposure", "No / Hybrid / Yes"),
    ("global_mental_health_and_lifestyle", "Job_Satisfaction"): ("Work & Stress", "Self-Reported Rating", "1-10 ordinal scale"),
    ("global_mental_health_and_lifestyle", "Work_Stress_Level"): ("Work & Stress", "Self-Reported Rating", "1-10 ordinal; harmonizable to 0-1 normalized stress"),
    ("global_mental_health_and_lifestyle", "Work_Life_Balance"): ("Work & Stress", "Self-Reported Rating", "1-10 ordinal scale"),
    ("global_mental_health_and_lifestyle", "Ever_Bullied_At_Work"): ("Work & Stress", "Self-Reported Exposure", "Binary 0/1 flag"),
    ("global_mental_health_and_lifestyle", "Company_Mental_Health_Support"): ("Healthcare Access", "Structural Access Indicator", "No / Not sure / Yes"),
    ("global_mental_health_and_lifestyle", "Exercise_Per_Week"): ("Lifestyle & Digital", "Lifestyle / Exposure", "Ordinal frequency bucket (Never, 1-2, 3-4, 5+ times)"),
    ("global_mental_health_and_lifestyle", "Sleep_Hours_Night"): ("Sleep", "Lifestyle / Exposure", "Continuous hours (3.0-11.0); harmonizable with Sleep Duration"),
    ("global_mental_health_and_lifestyle", "Caffeine_Drinks_Day"): ("Lifestyle & Digital", "Lifestyle / Exposure", "Integer count 0-8"),
    ("global_mental_health_and_lifestyle", "Alcohol_Frequency"): ("Lifestyle & Digital", "Lifestyle / Exposure", "4-level frequency (Never to Daily)"),
    ("global_mental_health_and_lifestyle", "Smoking"): ("Lifestyle & Digital", "Lifestyle / Exposure", "Never / Former / Current"),
    ("global_mental_health_and_lifestyle", "Screen_Time_Hours_Day"): ("Lifestyle & Digital", "Digital Exposure", "Continuous hours/day (1.0-16.0)"),
    ("global_mental_health_and_lifestyle", "Social_Media_Hours_Day"): ("Lifestyle & Digital", "Digital Exposure", "Continuous hours/day (0.0-12.0)"),
    ("global_mental_health_and_lifestyle", "Hobby_Time_Hours_Week"): ("Lifestyle & Digital", "Lifestyle / Exposure", "Integer hours/week (0-19)"),
    ("global_mental_health_and_lifestyle", "Diet_Quality"): ("Lifestyle & Digital", "Lifestyle / Exposure", "4-tier ordinal (Poor to Excellent)"),
    ("global_mental_health_and_lifestyle", "Financial_Stress"): ("Socioeconomic", "Self-Reported Rating", "1-10 ordinal scale"),
    ("global_mental_health_and_lifestyle", "Feeling_Sad_Down"): ("Symptoms (Affective)", "Self-Reported Symptom", "0-10 ad-hoc severity rating"),
    ("global_mental_health_and_lifestyle", "Loss_Of_Interest"): ("Symptoms (Affective)", "Self-Reported Symptom", "0-10 ad-hoc severity rating"),
    ("global_mental_health_and_lifestyle", "Sleep_Trouble"): ("Sleep", "Self-Reported Symptom", "0-10 severity; inverse-related to Quality of Sleep"),
    ("global_mental_health_and_lifestyle", "Fatigue"): ("Symptoms (Somatic)", "Self-Reported Symptom", "0-10 ad-hoc severity rating"),
    ("global_mental_health_and_lifestyle", "Poor_Appetite_Or_Overeating"): ("Symptoms (Somatic)", "Self-Reported Symptom", "0-10 ad-hoc severity rating"),
    ("global_mental_health_and_lifestyle", "Feeling_Worthless"): ("Symptoms (Cognitive/Affective)", "Self-Reported Symptom", "0-10 ad-hoc severity rating"),
    ("global_mental_health_and_lifestyle", "Concentration_Difficulty"): ("Symptoms (Cognitive)", "Self-Reported Symptom", "0-10 ad-hoc severity rating"),
    ("global_mental_health_and_lifestyle", "Anxious_Nervous"): ("Symptoms (Anxiety)", "Self-Reported Symptom", "0-10 ad-hoc severity rating"),
    ("global_mental_health_and_lifestyle", "Panic_Attacks"): ("Symptoms (Anxiety)", "Self-Reported Symptom", "0-4 frequency count"),
    ("global_mental_health_and_lifestyle", "Mood_Swings"): ("Symptoms (Affective)", "Self-Reported Symptom", "0-10 ad-hoc severity rating"),
    ("global_mental_health_and_lifestyle", "Irritability"): ("Symptoms (Affective)", "Self-Reported Symptom", "0-10 ad-hoc severity rating"),
    ("global_mental_health_and_lifestyle", "Obsessive_Thoughts"): ("Symptoms (OC-Spectrum)", "Self-Reported Symptom", "0-10 ad-hoc severity rating"),
    ("global_mental_health_and_lifestyle", "Compulsive_Behavior"): ("Symptoms (OC-Spectrum)", "Self-Reported Symptom", "0-10 ad-hoc severity rating"),
    ("global_mental_health_and_lifestyle", "Self_Harm_Thoughts"): ("Symptoms (High-Risk)", "Self-Reported Symptom", "Binary 0/1 flag (7.8% positive)"),
    ("global_mental_health_and_lifestyle", "Suicidal_Thoughts"): ("Symptoms (High-Risk)", "Self-Reported Symptom", "Binary 0/1 flag (9.5% positive)"),
    ("global_mental_health_and_lifestyle", "Family_History_Mental_Illness"): ("Clinical History", "Self-Reported History", "Binary 0/1 flag (30.4% positive)"),
    ("global_mental_health_and_lifestyle", "Previously_Diagnosed"): ("Clinical History", "Self-Reported Prior Diagnosis", "Binary 0/1 flag (24.8% positive); self-reported diagnosis history"),
    ("global_mental_health_and_lifestyle", "Ever_Sought_Treatment"): ("Healthcare Access", "Care Utilization Flag", "Binary 0/1 flag (36.2% positive)"),
    ("global_mental_health_and_lifestyle", "On_Therapy_Now"): ("Healthcare Access", "Care Utilization Flag", "Binary 0/1 flag (19.1% positive)"),
    ("global_mental_health_and_lifestyle", "On_Medication"): ("Healthcare Access", "Care Utilization Flag", "Binary 0/1 flag (18.4% positive)"),
    ("global_mental_health_and_lifestyle", "Trauma_History"): ("Clinical History", "Self-Reported History", "Binary 0/1 flag (25.1% positive)"),
    ("global_mental_health_and_lifestyle", "Social_Support"): ("Social Context", "Self-Reported Rating", "1-10 ordinal scale"),
    ("global_mental_health_and_lifestyle", "Close_Friends_Count"): ("Social Context", "Self-Reported Count", "Integer count 0-13"),
    ("global_mental_health_and_lifestyle", "Feel_Understood"): ("Social Context", "Self-Reported Rating", "1-10 ordinal scale"),
    ("global_mental_health_and_lifestyle", "Loneliness"): ("Social Context", "Self-Reported Rating", "1-10 ordinal scale"),
    ("global_mental_health_and_lifestyle", "Discuss_Mental_Health"): ("Healthcare Access", "Stigma / Help-Seeking", "4-level frequency (Never to Yes easily)"),
    ("global_mental_health_and_lifestyle", "Has_Mental_Health_Issue"): ("Outcome / Screening", "Composite Symptom/Issue Flag", "Binary 0/1 flag (92.2% positive vs 24.8% Previously_Diagnosed)"),
    # Sleep Health & Lifestyle
    ("sleep_health_and_lifestyle", "Person ID"): ("Identifier", "Identifier", "Unique integer 1-374; no duplicates"),
    ("sleep_health_and_lifestyle", "Gender"): ("Demographic", "Demographic", "Binary Male / Female"),
    ("sleep_health_and_lifestyle", "Age"): ("Demographic", "Demographic", "Integer years (27-59); harmonizable with Mental Health Age"),
    ("sleep_health_and_lifestyle", "Occupation"): ("Socioeconomic", "Socioeconomic", "11 professions; merge 'Salesperson' & 'Sales Representative' carefully"),
    ("sleep_health_and_lifestyle", "Sleep Duration"): ("Sleep", "Lifestyle / Exposure", "Continuous hours (5.8-8.5); harmonizable with Sleep_Hours_Night"),
    ("sleep_health_and_lifestyle", "Quality of Sleep"): ("Sleep", "Self-Reported Rating", "Ordinal 4-9; harmonizable on 0-1 scale with inverted Sleep_Trouble"),
    ("sleep_health_and_lifestyle", "Physical Activity Level"): ("Lifestyle & Digital", "Lifestyle / Exposure", "Numeric 30-90 (likely mins/day); harmonize with Exercise_Per_Week"),
    ("sleep_health_and_lifestyle", "Stress Level"): ("Work & Stress", "Self-Reported Rating", "Ordinal 3-8; harmonize on 0-1 scale with Work_Stress_Level"),
    ("sleep_health_and_lifestyle", "BMI Category"): ("Physiological", "Clinical / Anthropometric", "Consolidate 'Normal Weight' (21) into 'Normal' (195)"),
    ("sleep_health_and_lifestyle", "Blood Pressure"): ("Physiological", "Physiological Measurement", "Split 'systolic/diastolic' string into 2 integer columns"),
    ("sleep_health_and_lifestyle", "Heart Rate"): ("Physiological", "Physiological Measurement", "Integer bpm (65-86)"),
    ("sleep_health_and_lifestyle", "Daily Steps"): ("Lifestyle & Digital", "Lifestyle / Activity", "Integer steps/day (3000-10000)"),
    ("sleep_health_and_lifestyle", "Sleep Disorder"): ("Clinical / Outcome", "Condition Label (Unverified Provenance)", "219 literal 'None' strings (not NaN!), 78 Sleep Apnea, 77 Insomnia"),
}


def profile_csv(dataset_key: str, csv_path: Path) -> dict[str, Any]:
    """Compute structural, missingness, duplicate, and demographic statistics for a CSV."""
    df_na = pd.read_csv(csv_path)
    df_raw = pd.read_csv(csv_path, keep_default_na=False)

    col_rows: list[dict[str, Any]] = []
    for col in df_na.columns:
        s_na = df_na[col]
        s_raw = df_raw[col].astype(str).str.strip()
        literal_none = int((s_raw.str.lower() == "none").sum())
        empty_str = int((s_raw == "").sum())
        samples = [str(v) for v in s_na.dropna().unique()[:5]]

        if pd.api.types.is_numeric_dtype(s_na):
            range_str = f"{s_na.min():g} to {s_na.max():g} (mean={s_na.mean():.2f})"
        else:
            range_str = ", ".join(samples)

        domain_cat, meas_type, harm_note = COLUMN_CLASSIFICATION.get(
            (dataset_key, col), ("Unclassified", "Unknown", "")
        )
        col_rows.append({
            "dataset": dataset_key,
            "column_name": col,
            "dtype": str(s_na.dtype),
            "rows": int(len(df_na)),
            "pandas_null_count": int(s_na.isna().sum()),
            "literal_none_count": literal_none,
            "empty_str_count": empty_str,
            "nunique_non_null": int(s_na.nunique(dropna=True)),
            "domain_category": domain_cat,
            "measurement_type": meas_type,
            "range_or_samples": range_str,
            "harmonization_notes": harm_note,
        })

    return {
        "dataset": dataset_key,
        "rows": int(df_na.shape[0]),
        "columns": int(df_na.shape[1]),
        "duplicate_rows": int(df_na.duplicated().sum()),
        "column_profiles": pd.DataFrame(col_rows),
        "df_raw": df_raw,
        "df_na": df_na,
    }


def build_inventory_df(data_root: Path) -> pd.DataFrame:
    """Build dataset inventory table across all configured NeuroLens datasets."""
    rows = []
    for spec in DATASET_SPECS:
        target = data_root / spec.relative_path
        if target.is_file():
            df = pd.read_csv(target, keep_default_na=False)
            dims = f"{df.shape[0]:,} x {df.shape[1]}"
            dups = int(df.duplicated().sum())
            size_kb = round(target.stat().st_size / 1024.0, 1)
        else:
            dims = "Not on disk"
            dups = None
            size_kb = 0.0
        rows.append({
            "dataset_key": spec.key,
            "display_name": spec.display_name,
            "status": spec.status,
            "dimensions": dims,
            "duplicate_rows": dups,
            "size_kb": size_kb,
            "license": spec.license_name,
            "instruments": spec.instruments,
            "research_questions": spec.research_questions,
            "source_url": spec.source_url,
        })
    return pd.DataFrame(rows)


def export_audit_tables(data_root: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Run full audit on collected CSVs and write inventory + data dictionary CSVs."""
    meta_dir = data_root / "metadata"
    meta_dir.mkdir(parents=True, exist_ok=True)

    inv_df = build_inventory_df(data_root)
    inv_df.to_csv(meta_dir / "dataset_inventory.csv", index=False)

    dict_frames = []
    for spec in DATASET_SPECS:
        target = data_root / spec.relative_path
        if target.is_file():
            prof = profile_csv(spec.key, target)
            dict_frames.append(prof["column_profiles"])

    dict_df = pd.concat(dict_frames, ignore_index=True) if dict_frames else pd.DataFrame()
    dict_df.to_csv(meta_dir / "data_dictionary.csv", index=False)
    return inv_df, dict_df
