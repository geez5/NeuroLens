-- Topic 8: Population representation
-- Quantifies demographic representation and potential sampling skew across cohorts.
-- Uses CTE, JOIN, GROUP BY, CASE WHEN, DENSE_RANK(), and window functions.

WITH demo_counts AS (
    SELECT
        co.cohort_id,
        co.source_dataset,
        p.age_bracket,
        COALESCE(p.gender, 'Missing') AS gender,
        COALESCE(p.country, 'Not Collected') AS country,
        COALESCE(p.income_level, 'Not Collected') AS income_level,
        COUNT(*) AS group_n
    FROM patients p
    INNER JOIN cohorts co
        ON p.cohort_id = co.cohort_id
    GROUP BY
        co.cohort_id,
        co.source_dataset,
        p.age_bracket,
        COALESCE(p.gender, 'Missing'),
        COALESCE(p.country, 'Not Collected'),
        COALESCE(p.income_level, 'Not Collected')
),
cohort_shares AS (
    SELECT
        cohort_id,
        source_dataset,
        age_bracket,
        gender,
        country,
        income_level,
        group_n,
        SUM(group_n) OVER (PARTITION BY cohort_id) AS cohort_total_n,
        ROUND(group_n * 100.0 / SUM(group_n) OVER (PARTITION BY cohort_id), 2) AS cohort_share_pct,
        ROUND(group_n * 100.0 / SUM(group_n) OVER (), 2) AS pooled_share_pct
    FROM demo_counts
)
SELECT
    cohort_id,
    source_dataset,
    country,
    income_level,
    age_bracket,
    gender,
    group_n,
    cohort_total_n,
    cohort_share_pct,
    pooled_share_pct,
    CASE
        WHEN cohort_share_pct >= 5.0 THEN 'Well-Represented (>=5%)'
        WHEN cohort_share_pct >= 1.0 THEN 'Moderate Subgroup (1-4.9%)'
        ELSE 'Underrepresented (<1%)'
    END AS representation_tier,
    DENSE_RANK() OVER (PARTITION BY cohort_id ORDER BY group_n DESC) AS subgroup_rank_in_cohort
FROM cohort_shares
ORDER BY cohort_id, subgroup_rank_in_cohort, country, age_bracket, gender;
