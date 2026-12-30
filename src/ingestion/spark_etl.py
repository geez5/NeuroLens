"""End-to-end PySpark ETL runner for NeuroLens."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from src.ingestion.schemas import (
    RAW_DATASET_SPECS,
    get_mental_health_schema,
    get_sleep_health_schema,
)
from src.preprocessing.cleaning import clean_mental_health_df, clean_sleep_health_df


def create_spark_session(app_name: str = "NeuroLens-PySpark-ETL", master: str = "local[*]"):
    """Initialize and return a configured SparkSession."""
    from pyspark.sql import SparkSession

    spark = (
        SparkSession.builder.appName(app_name)
        .master(master)
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.parquet.compression.codec", "snappy")
        .getOrCreate()
    )
    spark.sparkContext.setLogLevel("WARN")
    return spark


def ingest_raw_csv(spark, csv_path: Path, schema):
    """Ingest a single raw CSV with explicit schema while keeping literal 'None' strings intact."""
    return (
        spark.read.format("csv")
        .option("header", "true")
        .option("nullValue", "")
        .option("nanValue", "NaN")
        .option("mode", "PERMISSIVE")
        .schema(schema)
        .load(str(csv_path))
    )


def export_cleaned_dataset(df, processed_root: Path, output_subdir: str) -> dict[str, Path]:
    """Export cleaned Spark DataFrame as both Parquet and CSV (plus array-stringified CSV)."""
    from pyspark.sql import functions as F

    out_dir = processed_root / output_subdir
    parquet_dir = out_dir / "parquet"
    csv_dir = out_dir / "csv"
    out_dir.mkdir(parents=True, exist_ok=True)

    df.write.mode("overwrite").parquet(str(parquet_dir))

    # Convert array columns to pipe-delimited strings for CSV compatibility
    csv_df = df
    for field in df.schema.fields:
        if field.dataType.typeName() == "array":
            csv_df = csv_df.withColumn(field.name, F.concat_ws("|", F.col(field.name)))

    csv_df.coalesce(1).write.mode("overwrite").option("header", "true").csv(str(csv_dir))
    return {"parquet_dir": parquet_dir, "csv_dir": csv_dir}


def run_pyspark_etl(spark, data_root: Path) -> list[dict[str, Any]]:
    """Run separate ingestion, cleaning, validation, and Parquet/CSV export for each raw dataset."""
    processed_root = data_root / "processed"
    results: list[dict[str, Any]] = []

    schema_map = {
        "global_mental_health_and_lifestyle": (get_mental_health_schema(), clean_mental_health_df),
        "sleep_health_and_lifestyle": (get_sleep_health_schema(), clean_sleep_health_df),
    }

    for key, spec in RAW_DATASET_SPECS.items():
        csv_path = data_root / spec.relative_csv_path
        if not csv_path.exists():
            results.append({"dataset": key, "status": "skipped_missing", "path": str(csv_path)})
            continue

        schema, cleaner = schema_map[key]
        raw_df = ingest_raw_csv(spark, csv_path, schema)
        cleaned_df, stats = cleaner(raw_df, cohort_id=spec.cohort_id)
        export_paths = export_cleaned_dataset(cleaned_df, processed_root, spec.output_subdir)
        stats.update({
            "status": "exported",
            "cohort_id": spec.cohort_id,
            "parquet_dir": str(export_paths["parquet_dir"]),
            "csv_dir": str(export_paths["csv_dir"]),
            "cleaned_column_count": len(cleaned_df.columns),
        })
        results.append(stats)

    return results
