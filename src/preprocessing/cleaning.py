"""PySpark preprocessing, validation, missing-data handling, and lineage helpers."""

from __future__ import annotations

import re
from typing import Iterable


def to_snake_case(name: str) -> str:
    """Convert column names with spaces or mixed case into clean snake_case."""
    cleaned = re.sub(r"[^0-9a-zA-Z]+", "_", name.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned.lower()


def standardize_column_names(df):
    """Rename all DataFrame columns to snake_case."""
    renamed = df
    for col_name in df.columns:
        target = to_snake_case(col_name)
        if col_name != target:
            renamed = renamed.withColumnRenamed(col_name, target)
    return renamed


def normalize_blank_strings(df, exclude_cols: Iterable[str] = ()):
    """Trim whitespace and convert empty/NA-like strings to NULL while preserving structural 'None'."""
    from pyspark.sql import functions as F
    from pyspark.sql.types import StringType

    excluded = set(exclude_cols)
    out = df
    for field in out.schema.fields:
        if isinstance(field.dataType, StringType) and field.name not in excluded:
            c = F.trim(F.col(field.name))
            out = out.withColumn(
                field.name,
                F.when(F.col(field.name).isNull(), F.lit(None))
                .when(F.lower(c).isin("", "na", "n/a", "null", "nan"), F.lit(None))
                .otherwise(c),
            )
    return out


def add_lineage_columns(df, source_dataset: str, cohort_id: str, id_col: str | None = None):
    """Attach source dataset, cohort identifier, deterministic record_id, and ingestion timestamp."""
    from pyspark.sql import Window
    from pyspark.sql import functions as F

    out = (
        df.withColumn("source_dataset", F.lit(source_dataset))
        .withColumn("cohort_id", F.lit(cohort_id))
        .withColumn("etl_pipeline_version", F.lit("1.0.0"))
        .withColumn("ingested_at_utc", F.current_timestamp())
    )
    if id_col and id_col in out.columns:
        out = out.withColumn("record_id", F.concat(F.lit(f"{cohort_id}_"), F.col(id_col).cast("string")))
    else:
        w = Window.orderBy(F.monotonically_increasing_id())
        out = out.withColumn("record_id", F.concat(F.lit(f"{cohort_id}_"), F.row_number().over(w).cast("string")))
    return out


def clean_mental_health_df(raw_df, cohort_id: str = "GMHL_SYNTH_10K"):
    """Clean, validate, and enrich Global Mental Health & Lifestyle DataFrame while preserving raw values."""
    from pyspark.sql import functions as F

    df = standardize_column_names(raw_df)
    raw_count = df.count()

    # Exact duplicate removal
    df = df.dropDuplicates()
    dedup_count = df.count()

    # Normalize blanks in string columns
    df = normalize_blank_strings(df)

    # Preserve original values for categorical/mapped columns before cleaning
    raw_preserve_cols = [
        "gender",
        "country",
        "education",
        "marital_status",
        "income_level",
        "employment_status",
        "remote_work",
        "company_mental_health_support",
        "exercise_per_week",
        "alcohol_frequency",
        "smoking",
        "diet_quality",
        "discuss_mental_health",
    ]
    for col_name in raw_preserve_cols:
        df = df.withColumn(f"{col_name}_raw", F.col(col_name))

    # Standardized categorical clean columns & ordinal mappings
    df = df.withColumn(
        "gender_clean",
        F.when(F.col("gender").isNull(), F.lit("Missing"))
        .otherwise(F.col("gender")),
    ).withColumn(
        "exercise_sessions_per_week_est",
        F.when(F.col("exercise_per_week") == "Never", F.lit(0.0))
        .when(F.col("exercise_per_week") == "1-2 times", F.lit(1.5))
        .when(F.col("exercise_per_week") == "3-4 times", F.lit(3.5))
        .when(F.col("exercise_per_week") == "5+ times", F.lit(5.5))
        .otherwise(F.lit(None).cast("double")),
    )

    # Range validation checks (flagging invalid values without dropping raw columns)
    range_rules = [
        ("age", 18, 100),
        ("work_hours_per_week", 0, 112),
        ("job_satisfaction", 1, 10),
        ("work_stress_level", 1, 10),
        ("work_life_balance", 1, 10),
        ("ever_bullied_at_work", 0, 1),
        ("sleep_hours_night", 0.0, 24.0),
        ("caffeine_drinks_day", 0, 20),
        ("screen_time_hours_day", 0.0, 24.0),
        ("social_media_hours_day", 0.0, 24.0),
        ("hobby_time_hours_week", 0, 100),
        ("financial_stress", 1, 10),
        ("feeling_sad_down", 0, 10),
        ("loss_of_interest", 0, 10),
        ("sleep_trouble", 0, 10),
        ("fatigue", 0, 10),
        ("poor_appetite_or_overeating", 0, 10),
        ("feeling_worthless", 0, 10),
        ("concentration_difficulty", 0, 10),
        ("anxious_nervous", 0, 10),
        ("panic_attacks", 0, 4),
        ("mood_swings", 0, 10),
        ("irritability", 0, 10),
        ("obsessive_thoughts", 0, 10),
        ("compulsive_behavior", 0, 10),
        ("self_harm_thoughts", 0, 1),
        ("suicidal_thoughts", 0, 1),
        ("family_history_mental_illness", 0, 1),
        ("previously_diagnosed", 0, 1),
        ("ever_sought_treatment", 0, 1),
        ("on_therapy_now", 0, 1),
        ("on_medication", 0, 1),
        ("trauma_history", 0, 1),
        ("social_support", 1, 10),
        ("close_friends_count", 0, 50),
        ("feel_understood", 1, 10),
        ("loneliness", 1, 10),
        ("has_mental_health_issue", 0, 1),
    ]

    invalid_exprs = []
    for col_name, lo, hi in range_rules:
        df = df.withColumn(f"{col_name}_raw", F.col(col_name))
        is_invalid = F.col(col_name).isNotNull() & ((F.col(col_name) < lo) | (F.col(col_name) > hi))
        invalid_exprs.append(F.when(is_invalid, F.lit(f"{col_name}_out_of_range")))
        # Documented rule: nullify out-of-range numeric values in clean column while keeping *_raw
        df = df.withColumn(col_name, F.when(is_invalid, F.lit(None)).otherwise(F.col(col_name)))
        df = df.withColumn(f"{col_name}_is_missing", F.col(col_name).isNull().cast("int"))

    # Categorical domain validation checks
    categorical_domains = {
        "gender": ["Female", "Male", "Non-binary", "Prefer not to say"],
        "income_level": ["Low", "Middle", "High"],
        "remote_work": ["No", "Hybrid", "Yes"],
        "company_mental_health_support": ["No", "Not sure", "Yes"],
        "exercise_per_week": ["Never", "1-2 times", "3-4 times", "5+ times"],
        "alcohol_frequency": ["Never", "Rarely", "Weekly", "Daily"],
        "smoking": ["Never", "Former", "Current"],
        "diet_quality": ["Poor", "Average", "Good", "Excellent"],
        "discuss_mental_health": ["Never", "Rarely", "Sometimes", "Yes easily"],
    }
    for cat_col, allowed in categorical_domains.items():
        bad_cat = F.col(cat_col).isNotNull() & (~F.col(cat_col).isin(allowed))
        invalid_exprs.append(F.when(bad_cat, F.lit(f"{cat_col}_unexpected_category")))

    df = df.withColumn("validation_issues", F.filter(F.array(*invalid_exprs), lambda x: x.isNotNull()))
    df = df.withColumn("is_valid_record", (F.size("validation_issues") == 0).cast("int"))

    df = add_lineage_columns(df, source_dataset="global_mental_health_and_lifestyle", cohort_id=cohort_id)
    stats = {
        "dataset": "global_mental_health_and_lifestyle",
        "raw_rows": raw_count,
        "dedup_rows": dedup_count,
        "duplicates_removed": raw_count - dedup_count,
        "valid_rows": df.filter(F.col("is_valid_record") == 1).count(),
    }
    return df, stats


def clean_sleep_health_df(raw_df, cohort_id: str = "SHL_OCC_374"):
    """Clean, validate, and enrich Sleep Health & Lifestyle DataFrame while preserving raw values."""
    from pyspark.sql import functions as F

    df = standardize_column_names(raw_df)
    raw_count = df.count()

    # Exact duplicate removal + primary key check on person_id
    df = df.dropDuplicates().dropDuplicates(["person_id"])
    dedup_count = df.count()

    # Preserve structural 'None' in sleep_disorder (means No Sleep Disorder, not missing)
    df = normalize_blank_strings(df, exclude_cols=("sleep_disorder",))

    # Preserve raw values before normalization/splitting
    for col_name in [
        "age",
        "gender",
        "occupation",
        "bmi_category",
        "blood_pressure",
        "sleep_disorder",
        "sleep_duration",
        "quality_of_sleep",
        "stress_level",
        "physical_activity_level",
        "heart_rate",
        "daily_steps",
    ]:
        df = df.withColumn(f"{col_name}_raw", F.col(col_name))

    # Harmonize BMI Category ('Normal Weight' -> 'Normal')
    df = df.withColumn(
        "bmi_category_clean",
        F.when(F.col("bmi_category") == "Normal Weight", F.lit("Normal"))
        .when(F.col("bmi_category").isNull(), F.lit("Missing"))
        .otherwise(F.col("bmi_category")),
    )

    # Normalize Occupation whitespace while documenting Salesperson vs Sales Representative
    df = df.withColumn(
        "occupation_clean",
        F.when(F.col("occupation").isNull(), F.lit("Missing"))
        .otherwise(F.trim(F.col("occupation"))),
    )

    # Documented rule for Sleep Disorder: literal 'None' or NULL -> 'No Sleep Disorder' in clean label
    df = df.withColumn(
        "sleep_disorder_clean",
        F.when(F.col("sleep_disorder").isNull() | (F.lower(F.trim(F.col("sleep_disorder"))) == "none"), F.lit("None"))
        .otherwise(F.trim(F.col("sleep_disorder"))),
    ).withColumn(
        "has_sleep_disorder",
        F.when(F.col("sleep_disorder_clean") == "None", F.lit(0)).otherwise(F.lit(1)),
    )

    # Split Blood Pressure string ('systolic/diastolic') into validated numeric columns
    bp_valid = F.col("blood_pressure").rlike(r"^\d{2,3}/\d{2,3}$")
    df = df.withColumn(
        "systolic_bp",
        F.when(bp_valid, F.split(F.col("blood_pressure"), "/").getItem(0).cast("int")),
    ).withColumn(
        "diastolic_bp",
        F.when(bp_valid, F.split(F.col("blood_pressure"), "/").getItem(1).cast("int")),
    )

    # Numeric range validation
    range_rules = [
        ("age", 18, 100),
        ("sleep_duration", 0.0, 24.0),
        ("quality_of_sleep", 1, 10),
        ("physical_activity_level", 0, 300),
        ("stress_level", 1, 10),
        ("heart_rate", 30, 220),
        ("daily_steps", 0, 50000),
        ("systolic_bp", 60, 260),
        ("diastolic_bp", 30, 160),
    ]

    invalid_exprs = [F.when(~bp_valid, F.lit("blood_pressure_invalid_format"))]
    for col_name, lo, hi in range_rules:
        is_invalid = F.col(col_name).isNotNull() & ((F.col(col_name) < lo) | (F.col(col_name) > hi))
        invalid_exprs.append(F.when(is_invalid, F.lit(f"{col_name}_out_of_range")))
        df = df.withColumn(col_name, F.when(is_invalid, F.lit(None)).otherwise(F.col(col_name)))
        df = df.withColumn(f"{col_name}_is_missing", F.col(col_name).isNull().cast("int"))

    df = df.withColumn(
        "bp_order_invalid",
        F.when(
            F.col("systolic_bp").isNotNull() & F.col("diastolic_bp").isNotNull() & (F.col("systolic_bp") <= F.col("diastolic_bp")),
            F.lit("systolic_le_diastolic"),
        ),
    )
    invalid_exprs.append(F.col("bp_order_invalid"))

    sleep_categorical_domains = {
        "gender": ["Male", "Female"],
        "bmi_category_clean": ["Normal", "Overweight", "Obese"],
        "sleep_disorder_clean": ["None", "Insomnia", "Sleep Apnea"],
    }
    for cat_col, allowed in sleep_categorical_domains.items():
        bad_cat = F.col(cat_col).isNotNull() & (~F.col(cat_col).isin(allowed))
        invalid_exprs.append(F.when(bad_cat, F.lit(f"{cat_col}_unexpected_category")))

    df = df.withColumn("validation_issues", F.filter(F.array(*invalid_exprs), lambda x: x.isNotNull())).drop("bp_order_invalid")
    df = df.withColumn("is_valid_record", (F.size("validation_issues") == 0).cast("int"))

    df = add_lineage_columns(
        df,
        source_dataset="sleep_health_and_lifestyle",
        cohort_id=cohort_id,
        id_col="person_id",
    )
    stats = {
        "dataset": "sleep_health_and_lifestyle",
        "raw_rows": raw_count,
        "dedup_rows": dedup_count,
        "duplicates_removed": raw_count - dedup_count,
        "valid_rows": df.filter(F.col("is_valid_record") == 1).count(),
    }
    return df, stats
