# NeuroLens

**Cross-Disorder Mental Health, Sleep, Lifestyle & Cognitive Analytics Pipeline**

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/geez5/NeuroLens/blob/main/notebooks/00_colab_setup.ipynb)

---

## 1. Project Overview

**NeuroLens** is an end-to-end data engineering, measurement harmonization, SQL analytics, statistical testing, capacity simulation, and executive BI platform designed to evaluate transdiagnostic mental health symptoms, sleep/lifestyle determinants, healthcare treatment gaps, demographic fairness, and longitudinal cognitive assessment readiness across heterogeneous cohorts.

## 2. Problem Statement

Mental health, sleep, and cognitive research datasets are fragmented across incompatible instruments, arbitrary rating scales, unverified self-reported labels, structural missingness, and unequal demographic representation. Pooling heterogeneous sources without explicit provenance tracking or defensible scale harmonization distorts comorbidity rates, obscures care gaps, and biases downstream analytics.

## 3. Proposed Solution

NeuroLens implements a reproducible multi-layer pipeline that:
- Audits raw datasets before modeling (`01_dataset_audit.ipynb`), separating clinical diagnosis history from self-reported symptoms and structural `"None"` strings from missing values.
- Executes schema-enforced ETL and feature engineering in PySpark (`02_pyspark_etl.ipynb`) and local PyArrow/pandas (`src/ingestion/local_etl.py`), preserving original `*_raw` values alongside cleaned fields.
- Applies a **Symptom Harmonization Engine** (`03_symptom_harmonization.ipynb`) that classifies constructs into `equivalent`, `partially_equivalent`, `non_equivalent`, and `unmapped_ambiguous` tiers and normalizes only defensibly comparable measures.
- Loads a 10-table **SQLite** relational warehouse (`04_sql_analysis.ipynb`) with 8 analytical SQL scripts, validates statistical assumptions (`05_statistical_testing.ipynb`), isolates ADNI longitudinal cognitive analytics (`06_cognitive_analytics.ipynb`), audits care gaps & fairness (`07_care_gap_analysis.ipynb`), simulates clinic bottlenecks in **Excel** (`excel/clinic_capacity_model.xlsx`), and surfaces validated KPIs in **Power BI** (`powerbi/NeuroLens.pbip`).

## 4. System Architecture

```mermaid
flowchart LR
    RAW["Raw Sources (Kaggle / ADNI Pending)"] --> ETL["ETL & Feature Layer (PySpark / PyArrow)"]
    ETL --> HARM["Symptom Harmonization Engine"]
    HARM --> DB["SQLite Warehouse (10 Tables)"]
    DB --> SQL["8 Analytical SQL Scripts"]
    DB --> STATS["Statistical Testing & Care-Gap Fairness"]
    DB --> EXCEL["Excel Referral Simulator (4 Sheets)"]
    SQL --> PBI["Power BI Project (.pbip) & Dashboards"]
    STATS --> PBI
    HARM --> PBI
```

Repository layout:
```text
NeuroLens/
├── data/               # Raw, processed Parquet/CSV/SQLite, and metadata manifests
├── notebooks/          # 00_colab_setup through 07_care_gap_analysis
├── src/                # Modular ingestion, preprocessing, harmonization, analytics, validation
├── sql/                # 10-table schema + 8 analytical SQL scripts
├── excel/              # clinic_capacity_model.xlsx (4-sheet simulator)
├── powerbi/            # NeuroLens.pbip, SemanticModel, Report, DAX, Power Query M
├── outputs/            # Summary tables (.csv) and dashboard/analysis charts (.png)
├── docs/               # Literature review, dictionaries, QA & validation reports
├── tests/              # End-to-end automated QA & ADNI unit tests
└── requirements.txt
```

## 5. Dataset Sources and Licenses

