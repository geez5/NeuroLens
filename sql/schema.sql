-- NeuroLens: Relational SQLite analytical database schema (10 core tables)

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS data_quality;
DROP TABLE IF EXISTS cognitive_assessments;
DROP TABLE IF EXISTS treatment;
DROP TABLE IF EXISTS lifestyle;
DROP TABLE IF EXISTS symptom_mappings;
DROP TABLE IF EXISTS symptoms;
DROP TABLE IF EXISTS conditions;
DROP TABLE IF EXISTS assessments;
DROP TABLE IF EXISTS patients;
DROP TABLE IF EXISTS cohorts;

CREATE TABLE cohorts (
    cohort_id TEXT PRIMARY KEY,
    source_dataset TEXT NOT NULL,
    provenance TEXT NOT NULL,
    license TEXT NOT NULL,
    has_longitudinal_visits INTEGER NOT NULL,
    has_clinical_diagnosis_records INTEGER NOT NULL,
    expected_row_count INTEGER NOT NULL
);

CREATE TABLE patients (
    record_id TEXT PRIMARY KEY,
    cohort_id TEXT NOT NULL,
    age INTEGER,
    age_bracket TEXT NOT NULL,
    gender TEXT,
    country TEXT,
    education TEXT,
    marital_status TEXT,
    income_level TEXT,
    employment_status TEXT,
    occupation TEXT,
    FOREIGN KEY (cohort_id) REFERENCES cohorts(cohort_id)
);

CREATE TABLE assessments (
    assessment_id TEXT PRIMARY KEY,
    record_id TEXT NOT NULL,
    cohort_id TEXT NOT NULL,
    assessment_date TEXT,
    assessment_date_source TEXT NOT NULL,
    diagnosis_evidence_type TEXT NOT NULL,
    data_completeness_score REAL NOT NULL,
    is_valid_record INTEGER NOT NULL,
    FOREIGN KEY (record_id) REFERENCES patients(record_id),
    FOREIGN KEY (cohort_id) REFERENCES cohorts(cohort_id)
);

CREATE TABLE conditions (
    condition_record_id TEXT PRIMARY KEY,
    record_id TEXT NOT NULL,
    cohort_id TEXT NOT NULL,
    condition_label TEXT NOT NULL,
    condition_source TEXT NOT NULL,
    is_clinical_diagnosis INTEGER NOT NULL,
    diagnosis_evidence_type TEXT NOT NULL,
    FOREIGN KEY (record_id) REFERENCES patients(record_id),
    FOREIGN KEY (cohort_id) REFERENCES cohorts(cohort_id)
);

CREATE TABLE symptom_mappings (
    mapping_id TEXT PRIMARY KEY,
    concept_id TEXT NOT NULL,
    standardized_symptom TEXT NOT NULL,
    hitop_rdoc_domain TEXT NOT NULL,
    source_dataset TEXT NOT NULL,
    source_column TEXT NOT NULL,
    source_instrument TEXT NOT NULL,
    original_scale TEXT NOT NULL,
    equivalence_tier TEXT NOT NULL,
    mapping_confidence TEXT NOT NULL,
    is_ambiguous_or_unmapped INTEGER NOT NULL,
    adhd_mapped TEXT,
    anxiety_mapped TEXT,
    depression_mapped TEXT,
    sleep_disorders_mapped TEXT,
    ocd_mapped TEXT,
    adrd_mci_mapped TEXT
);

CREATE TABLE symptoms (
    symptom_obs_id INTEGER PRIMARY KEY AUTOINCREMENT,
    record_id TEXT NOT NULL,
    cohort_id TEXT NOT NULL,
    concept_id TEXT NOT NULL,
    standardized_symptom TEXT NOT NULL,
    raw_column TEXT NOT NULL,
    raw_value REAL,
    raw_scale TEXT NOT NULL,
    normalized_value REAL,
    is_elevated_symptom INTEGER NOT NULL,
    FOREIGN KEY (record_id) REFERENCES patients(record_id),
    FOREIGN KEY (cohort_id) REFERENCES cohorts(cohort_id)
);

