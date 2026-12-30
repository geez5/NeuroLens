# NeuroLens Harmonization Mapping Quality Report

Generated from [mapping_quality_report.json](../data/metadata/mapping_quality_report.json) and [harmonized_symptoms.parquet](../data/processed/harmonized/parquet/harmonized_symptoms.parquet).

## 1. Harmonization Coverage Overview

- **Harmonized Dataset Dimensions:** `10,374` rows × `40` columns
  - `global_mental_health_and_lifestyle`: `10,000` rows
  - `sleep_health_and_lifestyle`: `374` rows
- **Master Symptom Dictionary Entries:** `27` total (`26` across collected datasets + 1 conceptual gap)
- **Active Standardized Concepts:** `22` unique concepts (`3` comparable across both collected datasets = **13.64%** concept overlap)
- **Flagged Ambiguous / Unmapped Entries:** `6`

## 2. Equivalence Tier & Confidence Breakdown

| Equivalence Tier | Entry Count |
| --- | ---: |
| `non_equivalent` | 15 |
| `unmapped_ambiguous` | 6 |
| `partially_equivalent` | 4 |
| `equivalent` | 2 |

| Mapping Confidence | Entry Count |
| --- | ---: |
| `High` | 16 |
| `Medium` | 6 |
| `Low` | 5 |

## 3. Row-Level Column Coverage in Harmonized Dataset

| Harmonized Column | Non-Null Count | Coverage (%) |
| --- | ---: | ---: |
| `sleep_hours_harmonized` | 10,374 | 100.0% |
| `sleep_impairment_norm` | 10,374 | 100.0% |
| `stress_norm` | 10,374 | 100.0% |
| `symptom_burden_0_100` | 10,000 | 96.39% |
| `concentration_difficulty_norm` | 10,000 | 96.39% |
| `depressed_mood_norm` | 10,000 | 96.39% |
| `anxiety_norm` | 10,000 | 96.39% |
| `sleep_disorder_label` | 374 | 3.61% |
| `physical_activity_harmonized` | 0 | 0.0% |

## 4. Cross-Dataset Comparable Means (Preserved vs. Normalized)

| Source Dataset | N | Sleep Hours Mean | Sleep Impairment Norm Mean [0-1] | Stress Norm Mean [0-1] |
| --- | ---: | ---: | ---: | ---: |
| `global_mental_health_and_lifestyle` | 10,000 | 6.815 | 0.5001 | 0.4993 |
| `sleep_health_and_lifestyle` | 374 | 7.132 | 0.2985 | 0.4872 |

## 5. Flagged Ambiguous / Unmapped Variables

- **`panic_attacks`** (`global_mental_health_and_lifestyle`): 0-4 frequency/count scale cannot be equated directly with 0-10 severity ratings.
- **`exercise_per_week`** (`global_mental_health_and_lifestyle`): Incompatible with Sleep Health's undocumented 30-90 physical_activity_level units.
- **`physical_activity_level`** (`sleep_health_and_lifestyle`): Units and timeframe (daily vs. weekly) are undocumented.
- **`has_mental_health_issue`** (`global_mental_health_and_lifestyle`): Threshold rule generating 92.2% prevalence is undocumented; not equivalent to clinical diagnosis.
- **`blood_pressure, heart_rate, bmi_category_clean, daily_steps`** (`sleep_health_and_lifestyle`): Available only in Sleep Health & Lifestyle; unmapped to psychiatric symptom space.
- **`Restlessness / psychomotor agitation (conceptual gap)`** (`none_in_collected_sources`): Measurement gap across collected Kaggle datasets.