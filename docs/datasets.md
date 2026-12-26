# NeuroLens Dataset Collection Log

| Dataset | Purpose | Status | Local / Drive Location |
| --- | --- | --- | --- |
| [Global Mental Health & Lifestyle](https://www.kaggle.com/datasets/dhrubangtalukdar/global-mental-health-and-lifestyle-survey-dataset) | Lifestyle and mental health patterns | Collected (`mental_health.csv`: 10,000 rows × 51 columns) | `data/raw/global_mental_health_and_lifestyle/` / `NeuroLens/datasets/raw/global_mental_health_and_lifestyle/` |
| [Mental Health Risk Assessment](https://www.kaggle.com/datasets/algozee/mental-health-disorder-risk-assessment-dataset) | Reported symptoms and mental health indicators | Unavailable (`404` on Kaggle dataset page, `403` `datasets.get` denied via API) | — |
| [Sleep Health & Lifestyle](https://www.kaggle.com/datasets/uom190346a/sleep-health-and-lifestyle-dataset) | Sleep and lifestyle analysis | Collected (`Sleep_health_and_lifestyle_dataset.csv`: 374 rows × 13 columns) | `data/raw/sleep_health_and_lifestyle/` / `NeuroLens/datasets/raw/sleep_health_and_lifestyle/` |
| [ADNI](https://adni.loni.usc.edu/) | Longitudinal Alzheimer's/MCI cognitive assessments | Manual DUA access required | Place downloaded CSVs in `data/raw/adni/` and `NeuroLens/datasets/raw/adni/` |

## Notes

1. **Mental Health Risk Assessment (`algozee/mental-health-disorder-risk-assessment-dataset`)**: The Kaggle page returns HTTP `404` and the download API returns HTTP `403` (`Permission 'datasets.get' was denied`), indicating the dataset was removed, renamed, or made private. If you have an alternate Kaggle URL or local CSV export, place it under `data/raw/mental_health_risk_assessment/` and `NeuroLens/datasets/raw/mental_health_risk_assessment/`.
2. **ADNI (`adni.loni.usc.edu`)**: Access requires submitting an application, signing the ADNI Data Use Agreement (DUA), and logging into LONI IDA (`https://ida.loni.usc.edu/`). Once approved, download the relevant study tables (e.g., `ADNIMERGE`, `MMSE`, `CDR`, `ADAS`, `DXSUM`) and upload them to `NeuroLens/datasets/raw/adni/`.
3. A machine-readable manifest (`dataset_manifest.json`) is stored in `NeuroLens/datasets/metadata/` on Google Drive and `data/metadata/dataset_manifest.json` locally.