CREATE TABLE lifestyle (
    record_id TEXT PRIMARY KEY,
    cohort_id TEXT NOT NULL,
    sleep_hours_raw REAL,
    sleep_hours_harmonized REAL,
    sleep_category TEXT NOT NULL,
    sleep_impairment_norm REAL,
    stress_raw REAL,
    stress_norm REAL,
    screen_time_hours_day REAL,
    screen_time_category TEXT NOT NULL,
    social_media_hours_day REAL,
    exercise_per_week TEXT,
    exercise_sessions_per_week_est REAL,
    physical_activity_level_raw REAL,
    daily_steps INTEGER,
    caffeine_drinks_day INTEGER,
    alcohol_frequency TEXT,
    smoking TEXT,
    diet_quality TEXT,
    work_hours_per_week INTEGER,
    remote_work TEXT,
    bmi_category_clean TEXT,
    systolic_bp INTEGER,
    diastolic_bp INTEGER,
    heart_rate INTEGER,
    FOREIGN KEY (record_id) REFERENCES patients(record_id),
    FOREIGN KEY (cohort_id) REFERENCES cohorts(cohort_id)
);

CREATE TABLE treatment (
    record_id TEXT PRIMARY KEY,
    cohort_id TEXT NOT NULL,
    previously_diagnosed INTEGER,
    ever_sought_treatment INTEGER,
    on_therapy_now INTEGER,
    on_medication INTEGER,
    company_mental_health_support TEXT,
    discuss_mental_health TEXT,
    financial_stress INTEGER,
    has_mental_health_issue INTEGER,
    self_harm_thoughts INTEGER,
    suicidal_thoughts INTEGER,
    FOREIGN KEY (record_id) REFERENCES patients(record_id),
    FOREIGN KEY (cohort_id) REFERENCES cohorts(cohort_id)
);

CREATE TABLE cognitive_assessments (
    cog_assessment_id TEXT PRIMARY KEY,
    record_id TEXT NOT NULL,
    cohort_id TEXT NOT NULL,
    assessment_date TEXT,
    viscode TEXT,
    instrument TEXT,
    mmse_score REAL,
    cdr_global REAL,
    adas_cog_13 REAL,
    ecog_self REAL,
    ecog_informant REAL,
    dx_consensus TEXT,
    notes TEXT,
    FOREIGN KEY (record_id) REFERENCES patients(record_id),
    FOREIGN KEY (cohort_id) REFERENCES cohorts(cohort_id)
);

CREATE TABLE data_quality (
    quality_id TEXT PRIMARY KEY,
    record_id TEXT NOT NULL,
    cohort_id TEXT NOT NULL,
    data_completeness_score REAL NOT NULL,
    is_valid_record INTEGER NOT NULL,
    validation_issues TEXT,
    assessment_date_available INTEGER NOT NULL,
    comorbidity_evaluable INTEGER NOT NULL,
    comorbidity_count INTEGER,
    comorbidity_status TEXT NOT NULL,
    symptom_burden REAL,
    FOREIGN KEY (record_id) REFERENCES patients(record_id),
    FOREIGN KEY (cohort_id) REFERENCES cohorts(cohort_id)
);

CREATE INDEX idx_patients_cohort ON patients(cohort_id);
CREATE INDEX idx_patients_age_bracket ON patients(age_bracket);
CREATE INDEX idx_assessments_cohort ON assessments(cohort_id);
CREATE INDEX idx_conditions_record ON conditions(record_id);
CREATE INDEX idx_conditions_label ON conditions(condition_label);
CREATE INDEX idx_symptoms_record ON symptoms(record_id);
CREATE INDEX idx_symptoms_concept ON symptoms(concept_id);
CREATE INDEX idx_symptom_mappings_concept ON symptom_mappings(concept_id);
CREATE INDEX idx_lifestyle_cohort ON lifestyle(cohort_id);
CREATE INDEX idx_treatment_cohort ON treatment(cohort_id);
CREATE INDEX idx_data_quality_cohort ON data_quality(cohort_id);
