"""Explicit schema definitions and dataset registry for PySpark ingestion."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RawDatasetSpec:
    """Configuration for ingesting a raw CSV dataset."""

    dataset_key: str
    cohort_id: str
    relative_csv_path: str
    output_subdir: str


RAW_DATASET_SPECS: dict[str, RawDatasetSpec] = {
    "global_mental_health_and_lifestyle": RawDatasetSpec(
        dataset_key="global_mental_health_and_lifestyle",
        cohort_id="GMHL_SYNTH_10K",
        relative_csv_path="raw/global_mental_health_and_lifestyle/mental_health.csv",
        output_subdir="global_mental_health_and_lifestyle",
    ),
    "sleep_health_and_lifestyle": RawDatasetSpec(
        dataset_key="sleep_health_and_lifestyle",
        cohort_id="SHL_OCC_374",
        relative_csv_path="raw/sleep_health_and_lifestyle/Sleep_health_and_lifestyle_dataset.csv",
        output_subdir="sleep_health_and_lifestyle",
    ),
}

# Field specification tuples: (raw_column_name, spark_type_name, nullable)
MENTAL_HEALTH_FIELDS: list[tuple[str, str, bool]] = [
    ("Age", "int", True),
    ("Gender", "string", True),
    ("Country", "string", True),
    ("Education", "string", True),
    ("Marital_Status", "string", True),
    ("Income_Level", "string", True),
    ("Employment_Status", "string", True),
    ("Work_Hours_Per_Week", "int", True),
    ("Remote_Work", "string", True),
    ("Job_Satisfaction", "int", True),
    ("Work_Stress_Level", "int", True),
    ("Work_Life_Balance", "int", True),
    ("Ever_Bullied_At_Work", "int", True),
    ("Company_Mental_Health_Support", "string", True),
    ("Exercise_Per_Week", "string", True),
    ("Sleep_Hours_Night", "double", True),
    ("Caffeine_Drinks_Day", "int", True),
    ("Alcohol_Frequency", "string", True),
    ("Smoking", "string", True),
    ("Screen_Time_Hours_Day", "double", True),
    ("Social_Media_Hours_Day", "double", True),
    ("Hobby_Time_Hours_Week", "int", True),
    ("Diet_Quality", "string", True),
    ("Financial_Stress", "int", True),
    ("Feeling_Sad_Down", "int", True),
    ("Loss_Of_Interest", "int", True),
    ("Sleep_Trouble", "int", True),
    ("Fatigue", "int", True),
    ("Poor_Appetite_Or_Overeating", "int", True),
    ("Feeling_Worthless", "int", True),
    ("Concentration_Difficulty", "int", True),
    ("Anxious_Nervous", "int", True),
    ("Panic_Attacks", "int", True),
    ("Mood_Swings", "int", True),
    ("Irritability", "int", True),
    ("Obsessive_Thoughts", "int", True),
    ("Compulsive_Behavior", "int", True),
    ("Self_Harm_Thoughts", "int", True),
    ("Suicidal_Thoughts", "int", True),
    ("Family_History_Mental_Illness", "int", True),
    ("Previously_Diagnosed", "int", True),
    ("Ever_Sought_Treatment", "int", True),
    ("On_Therapy_Now", "int", True),
    ("On_Medication", "int", True),
    ("Trauma_History", "int", True),
    ("Social_Support", "int", True),
    ("Close_Friends_Count", "int", True),
    ("Feel_Understood", "int", True),
    ("Loneliness", "int", True),
    ("Discuss_Mental_Health", "string", True),
    ("Has_Mental_Health_Issue", "int", True),
]

SLEEP_HEALTH_FIELDS: list[tuple[str, str, bool]] = [
    ("Person ID", "int", True),
    ("Gender", "string", True),
    ("Age", "int", True),
    ("Occupation", "string", True),
    ("Sleep Duration", "double", True),
    ("Quality of Sleep", "int", True),
    ("Physical Activity Level", "int", True),
    ("Stress Level", "int", True),
    ("BMI Category", "string", True),
    ("Blood Pressure", "string", True),
    ("Heart Rate", "int", True),
    ("Daily Steps", "int", True),
    ("Sleep Disorder", "string", True),
]


def to_spark_struct(fields: list[tuple[str, str, bool]]):
    """Build a PySpark StructType from field specification tuples."""
    from pyspark.sql.types import DoubleType, IntegerType, StringType, StructField, StructType

    type_map = {
        "int": IntegerType(),
        "double": DoubleType(),
        "string": StringType(),
    }
    return StructType([StructField(name, type_map[tname], nullable) for name, tname, nullable in fields])


def get_mental_health_schema():
    """Return explicit StructType schema for mental_health.csv."""
    return to_spark_struct(MENTAL_HEALTH_FIELDS)


def get_sleep_health_schema():
    """Return explicit StructType schema for Sleep_health_and_lifestyle_dataset.csv."""
    return to_spark_struct(SLEEP_HEALTH_FIELDS)
