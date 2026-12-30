# NeuroLens ETL & Feature Engineering Validation Report

Validation report generated from the cleaned Parquet outputs produced by [local_etl.py](../src/ingestion/local_etl.py) (mirroring the PySpark pipeline in [spark_etl.py](../src/ingestion/spark_etl.py) and [features.py](../src/harmonization/features.py)) and saved in [etl_validation_report.json](../data/metadata/etl_validation_report.json).

## 1. Run Summary

| Dataset | Cohort ID | Raw Rows | Dedup Rows | Valid Records (`is_valid_record=1`) | Output Columns | Parquet & CSV Status |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `global_mental_health_and_lifestyle` | `GMHL_SYNTH_10K` | 10,000 | 10,000 | 10,000 (100%) | 160 | Exported |
| `sleep_health_and_lifestyle` | `SHL_OCC_374` | 374 | 374 | 374 (100%) | 58 | Exported |

## 2. Step 7 Feature Validation

### `age_bracket`
- **`global_mental_health_and_lifestyle` (`n=10,000`):** `35-44` (2,978), `25-34` (2,971), `18-24` (2,037), `45-54` (1,537), `55-64` (409), `65+` (68)
- **`sleep_health_and_lifestyle` (`n=374`):** `35-44` (168), `45-54` (89), `25-34` (82), `55-64` (35)

### `sleep_category`
- **`global_mental_health_and_lifestyle`:** `Optimal (7-9h)` (4,093), `Borderline (6-7h)` (2,703), `Short (<6h)` (2,667), `Long (>9h)` (537)
- **`sleep_health_and_lifestyle`:** `Optimal (7-9h)` (219), `Borderline (6-7h)` (149), `Short (<6h)` (6)

### `screen_time_category`
- **`global_mental_health_and_lifestyle`:** `Moderate (4-8h)` (4,697), `High (8h+)` (3,804), `Low (<4h)` (1,499)
- **`sleep_health_and_lifestyle`:** `Not Collected` (374) — no screen-time variable exists in source.

### `symptom_burden`
- **`global_mental_health_and_lifestyle`:** Mean `49.90`, range `14.17–81.67` (0–100 normalized mean across 12 `0–10` symptom items; `10,000/10,000` non-null).
- **`sleep_health_and_lifestyle`:** `NULL` (`0/374` non-null; `symptom_burden_tier = "Not Collected"`) because no multi-symptom inventory exists.

### `data_completeness_score`
- **`global_mental_health_and_lifestyle`:** Min `1.0`, Max `1.0`, Mean `1.0` across 51 core columns.
- **`sleep_health_and_lifestyle`:** Min `1.0`, Max `1.0`, Mean `1.0` across 13 core columns (after preserving structural `"None"` in `sleep_disorder`).

### `diagnosis_evidence_type`
- **`global_mental_health_and_lifestyle`:** `self_reported_symptoms_only` (6,913), `self_reported_prior_diagnosis` (2,480), `no_reported_condition` (607).
- **`sleep_health_and_lifestyle`:** `no_reported_condition` (219), `unverified_condition_label` (155).

### `assessment_date`
- Both cross-sectional datasets lack survey/visit date columns, so `assessment_date` is preserved as typed `NULL` (`0` non-null) with `assessment_date_source = "not_available_in_source"` rather than fabricating dates. Longitudinal ADNI tables will populate `assessment_date` from `EXAMDATE`.

### `comorbidity_count`
- Intentionally kept `NULL` (`0` non-null, `comorbidity_status = "not_evaluable_single_label_dataset"`) in both datasets because neither records multiple distinct condition diagnoses per person (`mental_health.csv` has a single `previously_diagnosed` flag; `Sleep_health_and_lifestyle_dataset.csv` has a single mutually exclusive `sleep_disorder` column). Computed only when `>= 2` genuine distinct condition diagnosis columns exist.
