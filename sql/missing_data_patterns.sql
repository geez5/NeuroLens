-- Topic 6: Missing-data patterns
-- Audits structural non-collection vs. item missingness across domains.
-- Uses CTE, JOIN, GROUP BY, CASE WHEN, DENSE_RANK(), and window functions.

WITH domain_missingness AS (
    SELECT
        co.cohort_id,
        co.source_dataset,
        COUNT(*) AS total_records,
        SUM(CASE WHEN p.country IS NULL THEN 1 ELSE 0 END) AS missing_country,
        SUM(CASE WHEN p.income_level IS NULL THEN 1 ELSE 0 END) AS missing_income_level,
        SUM(CASE WHEN p.occupation IS NULL THEN 1 ELSE 0 END) AS missing_occupation,
        SUM(CASE WHEN a.assessment_date IS NULL THEN 1 ELSE 0 END) AS missing_assessment_date,
        SUM(CASE WHEN l.screen_time_hours_day IS NULL THEN 1 ELSE 0 END) AS missing_screen_time,
        SUM(CASE WHEN t.ever_sought_treatment IS NULL THEN 1 ELSE 0 END) AS missing_treatment_history,
        SUM(CASE WHEN dq.symptom_burden IS NULL THEN 1 ELSE 0 END) AS missing_symptom_burden,
        SUM(CASE WHEN dq.comorbidity_count IS NULL THEN 1 ELSE 0 END) AS missing_comorbidity_count,
        ROUND(AVG(dq.data_completeness_score) * 100.0, 2) AS mean_core_completeness_pct
    FROM patients p
    INNER JOIN cohorts co
        ON p.cohort_id = co.cohort_id
    INNER JOIN assessments a
        ON p.record_id = a.record_id
    INNER JOIN lifestyle l
        ON p.record_id = l.record_id
    INNER JOIN treatment t
        ON p.record_id = t.record_id
    INNER JOIN data_quality dq
        ON p.record_id = dq.record_id
    GROUP BY co.cohort_id, co.source_dataset
),
unpivoted AS (
    SELECT cohort_id, source_dataset, total_records, mean_core_completeness_pct, 'country' AS field_name, missing_country AS missing_count FROM domain_missingness
    UNION ALL
    SELECT cohort_id, source_dataset, total_records, mean_core_completeness_pct, 'income_level', missing_income_level FROM domain_missingness
    UNION ALL
    SELECT cohort_id, source_dataset, total_records, mean_core_completeness_pct, 'occupation', missing_occupation FROM domain_missingness
    UNION ALL
    SELECT cohort_id, source_dataset, total_records, mean_core_completeness_pct, 'assessment_date', missing_assessment_date FROM domain_missingness
    UNION ALL
    SELECT cohort_id, source_dataset, total_records, mean_core_completeness_pct, 'screen_time_hours_day', missing_screen_time FROM domain_missingness
    UNION ALL
    SELECT cohort_id, source_dataset, total_records, mean_core_completeness_pct, 'ever_sought_treatment', missing_treatment_history FROM domain_missingness
    UNION ALL
    SELECT cohort_id, source_dataset, total_records, mean_core_completeness_pct, 'symptom_burden', missing_symptom_burden FROM domain_missingness
    UNION ALL
    SELECT cohort_id, source_dataset, total_records, mean_core_completeness_pct, 'comorbidity_count', missing_comorbidity_count FROM domain_missingness
)
SELECT
    cohort_id,
    source_dataset,
    field_name,
    total_records,
    missing_count,
    ROUND(missing_count * 100.0 / total_records, 2) AS missing_pct,
    CASE
        WHEN missing_count = total_records THEN 'Structural Non-Collection (100%)'
        WHEN missing_count > 0 THEN 'Partial Item Missingness'
        ELSE 'Complete (0%)'
    END AS missingness_mechanism,
    mean_core_completeness_pct,
    SUM(missing_count) OVER (PARTITION BY field_name) AS total_missing_across_all_cohorts,
    DENSE_RANK() OVER (PARTITION BY cohort_id ORDER BY missing_count DESC, field_name ASC) AS missingness_rank_in_cohort
FROM unpivoted
ORDER BY cohort_id, missingness_rank_in_cohort, field_name;
