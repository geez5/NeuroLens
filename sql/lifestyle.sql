-- Topic 4: Lifestyle associations
-- Uses CTE, JOIN, GROUP BY, CASE WHEN, DENSE_RANK(), and window functions.

WITH lifestyle_groups AS (
    SELECT
        l.cohort_id,
        l.sleep_category,
        l.screen_time_category,
        CASE
            WHEN l.cohort_id = 'GMHL_SYNTH_10K' THEN COALESCE(l.exercise_per_week, 'Missing')
            ELSE COALESCE(l.bmi_category_clean, 'Missing')
        END AS secondary_lifestyle_factor,
        COUNT(*) AS n_records,
        ROUND(AVG(l.sleep_hours_harmonized), 3) AS mean_sleep_hours,
        ROUND(AVG(l.sleep_impairment_norm), 4) AS mean_sleep_impairment_norm,
        ROUND(AVG(l.stress_norm), 4) AS mean_stress_norm,
        ROUND(AVG(dq.symptom_burden), 2) AS mean_symptom_burden_0_100,
        ROUND(AVG(CASE WHEN c.condition_label != 'No Reported Condition' THEN 1.0 ELSE 0.0 END) * 100.0, 2) AS reported_condition_pct
    FROM lifestyle l
    INNER JOIN patients p
        ON l.record_id = p.record_id
    INNER JOIN conditions c
        ON l.record_id = c.record_id
    INNER JOIN data_quality dq
        ON l.record_id = dq.record_id
    GROUP BY
        l.cohort_id,
        l.sleep_category,
        l.screen_time_category,
        secondary_lifestyle_factor
)
SELECT
    cohort_id,
    sleep_category,
    screen_time_category,
    secondary_lifestyle_factor,
    n_records,
    mean_sleep_hours,
    mean_sleep_impairment_norm,
    mean_stress_norm,
    mean_symptom_burden_0_100,
    reported_condition_pct,
    ROUND(n_records * 100.0 / SUM(n_records) OVER (PARTITION BY cohort_id), 2) AS share_of_cohort_pct,
    DENSE_RANK() OVER (
        PARTITION BY cohort_id
        ORDER BY COALESCE(mean_symptom_burden_0_100, mean_stress_norm * 100.0) DESC
    ) AS burden_rank_in_cohort
FROM lifestyle_groups
WHERE n_records >= 5
ORDER BY cohort_id, burden_rank_in_cohort;
