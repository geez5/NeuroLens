-- Topic 2: Comorbidity patterns
-- Audits formal multi-diagnosis evaluability (comorbidity_evaluable) alongside
-- multi-domain elevated symptom co-occurrence (symptom co-elevation, NOT clinical comorbidity).

WITH domain_elevation AS (
    SELECT
        p.record_id,
        p.cohort_id,
        c.condition_label,
        dq.comorbidity_evaluable,
        dq.comorbidity_count,
        dq.comorbidity_status,
        MAX(CASE WHEN s.concept_id IN ('SYM_DEPR_MOOD', 'SYM_ANHEDONIA', 'SYM_WORTHLESSNESS') AND s.is_elevated_symptom = 1 THEN 1 ELSE 0 END) AS has_elevated_depressive,
        MAX(CASE WHEN s.concept_id IN ('SYM_ANXIETY', 'SYM_PANIC') AND s.is_elevated_symptom = 1 THEN 1 ELSE 0 END) AS has_elevated_anxiety,
        MAX(CASE WHEN s.concept_id = 'SYM_SLEEP_DISTURBANCE' AND s.is_elevated_symptom = 1 THEN 1 ELSE 0 END) AS has_elevated_sleep,
        MAX(CASE WHEN s.concept_id = 'SYM_FATIGUE' AND s.is_elevated_symptom = 1 THEN 1 ELSE 0 END) AS has_elevated_fatigue,
        MAX(CASE WHEN s.concept_id = 'SYM_CONC_DIFF' AND s.is_elevated_symptom = 1 THEN 1 ELSE 0 END) AS has_elevated_cognitive,
        MAX(CASE WHEN s.concept_id IN ('SYM_OBSESSIONS', 'SYM_COMPULSIONS') AND s.is_elevated_symptom = 1 THEN 1 ELSE 0 END) AS has_elevated_oc_spectrum
    FROM patients p
    INNER JOIN conditions c
        ON p.record_id = c.record_id
    INNER JOIN data_quality dq
        ON p.record_id = dq.record_id
    LEFT JOIN symptoms s
        ON p.record_id = s.record_id
    GROUP BY
        p.record_id,
        p.cohort_id,
        c.condition_label,
        dq.comorbidity_evaluable,
        dq.comorbidity_count,
        dq.comorbidity_status
),
domain_summary AS (
    SELECT
        cohort_id,
        condition_label,
        comorbidity_evaluable,
        comorbidity_status,
        (has_elevated_depressive + has_elevated_anxiety + has_elevated_sleep + has_elevated_fatigue + has_elevated_cognitive + has_elevated_oc_spectrum) AS elevated_domain_count,
        CASE
            WHEN (has_elevated_depressive + has_elevated_anxiety + has_elevated_sleep + has_elevated_fatigue + has_elevated_cognitive + has_elevated_oc_spectrum) >= 4 THEN '4+ Elevated Domains'
            WHEN (has_elevated_depressive + has_elevated_anxiety + has_elevated_sleep + has_elevated_fatigue + has_elevated_cognitive + has_elevated_oc_spectrum) >= 2 THEN '2-3 Elevated Domains'
            WHEN (has_elevated_depressive + has_elevated_anxiety + has_elevated_sleep + has_elevated_fatigue + has_elevated_cognitive + has_elevated_oc_spectrum) = 1 THEN '1 Elevated Domain'
            ELSE '0 Elevated Domains'
        END AS symptom_co_elevation_tier
    FROM domain_elevation
),
grouped AS (
    SELECT
        cohort_id,
        condition_label,
        comorbidity_evaluable,
        comorbidity_status,
        symptom_co_elevation_tier,
        COUNT(*) AS record_count,
        ROUND(AVG(elevated_domain_count), 2) AS mean_elevated_domains
    FROM domain_summary
    GROUP BY
        cohort_id,
        condition_label,
        comorbidity_evaluable,
        comorbidity_status,
        symptom_co_elevation_tier
)
SELECT
    cohort_id,
    condition_label,
    comorbidity_evaluable,
    comorbidity_status,
    symptom_co_elevation_tier,
    record_count,
    mean_elevated_domains,
    SUM(record_count) OVER (PARTITION BY cohort_id, condition_label) AS condition_total_records,
    ROUND(record_count * 100.0 / SUM(record_count) OVER (PARTITION BY cohort_id, condition_label), 2) AS pct_within_condition,
    DENSE_RANK() OVER (PARTITION BY cohort_id, condition_label ORDER BY record_count DESC) AS tier_rank
FROM grouped
ORDER BY cohort_id, condition_label, tier_rank;
