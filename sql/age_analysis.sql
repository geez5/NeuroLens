-- Topic 3: Age-group comparisons
-- Uses CTE, JOIN, GROUP BY, CASE WHEN, DENSE_RANK(), and window functions.

WITH age_metrics AS (
    SELECT
        co.cohort_id,
        co.source_dataset,
        p.age_bracket,
        CASE
            WHEN p.age_bracket IN ('18-24', '25-34') THEN 'Young Adult (18-34)'
            WHEN p.age_bracket IN ('35-44', '45-54') THEN 'Midlife (35-54)'
            ELSE 'Older Adult (55+)'
        END AS life_stage,
        COUNT(*) AS n_records,
        ROUND(AVG(l.sleep_hours_harmonized), 3) AS mean_sleep_hours,
        ROUND(AVG(l.sleep_impairment_norm), 4) AS mean_sleep_impairment_norm,
        ROUND(AVG(l.stress_norm), 4) AS mean_stress_norm,
        ROUND(AVG(dq.symptom_burden), 2) AS mean_symptom_burden_0_100,
        ROUND(AVG(t.has_mental_health_issue) * 100.0, 2) AS issue_or_disorder_flag_pct
    FROM patients p
    INNER JOIN cohorts co
        ON p.cohort_id = co.cohort_id
    INNER JOIN lifestyle l
        ON p.record_id = l.record_id
    INNER JOIN data_quality dq
        ON p.record_id = dq.record_id
    INNER JOIN treatment t
        ON p.record_id = t.record_id
    GROUP BY
        co.cohort_id,
        co.source_dataset,
        p.age_bracket,
        life_stage
)
SELECT
    cohort_id,
    source_dataset,
    age_bracket,
    life_stage,
    n_records,
    mean_sleep_hours,
    mean_sleep_impairment_norm,
    mean_stress_norm,
    mean_symptom_burden_0_100,
    issue_or_disorder_flag_pct,
    ROUND(mean_stress_norm - AVG(mean_stress_norm) OVER (PARTITION BY cohort_id), 4) AS stress_diff_vs_cohort_mean,
    DENSE_RANK() OVER (PARTITION BY cohort_id ORDER BY mean_stress_norm DESC) AS stress_rank_in_cohort,
    DENSE_RANK() OVER (PARTITION BY cohort_id ORDER BY mean_sleep_hours ASC) AS shortest_sleep_rank_in_cohort
FROM age_metrics
ORDER BY cohort_id, age_bracket;
