# NeuroLens PySpark ETL Pipeline (`02_pyspark_etl.ipynb`)

Reproducible PySpark data engineering pipeline implemented in [src/ingestion/schemas.py](../src/ingestion/schemas.py), [src/preprocessing/cleaning.py](../src/preprocessing/cleaning.py), and [src/ingestion/spark_etl.py](../src/ingestion/spark_etl.py).

## Pipeline Stages

1. **Colab & Drive Setup:** Installs `pyspark` in Colab, mounts Google Drive (`/content/drive/MyDrive/NeuroLens`), and syncs `https://github.com/geez5/NeuroLens.git`.
2. **SparkSession:** Configures UTC timezone and Snappy Parquet compression.
3. **Separate Ingestion & Explicit Schemas:** Reads `mental_health.csv` (`51` typed fields) and `Sleep_health_and_lifestyle_dataset.csv` (`13` typed fields) with `nullValue=""` so literal `"None"` strings in `Sleep Disorder` are not coerced to `NULL`.
4. **Column Standardization:** Converts all column names to `snake_case` (e.g., `Person ID` → `person_id`, `Quality of Sleep` → `quality_of_sleep`).
5. **Deduplication:** Applies exact-row `dropDuplicates()` and primary-key deduplication on `person_id` for Sleep Health.
6. **Numeric & Categorical Validation:** Enforces explicit numeric bounds and allowed categorical value sets, recording any violations in `validation_issues` and `is_valid_record` (`0`/`1`).
7. **Missing Value Rules:**
   - Blank, `"NA"`, `"N/A"`, `"null"`, and `"nan"` strings are normalized to `NULL`.
   - Structural `"None"` in `sleep_disorder` is preserved as `"None"` (`has_sleep_disorder = 0`).
   - Out-of-range numeric values are nullified in cleaned columns with `<col>_is_missing` indicator flags rather than naive mean imputation.
8. **Raw Value Preservation:** Retains `*_raw` columns alongside every transformed or parsed feature (e.g., `bmi_category_raw` vs. `bmi_category_clean`, `blood_pressure_raw` vs. `systolic_bp` / `diastolic_bp`).
9. **Lineage & Cohort Identifiers:** Adds `source_dataset`, `cohort_id` (`GMHL_SYNTH_10K`, `SHL_OCC_374`), `record_id`, `etl_pipeline_version`, and `ingested_at_utc`.
10. **Parquet & CSV Export:** Writes cleaned outputs to `datasets/processed/<dataset>/parquet/` and `datasets/processed/<dataset>/csv/`.
