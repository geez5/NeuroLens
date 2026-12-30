-- Topic 1: Cross-condition symptom overlap
-- Uses CTE, JOIN, GROUP BY, CASE WHEN, DENSE_RANK(), and window functions.

WITH symptom_condition_stats AS (
    SELECT
        co.cohort_id,
        c.condition_label,
        s.concept_id,
        s.standardized_symptom,
        COALESCE(sm.equivalence_tier, 'unclassified') AS equivalence_tier,
        COUNT(*) AS observation_count,
        ROUND(AVG(s.normalized_value), 4) AS mean_normalized_severity,
        ROUND(AVG(s.is_elevated_symptom) * 100.0, 2) AS elevated_pct,
        MAX(sm.adhd_mapped) AS adhd_conceptual_link,
        MAX(sm.anxiety_mapped) AS anxiety_conceptual_link,
        MAX(sm.depression_mapped) AS depression_conceptual_link,
        MAX(sm.sleep_disorders_mapped) AS sleep_disorder_conceptual_link
    FROM symptoms s
    INNER JOIN conditions c
        ON s.record_id = c.record_id
    INNER JOIN cohorts co
        ON s.cohort_id = co.cohort_id
    LEFT JOIN symptom_mappings sm
        ON s.concept_id = sm.concept_id
        AND co.source_dataset = sm.source_dataset
    WHERE s.normalized_value IS NOT NULL
    GROUP BY
        co.cohort_id,
        c.condition_label,
        s.concept_id,
        s.standardized_symptom,
        COALESCE(sm.equivalence_tier, 'unclassified')
)
SELECT
    cohort_id,
    condition_label,
    concept_id,
    standardized_symptom,
    equivalence_tier,
    observation_count,
    mean_normalized_severity,
    elevated_pct,
    CASE
        WHEN elevated_pct >= 50.0 THEN 'High Overlap (>=50% elevated)'
        WHEN elevated_pct >= 25.0 THEN 'Moderate Overlap (25-49%)'
        ELSE 'Lower Overlap (<25%)'
    END AS overlap_intensity_band,
    adhd_conceptual_link,
    anxiety_conceptual_link,
    depression_conceptual_link,
    sleep_disorder_conceptual_link,
    ROUND(AVG(elevated_pct) OVER (PARTITION BY cohort_id, condition_label), 2) AS condition_mean_elevated_pct,
    DENSE_RANK() OVER (
        PARTITION BY cohort_id, condition_label
        ORDER BY elevated_pct DESC, mean_normalized_severity DESC
    ) AS symptom_rank_within_condition
FROM symptom_condition_stats
ORDER BY cohort_id, condition_label, symptom_rank_within_condition;
