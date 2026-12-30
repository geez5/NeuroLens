"""Feature engineering definitions and PySpark transformations for NeuroLens."""

from __future__ import annotations

from typing import Sequence

CORE_SYMPTOM_COLS: tuple[str, ...] = (
    "feeling_sad_down",
    "loss_of_interest",
    "sleep_trouble",
    "fatigue",
    "poor_appetite_or_overeating",
    "feeling_worthless",
    "concentration_difficulty",
    "anxious_nervous",
    "mood_swings",
    "irritability",
    "obsessive_thoughts",
    "compulsive_behavior",
)


def classify_age_bracket(age: float | int | None) -> str:
    """Map numeric age in years to standardized adult age brackets."""
    if age is None:
        return "Unknown"
    if age < 18:
        return "<18"
    if age <= 24:
        return "18-24"
    if age <= 34:
        return "25-34"
    if age <= 44:
        return "35-44"
    if age <= 54:
        return "45-54"
    if age <= 64:
        return "55-64"
    return "65+"


def classify_sleep_category(hours: float | None) -> str:
    """Map nightly sleep duration (hours) to standardized clinical sleep bands."""
    if hours is None:
        return "Unknown"
    if hours < 6.0:
        return "Short (<6h)"
    if hours < 7.0:
        return "Borderline (6-7h)"
    if hours <= 9.0:
        return "Optimal (7-9h)"
    return "Long (>9h)"


def classify_screen_time_category(hours: float | None) -> str:
    """Map daily screen time (hours/day) to low/moderate/high exposure tiers."""
    if hours is None:
        return "Unknown"
    if hours < 4.0:
        return "Low (<4h)"
    if hours < 8.0:
        return "Moderate (4-8h)"
    return "High (8h+)"


def add_engineered_features_spark(
    df,
    dataset_key: str,
    core_columns: Sequence[str],
    condition_indicator_cols: Sequence[str] = (),
):
    """Add harmonized Step 7 engineered features to a cleaned PySpark DataFrame."""
    from pyspark.sql import functions as F
    from pyspark.sql.types import DateType, DoubleType, IntegerType

    sleep_col = "sleep_hours_night" if "sleep_hours_night" in df.columns else "sleep_duration"

    # 1. age_bracket
    out = df.withColumn(
        "age_bracket",
        F.when(F.col("age").isNull(), F.lit("Unknown"))
        .when(F.col("age") < 18, F.lit("<18"))
        .when(F.col("age") <= 24, F.lit("18-24"))
        .when(F.col("age") <= 34, F.lit("25-34"))
        .when(F.col("age") <= 44, F.lit("35-44"))
        .when(F.col("age") <= 54, F.lit("45-54"))
        .when(F.col("age") <= 64, F.lit("55-64"))
        .otherwise(F.lit("65+")),
    )

    # 2. sleep_category
    out = out.withColumn(
        "sleep_category",
        F.when(F.col(sleep_col).isNull(), F.lit("Unknown"))
        .when(F.col(sleep_col) < 6.0, F.lit("Short (<6h)"))
        .when(F.col(sleep_col) < 7.0, F.lit("Borderline (6-7h)"))
        .when(F.col(sleep_col) <= 9.0, F.lit("Optimal (7-9h)"))
        .otherwise(F.lit("Long (>9h)")),
    )

    # 3. screen_time_category
    if "screen_time_hours_day" in out.columns:
        out = out.withColumn(
            "screen_time_category",
            F.when(F.col("screen_time_hours_day").isNull(), F.lit("Unknown"))
            .when(F.col("screen_time_hours_day") < 4.0, F.lit("Low (<4h)"))
            .when(F.col("screen_time_hours_day") < 8.0, F.lit("Moderate (4-8h)"))
            .otherwise(F.lit("High (8h+)")),
        )
    else:
        out = out.withColumn("screen_time_category", F.lit("Not Collected"))

    # 4. symptom_burden (0-100 scale across available 0-10 core symptom items)
    present_symptom_cols = [c for c in CORE_SYMPTOM_COLS if c in out.columns]
    if present_symptom_cols:
        non_null_sum = sum(F.coalesce(F.col(c).cast("double"), F.lit(0.0)) for c in present_symptom_cols)
        non_null_cnt = sum(F.when(F.col(c).isNotNull(), F.lit(1)).otherwise(F.lit(0)) for c in present_symptom_cols)
        out = out.withColumn(
            "symptom_burden",
            F.when(non_null_cnt > 0, F.round((non_null_sum / non_null_cnt) * F.lit(10.0), 2))
            .otherwise(F.lit(None).cast(DoubleType())),
        ).withColumn(
            "symptom_burden_tier",
            F.when(F.col("symptom_burden").isNull(), F.lit("Not Collected"))
            .when(F.col("symptom_burden") < 33.0, F.lit("Low (<33)"))
            .when(F.col("symptom_burden") < 66.0, F.lit("Moderate (33-66)"))
            .otherwise(F.lit("High (>=66)")),
        )
    else:
        out = out.withColumn("symptom_burden", F.lit(None).cast(DoubleType())).withColumn(
            "symptom_burden_tier", F.lit("Not Collected")
        )

    # 5. data_completeness_score (proportion of non-null core columns in [0, 1])
    core_list = [c for c in core_columns if c in out.columns]
    non_null_core = sum(F.when(F.col(c).isNotNull(), F.lit(1.0)).otherwise(F.lit(0.0)) for c in core_list)
    out = out.withColumn("data_completeness_score", F.round(non_null_core / F.lit(float(len(core_list))), 4))

    # 6. diagnosis_evidence_type
    if dataset_key == "global_mental_health_and_lifestyle":
        out = out.withColumn(
            "diagnosis_evidence_type",
            F.when(F.col("previously_diagnosed") == 1, F.lit("self_reported_prior_diagnosis"))
            .when(F.col("has_mental_health_issue") == 1, F.lit("self_reported_symptoms_only"))
            .otherwise(F.lit("no_reported_condition")),
        )
    elif dataset_key == "sleep_health_and_lifestyle":
        out = out.withColumn(
            "diagnosis_evidence_type",
            F.when(F.col("sleep_disorder_clean") != "None", F.lit("unverified_condition_label"))
            .otherwise(F.lit("no_reported_condition")),
        )
    else:
        out = out.withColumn("diagnosis_evidence_type", F.lit("unknown"))

    # 7. assessment_date (NULL when cross-sectional source lacks date; parsed from examdate when present)
    if "examdate" in out.columns:
        out = out.withColumn("assessment_date", F.to_date(F.col("examdate"))).withColumn(
            "assessment_date_source", F.lit("source_examdate")
        )
    else:
        out = out.withColumn("assessment_date", F.lit(None).cast(DateType())).withColumn(
            "assessment_date_source", F.lit("not_available_in_source")
        )

    # 8. comorbidity_count ONLY where multiple condition records genuinely exist (>= 2 distinct condition columns)
    valid_cond_cols = [c for c in condition_indicator_cols if c in out.columns]
    if len(valid_cond_cols) >= 2:
        cond_sum = sum(F.coalesce(F.col(c).cast("int"), F.lit(0)) for c in valid_cond_cols)
        out = out.withColumn("comorbidity_count", cond_sum.cast(IntegerType())).withColumn(
            "comorbidity_status", F.lit("computed_from_distinct_conditions")
        )
    else:
        out = out.withColumn("comorbidity_count", F.lit(None).cast(IntegerType())).withColumn(
            "comorbidity_status", F.lit("not_evaluable_single_label_dataset")
        )

    return out
