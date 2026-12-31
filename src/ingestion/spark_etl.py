"""End-to-end PySpark ETL runner for NeuroLens."""

from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any

from src.harmonization.features import add_engineered_features_spark
from src.ingestion.schemas import (
    MENTAL_HEALTH_FIELDS,
    RAW_DATASET_SPECS,
    SLEEP_HEALTH_FIELDS,
    get_mental_health_schema,
    get_sleep_health_schema,
)
from src.preprocessing.cleaning import clean_mental_health_df, clean_sleep_health_df, to_snake_case


def _prepend_bin_to_path(java_home: Path) -> None:
    bin_dir = str(java_home / "bin")
    current_path = os.environ.get("PATH", "")
    parts = [p for p in current_path.split(os.pathsep) if p]
    if bin_dir.lower() not in {p.lower() for p in parts}:
        os.environ["PATH"] = f"{bin_dir}{os.pathsep}{current_path}" if current_path else bin_dir


def ensure_java_home() -> str | None:
    """Resolve JAVA_HOME (including Windows Registry fallback when IDE env is stale)."""
    java_exe = "java.exe" if os.name == "nt" else "java"
    env_home = os.environ.get("JAVA_HOME", "").strip()
    if env_home:
        candidate = Path(env_home)
        if (candidate / "bin" / java_exe).exists():
            _prepend_bin_to_path(candidate)
            return str(candidate)

    which_java = shutil.which("java")
    if which_java:
        resolved = Path(which_java).resolve()
        if resolved.parent.name.lower() == "bin":
            os.environ.setdefault("JAVA_HOME", str(resolved.parent.parent))
        return os.environ.get("JAVA_HOME") or str(resolved.parent.parent)

    if os.name == "nt":
        import winreg

        reg_locations = (
            (winreg.HKEY_CURRENT_USER, r"Environment"),
            (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment"),
        )
        for root, subkey in reg_locations:
            try:
                with winreg.OpenKey(root, subkey) as key:
                    val, _ = winreg.QueryValueEx(key, "JAVA_HOME")
            except OSError:
                continue
            expanded = os.path.expandvars(str(val).strip().strip('"'))
            if expanded:
                candidate = Path(expanded)
                if (candidate / "bin" / "java.exe").exists():
                    os.environ["JAVA_HOME"] = str(candidate)
                    _prepend_bin_to_path(candidate)
                    return str(candidate)
    return None


def create_spark_session(app_name: str = "NeuroLens-PySpark-ETL", master: str = "local[*]"):
    """Initialize and return a configured SparkSession."""
    ensure_java_home()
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


def _has_windows_hadoop_winutils() -> bool:
    """Return True on non-Windows OS or when HADOOP_HOME provides winutils.exe and hadoop.dll."""
    if os.name != "nt":
        return True
    hadoop_home = os.environ.get("HADOOP_HOME", "").strip()
    if not hadoop_home:
        return False
    bin_dir = Path(hadoop_home) / "bin"
    return (bin_dir / "winutils.exe").exists() and (bin_dir / "hadoop.dll").exists()


def _export_via_pandas(df, parquet_dir: Path, csv_dir: Path, output_subdir: str) -> None:
    """Write Spark DataFrame outputs via pandas/pyarrow when Windows Hadoop winutils is unavailable."""
    for target_dir in (parquet_dir, csv_dir):
        shutil.rmtree(target_dir / "_temporary", ignore_errors=True)
        target_dir.mkdir(parents=True, exist_ok=True)

    pdf = df.toPandas()
    pdf.to_parquet(parquet_dir / f"{output_subdir}.parquet", index=False)

    array_cols = [
        field.name for field in df.schema.fields if field.dataType.typeName() == "array"
    ]
    csv_pdf = pdf.copy()
    for col in array_cols:
        csv_pdf[col] = csv_pdf[col].apply(
            lambda v: "|".join(str(x) for x in v)
            if isinstance(v, (list, tuple)) or hasattr(v, "__iter__") and not isinstance(v, (str, bytes))
            else ("" if v is None else str(v))
        )
    csv_pdf.to_csv(csv_dir / f"{output_subdir}.csv", index=False)


def export_cleaned_dataset(df, processed_root: Path, output_subdir: str) -> dict[str, Path]:
    """Export cleaned Spark DataFrame as both Parquet and CSV (plus array-stringified CSV)."""
    from pyspark.sql import functions as F

    out_dir = processed_root / output_subdir
    parquet_dir = out_dir / "parquet"
    csv_dir = out_dir / "csv"
    out_dir.mkdir(parents=True, exist_ok=True)

    if not _has_windows_hadoop_winutils():
        _export_via_pandas(df, parquet_dir, csv_dir, output_subdir)
        return {"parquet_dir": parquet_dir, "csv_dir": csv_dir}

    try:
        df.write.mode("overwrite").parquet(str(parquet_dir))

        # Convert array columns to pipe-delimited strings for CSV compatibility
        csv_df = df
        for field in df.schema.fields:
            if field.dataType.typeName() == "array":
                csv_df = csv_df.withColumn(field.name, F.concat_ws("|", F.col(field.name)))

        csv_df.coalesce(1).write.mode("overwrite").option("header", "true").csv(str(csv_dir))
    except Exception as exc:
        if os.name == "nt" and any(
            marker in str(exc) for marker in ("checkHadoopHome", "winutils", "NativeIO", "HADOOP_HOME")
        ):
            _export_via_pandas(df, parquet_dir, csv_dir, output_subdir)
        else:
            raise
    return {"parquet_dir": parquet_dir, "csv_dir": csv_dir}


def count_parquet_rows(spark, parquet_dir: Path) -> int:
    """Verify exported Parquet row count via Spark or pandas/pyarrow fallback on Windows."""
    if _has_windows_hadoop_winutils():
        return int(spark.read.parquet(str(parquet_dir)).count())
    import pandas as pd

    return int(len(pd.read_parquet(parquet_dir)))


def run_pyspark_etl(spark, data_root: Path) -> list[dict[str, Any]]:
    """Run separate ingestion, cleaning, validation, and Parquet/CSV export for each raw dataset."""
    processed_root = data_root / "processed"
    results: list[dict[str, Any]] = []

    schema_map = {
        "global_mental_health_and_lifestyle": (get_mental_health_schema(), clean_mental_health_df),
        "sleep_health_and_lifestyle": (get_sleep_health_schema(), clean_sleep_health_df),
    }

    core_cols_map = {
        "global_mental_health_and_lifestyle": [to_snake_case(c[0]) for c in MENTAL_HEALTH_FIELDS],
        "sleep_health_and_lifestyle": [to_snake_case(c[0]) for c in SLEEP_HEALTH_FIELDS],
    }

    for key, spec in RAW_DATASET_SPECS.items():
        csv_path = data_root / spec.relative_csv_path
        if not csv_path.exists():
            results.append({"dataset": key, "status": "skipped_missing", "path": str(csv_path)})
            continue

        schema, cleaner = schema_map[key]
        raw_df = ingest_raw_csv(spark, csv_path, schema)
        cleaned_df, stats = cleaner(raw_df, cohort_id=spec.cohort_id)
        featured_df = add_engineered_features_spark(
            cleaned_df,
            dataset_key=key,
            core_columns=core_cols_map[key],
        )
        export_paths = export_cleaned_dataset(featured_df, processed_root, spec.output_subdir)
        stats.update({
            "status": "exported",
            "cohort_id": spec.cohort_id,
            "parquet_dir": str(export_paths["parquet_dir"]),
            "csv_dir": str(export_paths["csv_dir"]),
            "cleaned_column_count": len(featured_df.columns),
        })
        results.append(stats)

    return results
