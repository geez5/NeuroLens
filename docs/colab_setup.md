# Google Colab Environment Setup

This guide explains how to run **NeuroLens** notebooks in Google Colab with Google Drive storage and GitHub code synchronization.

## 1. Launch Colab

Open the environment setup notebook directly in Colab:

- URL: `https://colab.research.google.com/github/geez5/NeuroLens/blob/main/notebooks/00_colab_setup.ipynb`

## 2. Folder Mapping (GitHub <-> Google Drive)

| Purpose | GitHub (`NeuroLens/`) | Google Drive (`MyDrive/NeuroLens/`) |
| --- | --- | --- |
| Datasets (raw, processed, metadata) | `data/` (tracked placeholders only) | `datasets/` (`raw/`, `processed/`, `metadata/`) |
| Notebooks | `notebooks/` | `notebooks/` |
| Python modules | `src/` | — |
| SQL queries | `sql/` | `sql/` |
| Capacity model workbook | `excel/` | `excel/clinic_capacity_model.xlsx` |
| BI dashboard | `powerbi/` | `powerbi/NeuroLens.pbix` |
| Charts, tables, reports | `outputs/` | `outputs/` (`charts/`, `summary_tables/`, `reports/`) |

## 3. Verifying the Runtime

Running `notebooks/00_colab_setup.ipynb` performs:
1. `drive.mount('/content/drive')` and verifies `/content/drive/MyDrive/NeuroLens`.
2. Clones/updates `https://github.com/geez5/NeuroLens.git` into `/content/NeuroLens` and adds it to `sys.path`.
3. Installs packages from `requirements.txt`.
4. Initializes a local `SparkSession` and validates `src` subpackages (`ingestion`, `preprocessing`, `harmonization`, `analytics`, `validation`).