| Dataset | Purpose | Status & Shape | License | Source |
| --- | --- | --- | --- | --- |
| Global Mental Health & Lifestyle | Lifestyle, symptoms, treatment & support | Collected (`10,000 × 51`; synthetic survey) | MIT | [Kaggle](https://www.kaggle.com/datasets/dhrubangtalukdar/global-mental-health-and-lifestyle-survey-dataset) |
| Sleep Health & Lifestyle | Sleep duration/quality, stress, BP, HR, steps | Collected (`374 × 13`) | CC0: Public Domain | [Kaggle](https://www.kaggle.com/datasets/uom190346a/sleep-health-and-lifestyle-dataset) |
| Mental Health Risk Assessment | Reported symptoms & mental health indicators | Unavailable (`HTTP 404 / 403` on Kaggle) | Unknown | [Kaggle](https://www.kaggle.com/datasets/algozee/mental-health-disorder-risk-assessment-dataset) |
| ADNI | Longitudinal Alzheimer's / MCI cognition | Pending manual DUA download (`0` rows) | ADNI Data Use Agreement | [LONI ADNI](https://adni.loni.usc.edu/) |

See [docs/dataset_inventory.md](docs/dataset_inventory.md) and [docs/data_dictionary.md](docs/data_dictionary.md) for the complete 64-column inventory and audit findings.

## 6. Technology Stack

- **Data Engineering & Harmonization:** Python 3.13, PySpark (`>=3.5.0` in Colab), pandas, PyArrow (Parquet/CSV)
- **Relational Analytics:** SQLite (`neurolens.db`), CTEs, `JOIN`, `CASE WHEN`, `DENSE_RANK()`, window functions
- **Statistical & Fairness Analysis:** SciPy, NumPy, statsmodels, Matplotlib
- **Operational Modeling & BI:** Microsoft Excel (`_xlfn.XLOOKUP`, `COUNTIFS`, `SUMIFS`, `IF`, sensitivity grids via `openpyxl`), Power BI Project (`.pbip`, TMSL `model.bim`, DAX, Power Query M)
- **Storage & Collaboration:** GitHub + Google Drive + Google Colab

## 7. Methodology

1. **Literature Review ([docs/literature_review.md](docs/literature_review.md)):** Synthesized PubMed and OpenAlex evidence across transdiagnostic models (HiTOP/RDoC), symptom networks, IRT harmonization, missing-data MICE guidelines, ADNI trajectories, socioeconomic treatment gaps, and digital phenotyping fairness.
2. **Dataset Audit ([01_dataset_audit.ipynb](notebooks/01_dataset_audit.ipynb)):** Distinguished self-reported symptoms from formal diagnoses (`92.2%` issue-flagged vs. `24.8%` prior diagnosis in GMHL) and identified structural `"None"` values (`219` rows in `Sleep Disorder`).
3. **ETL & Feature Layer ([02_pyspark_etl.ipynb](notebooks/02_pyspark_etl.ipynb)):** Standardized `snake_case`, validated bounds/domains, preserved `*_raw` columns, added `age_bracket`, `sleep_category`, `screen_time_category`, `symptom_burden`, `data_completeness_score`, `diagnosis_evidence_type`, typed `NULL` `assessment_date`, and restrained `comorbidity_count` to `NULL` where genuine multi-diagnosis records are absent.
4. **Symptom Harmonization ([03_symptom_harmonization.ipynb](notebooks/03_symptom_harmonization.ipynb)):** Built a 27-entry Master Symptom Dictionary (`13.64%` cross-dataset concept overlap: `Sleep duration`, `Sleep disturbance`, `Perceived stress`; `100%` row coverage for harmonized sleep/stress) and flagged uncomparable variables (`physical_activity_level`, `panic_attacks`).
5. **SQL Warehouse & Analytics ([04_sql_analysis.ipynb](notebooks/04_sql_analysis.ipynb)):** Populated 10 relational tables (`10,374` patient rows, `150,748` tidy symptom observations) and ran 8 SQL queries (`sql/`).
6. **Care-Gap, Fairness & Capacity Modeling ([07_care_gap_analysis.ipynb](notebooks/07_care_gap_analysis.ipynb), [clinic_capacity_model.xlsx](excel/clinic_capacity_model.xlsx)):** Evaluated treatment access gaps, underrepresented subgroups (`<5%` / `0%`), and 5 hypothetical clinic staffing scenarios.

## 8. Statistical Findings

Assumption checks ([statistical_tests_summary.csv](outputs/summary_tables/statistical_tests_summary.csv)) rejected normality on `SHL_OCC_374` metrics (Shapiro-Wilk $p < 10^{-11}$) and equal variance across sleep disorder groups (Levene $F = 60.25$, $p = 2.19 \times 10^{-23}$), dictating non-parametric testing with Benjamini–Hochberg FDR correction:

- **Sleep Health (`SHL_OCC_374`, $n=374$):**
  - Strong negative correlation between sleep duration and perceived stress ($\rho = -0.8106$, FDR $q < 10^{-87}$).
  - Significant differences across `Sleep Disorder` groups (`None`, `Insomnia`, `Sleep Apnea`) for systolic BP ($H = 205.50$, $\epsilon^2 = 0.5485$, $q < 10^{-44}$), sleep impairment ($H = 49.18$, $\epsilon^2 = 0.1272$, $q < 10^{-10}$), sleep duration ($H = 43.90$, $\epsilon^2 = 0.1129$, $q < 10^{-9}$), heart rate ($H = 37.28$, $\epsilon^2 = 0.0951$, $q < 10^{-7}$), and stress ($H = 10.04$, $q = 0.0115$).
  - Sleep duration increases across age brackets ($H = 72.27$, $\epsilon^2 = 0.1872$, $q < 10^{-14}$), rising from `6.80h` (`25-34`) to `8.10h` (`55-64`).
- **Global Mental Health (`GMHL_SYNTH_10K`, $n=10,000$):**
  - `symptom_burden` differs significantly by `diagnosis_evidence_type` ($H = 116.15$, $q < 10^{-24}$), while `ever_sought_treatment` shows no significant variation by `age_bracket` ($\chi^2 = 3.51$, $q = 0.789$), `country` ($q = 0.849$), `income_level` ($q = 0.789$), or workplace support ($q = 0.964$), empirically confirming near-independent synthetic feature generation.
  - Overall treatment utilization remains low (`19.10%` currently in therapy, `36.22%` ever sought care, `63.85%` untreated among issue-flagged respondents, and `70.77%` untreated among `65+`).
- **Clinic Capacity Simulator (`clinic_capacity_model.xlsx`):**
  - Under hypothetical staffing assumptions, **Psychiatry** (`1.50` FTE, `277` slots/mo) faces `765.6` monthly appointments (`276.4%` utilization, `488.6` unmet appointments, `7.64`-week wait). Combined FTE expansion and stepped-care telehealth reduces unmet appointments to `342.8/mo`.

## 9. Dashboard Screenshots

### Page 1 — Cross-Disorder Evidence Landscape
![Page 1 Cross-Disorder Evidence Landscape](outputs/charts/powerbi_page1_cross_disorder_landscape.png)

### Page 2 — Population Health & Care Gaps
![Page 2 Population Health and Care Gaps](outputs/charts/powerbi_page2_population_care_gaps.png)

## 10. Limitations

1. **Synthetic Mental Health Survey:** `GMHL_SYNTH_10K` is synthetic (MIT) and uses ad-hoc `0–10` / `1–10` ratings rather than clinically validated instruments (PHQ-9, GAD-7), so treatment-gap correlations should not be generalized causally.
2. **Cross-Sectional & Single-Label Scope:** Neither active dataset records visit dates (`assessment_date = NULL`) or multiple distinct condition diagnoses per person (`comorbidity_count = NULL`).
3. **ADNI Pending DUA:** `ADNI` longitudinal cognitive tables require manual LONI IDA DUA approval; `cognitive_assessments` holds `0` rows and no progression-prediction model is claimed.
4. **Demographic Omissions:** Race/ethnicity, primary language, insurance status, urban/rural geography, and `<18` cohorts are uncollected; older adults (`65+`, `0.68%`) and gender minorities (`3.16%`) are underrepresented.
5. **Power BI Binary:** Open [powerbi/NeuroLens.pbip](powerbi/NeuroLens.pbip) in Power BI Desktop (`>=2.148`) and save via **File → Save as → `NeuroLens.pbix`** to generate the compiled binary `.pbix`.

## 11. Installation and Execution Instructions

### Local Environment
```bash
git clone https://github.com/geez5/NeuroLens.git
cd NeuroLens
pip install -r requirements.txt

# 1. Run local ETL + feature engineering (Parquet & CSV)
python -c "from pathlib import Path; from src.ingestion.local_etl import run_local_etl; print(run_local_etl(Path('data')))"

# 2. Run symptom harmonization engine
python -c "from pathlib import Path; from src.harmonization.symptom_engine import export_harmonization_artifacts; export_harmonization_artifacts(Path('data'))"

# 3. Build SQLite warehouse & execute statistical/fairness/Power BI validation
python -c "from pathlib import Path; from src.analytics.sql_pipeline import build_sqlite_database; print(build_sqlite_database(Path('.')))"
python -m src.analytics.statistical_testing
python -m src.analytics.powerbi_validation
python -c "from pathlib import Path; from src.analytics.excel_simulator import build_clinic_capacity_workbook; build_clinic_capacity_workbook(Path('data/processed/neurolens.db'), Path('excel/clinic_capacity_model.xlsx'))"

# 4. Run full QA test suite
python -m unittest discover -s tests -v
```

### Google Colab Execution
Launch [00_colab_setup.ipynb](https://colab.research.google.com/github/geez5/NeuroLens/blob/main/notebooks/00_colab_setup.ipynb) or [02_pyspark_etl.ipynb](https://colab.research.google.com/github/geez5/NeuroLens/blob/main/notebooks/02_pyspark_etl.ipynb) directly in Google Colab to mount Google Drive (`MyDrive/NeuroLens`), install dependencies (`pyspark>=3.5.0`), and run Spark jobs.

See [docs/reproducibility_and_qa.md](docs/reproducibility_and_qa.md) for full Step 20 verification logs.
