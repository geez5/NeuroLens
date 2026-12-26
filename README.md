# NeuroLens

Neurological epidemiology, comorbidity, lifestyle, and clinical capacity analytics pipeline.

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/geez5/NeuroLens/blob/main/notebooks/00_colab_setup.ipynb)

## Repository Structure

```text
NeuroLens/
├── data/
│   ├── raw/
│   ├── processed/
│   └── metadata/
├── notebooks/
├── src/
│   ├── ingestion/
│   ├── preprocessing/
│   ├── harmonization/
│   ├── analytics/
│   └── validation/
├── sql/
├── excel/
├── powerbi/
├── outputs/
├── docs/
└── README.md
```

## Google Colab & Drive Integration

1. Open [notebooks/00_colab_setup.ipynb](notebooks/00_colab_setup.ipynb) directly in Google Colab using the **Open In Colab** badge above.
2. Run the setup cells to mount Google Drive (`/content/drive/MyDrive/NeuroLens`), clone or pull this repository, install dependencies from `requirements.txt`, and verify PySpark and `src` imports.
3. See [docs/colab_setup.md](docs/colab_setup.md) for detailed environment configuration and folder mapping between GitHub and Google Drive.
