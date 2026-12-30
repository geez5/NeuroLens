# NeuroLens Dataset Inventory

Generated from [dataset_inventory.csv](../data/metadata/dataset_inventory.csv) by [01_dataset_audit.ipynb](../notebooks/01_dataset_audit.ipynb).

## Summary Table

| Dataset | Status | Dimensions | Duplicate Rows | Size (KB) | License | Source |
| --- | --- | --- | --- | --- | --- | --- |
| Global Mental Health & Lifestyle Survey | `collected` | 10,000 x 51 | 0 | 1732.9 | MIT | [Link](https://www.kaggle.com/datasets/dhrubangtalukdar/global-mental-health-and-lifestyle-survey-dataset) |
| Sleep Health & Lifestyle Dataset | `collected` | 374 x 13 | 0 | 23.6 | CC0: Public Domain | [Link](https://www.kaggle.com/datasets/uom190346a/sleep-health-and-lifestyle-dataset) |
| Mental Health Risk Assessment | `unavailable (HTTP 404/403 on Kaggle)` | Not on disk | N/A | 0.0 | Unknown (inaccessible) | [Link](https://www.kaggle.com/datasets/algozee/mental-health-disorder-risk-assessment-dataset) |
| ADNI (Alzheimer's Disease Neuroimaging Initiative) | `pending_manual_dua_download` | Not on disk | N/A | 0.0 | ADNI Data Use Agreement (DUA; academic/research only, no redistribution) | [Link](https://adni.loni.usc.edu/) |

## Instruments & Research Questions

### Global Mental Health & Lifestyle Survey (`global_mental_health_and_lifestyle`)
- **Status:** `collected`
- **License:** MIT
- **Measurement Instruments:** Ad-hoc 0-10 self-reported symptom scales (sadness, anhedonia, sleep trouble, fatigue, appetite, worthlessness, concentration, anxiety, mood swings, irritability, obsessive/compulsive), 0-4 panic frequency, binary self-harm/suicidal/diagnosis/treatment flags, 1-10 work/social scales
- **Research Questions Supported:** Transdiagnostic symptom co-occurrence and network bridges; lifestyle/work/digital-use correlates; treatment gaps (diagnosed vs. sought treatment vs. therapy/medication) stratified by country & income

### Sleep Health & Lifestyle Dataset (`sleep_health_and_lifestyle`)
- **Status:** `collected`
- **License:** CC0: Public Domain
- **Measurement Instruments:** Self-reported sleep duration (hours), Quality of Sleep (4-9 ordinal), Stress Level (3-8 ordinal), Physical Activity Level (30-90), Daily Steps, Heart Rate (bpm), Blood Pressure ('sys/dia' string), BMI Category, categorical Sleep Disorder label (None / Insomnia / Sleep Apnea)
- **Research Questions Supported:** Sleep duration/quality vs. stress, activity, cardiovascular markers, and sleep disorder risk; cross-dataset sleep harmonization with Global Mental Health & Lifestyle

### Mental Health Risk Assessment (`mental_health_risk_assessment`)
- **Status:** `unavailable (HTTP 404/403 on Kaggle)`
- **License:** Unknown (inaccessible)
- **Measurement Instruments:** N/A (file not retrievable)
- **Research Questions Supported:** Pending replacement or user-provided export

### ADNI (Alzheimer's Disease Neuroimaging Initiative) (`adni`)
- **Status:** `pending_manual_dua_download`
- **License:** ADNI Data Use Agreement (DUA; academic/research only, no redistribution)
- **Measurement Instruments:** Standardized clinical & cognitive batteries: MMSE, CDR, ADAS-Cog, MoCA, FAQ, ECog, GDS, APOE genotype, CSF/plasma Abeta & tau, MRI/PET biomarkers, consensus DX
- **Research Questions Supported:** Longitudinal cognitive decline trajectories across CN/MCI/AD; conversion predictors; informant-self discordance; longitudinal missingness & attrition modeling
