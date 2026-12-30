-- Topic 7: Longitudinal assessment gaps
-- Evaluates cross-sectional vs. longitudinal visit coverage and pending ADNI cognitive assessments.
-- Uses CTE, LEFT JOIN, GROUP BY, CASE WHEN, DENSE_RANK(), and window functions.

WITH cohort_longitudinal_audit AS (
    SELECT
        co.cohort_id,
        co.source_dataset,
        co.expected_row_count,
        co.has_longitudinal_visits,
        co.has_clinical_diagnosis_records,
        COUNT(DISTINCT a.record_id) AS ingested_records,
        COUNT(DISTINCT CASE WHEN a.assessment_date IS NOT NULL THEN a.assessment_id END) AS dated_assessments,
        COUNT(DISTINCT ca.cog_assessment_id) AS clinical_cognitive_assessments,
        ROUND(AVG(dq.data_completeness_score), 4) AS mean_core_completeness
    FROM cohorts co
    LEFT JOIN assessments a
        ON co.cohort_id = a.cohort_id
    LEFT JOIN cognitive_assessments ca
        ON a.record_id = ca.record_id
    LEFT JOIN data_quality dq
        ON a.record_id = dq.record_id
    GROUP BY
        co.cohort_id,
        co.source_dataset,
        co.expected_row_count,
        co.has_longitudinal_visits,
        co.has_clinical_diagnosis_records
)
SELECT
    cohort_id,
    source_dataset,
    ingested_records,
    has_longitudinal_visits,
    has_clinical_diagnosis_records,
    dated_assessments,
    clinical_cognitive_assessments,
    CASE
        WHEN ingested_records = 0 AND has_longitudinal_visits = 1 THEN 'Pending DUA Ingestion (ADNI Longitudinal Gap)'
        WHEN dated_assessments = 0 THEN 'Cross-Sectional Only (No Visit Dates)'
        ELSE 'Longitudinal Ready'
    END AS longitudinal_readiness_status,
    ROUND(dated_assessments * 100.0 / NULLIF(ingested_records, 0), 2) AS dated_coverage_pct,
    SUM(ingested_records) OVER () AS total_ingested_across_cohorts,
    DENSE_RANK() OVER (ORDER BY has_longitudinal_visits DESC, dated_assessments DESC, ingested_records DESC) AS longitudinal_priority_rank
FROM cohort_longitudinal_audit
ORDER BY longitudinal_priority_rank;
