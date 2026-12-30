-- Topic 5: Treatment accessibility
-- Uses CTE, JOIN, GROUP BY, CASE WHEN, DENSE_RANK(), and window functions.

WITH care_metrics AS (
    SELECT
        p.cohort_id,
        COALESCE(p.country, 'Not Collected') AS country,
        COALESCE(p.income_level, 'Not Collected') AS income_level,
        COALESCE(t.company_mental_health_support, 'Not Collected') AS workplace_support,
        COUNT(*) AS total_respondents,
        SUM(CASE WHEN t.has_mental_health_issue = 1 THEN 1 ELSE 0 END) AS issue_flagged_count,
        SUM(CASE WHEN t.has_mental_health_issue = 1 AND COALESCE(t.ever_sought_treatment, 0) = 0 THEN 1 ELSE 0 END) AS untreated_among_flagged,
        SUM(CASE WHEN COALESCE(t.previously_diagnosed, 0) = 1 THEN 1 ELSE 0 END) AS prior_diagnosed_count,
        SUM(CASE WHEN COALESCE(t.on_therapy_now, 0) = 1 OR COALESCE(t.on_medication, 0) = 1 THEN 1 ELSE 0 END) AS active_care_count,
        SUM(CASE WHEN (COALESCE(t.self_harm_thoughts, 0) = 1 OR COALESCE(t.suicidal_thoughts, 0) = 1) AND COALESCE(t.ever_sought_treatment, 0) = 0 THEN 1 ELSE 0 END) AS untreated_high_risk_count
    FROM treatment t
    INNER JOIN patients p
        ON t.record_id = p.record_id
    INNER JOIN cohorts co
        ON t.cohort_id = co.cohort_id
    WHERE t.ever_sought_treatment IS NOT NULL
    GROUP BY
        p.cohort_id,
        COALESCE(p.country, 'Not Collected'),
        COALESCE(p.income_level, 'Not Collected'),
        COALESCE(t.company_mental_health_support, 'Not Collected')
),
rates AS (
    SELECT
        cohort_id,
        country,
        income_level,
        workplace_support,
        total_respondents,
        issue_flagged_count,
        untreated_among_flagged,
        prior_diagnosed_count,
        active_care_count,
        untreated_high_risk_count,
        ROUND(untreated_among_flagged * 100.0 / NULLIF(issue_flagged_count, 0), 2) AS treatment_gap_pct,
        ROUND(active_care_count * 100.0 / NULLIF(total_respondents, 0), 2) AS active_care_pct,
        CASE
            WHEN untreated_among_flagged * 100.0 / NULLIF(issue_flagged_count, 0) >= 65.0 THEN 'Critical Gap (>=65%)'
            WHEN untreated_among_flagged * 100.0 / NULLIF(issue_flagged_count, 0) >= 50.0 THEN 'Elevated Gap (50-64%)'
            ELSE 'Moderate Gap (<50%)'
        END AS access_gap_tier
    FROM care_metrics
)
SELECT
    cohort_id,
    country,
    income_level,
    workplace_support,
    total_respondents,
    issue_flagged_count,
    untreated_among_flagged,
    treatment_gap_pct,
    active_care_pct,
    untreated_high_risk_count,
    access_gap_tier,
    ROUND(AVG(treatment_gap_pct) OVER (PARTITION BY country), 2) AS country_mean_gap_pct,
    DENSE_RANK() OVER (ORDER BY treatment_gap_pct DESC, untreated_high_risk_count DESC) AS gap_severity_rank
FROM rates
ORDER BY gap_severity_rank, country, income_level;
