"""Statistical assumption validation and hypothesis testing for NeuroLens."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats


def _bh_fdr(p_values: list[float]) -> list[float]:
    """Benjamini-Hochberg FDR adjusted q-values."""
    n = len(p_values)
    if n == 0:
        return []
    order = np.argsort(p_values)
    ranked = np.empty(n, dtype=float)
    prev = 1.0
    for rank_rev, idx in enumerate(order[::-1]):
        rank = n - rank_rev
        val = min(prev, p_values[idx] * n / rank)
        ranked[idx] = val
        prev = val
    return [round(float(x), 6) for x in ranked]


def run_statistical_suite(repo_root: Path) -> dict[str, Any]:
    """Validate distributional assumptions and run parametric/non-parametric tests."""
    db_path = repo_root / "data" / "processed" / "neurolens.db"
    summary_dir = repo_root / "outputs" / "summary_tables"
    meta_dir = repo_root / "data" / "metadata"
    summary_dir.mkdir(parents=True, exist_ok=True)
    meta_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        gmhl = pd.read_sql_query(
            """
            SELECT p.record_id, p.age, p.age_bracket, p.gender, p.country, p.income_level,
                   l.sleep_hours_harmonized, l.sleep_category, l.sleep_impairment_norm,
                   l.stress_norm, l.screen_time_hours_day, l.screen_time_category,
                   t.ever_sought_treatment, t.on_therapy_now, t.previously_diagnosed,
                   t.company_mental_health_support, c.diagnosis_evidence_type,
                   dq.symptom_burden
            FROM patients p
            JOIN lifestyle l ON p.record_id = l.record_id
            JOIN treatment t ON p.record_id = t.record_id
            JOIN conditions c ON p.record_id = c.record_id
            JOIN data_quality dq ON p.record_id = dq.record_id
            WHERE p.cohort_id = 'GMHL_SYNTH_10K'
            """,
            conn,
        )
        shl = pd.read_sql_query(
            """
            SELECT p.record_id, p.age, p.age_bracket, p.gender,
                   l.sleep_hours_harmonized, l.sleep_category, l.sleep_impairment_norm,
                   l.stress_norm, l.bmi_category_clean, l.systolic_bp, l.heart_rate, l.daily_steps,
                   c.condition_label
            FROM patients p
            JOIN lifestyle l ON p.record_id = l.record_id
            JOIN conditions c ON p.record_id = c.record_id
            WHERE p.cohort_id = 'SHL_OCC_374'
            """,
            conn,
        )
    finally:
        conn.close()

    # 1. Assumption Checks: Normality (D'Agostino-Pearson / Shapiro) & Levene Homogeneity of Variance
    assumptions = []
    for cohort_name, df_c, col in [
        ("GMHL_SYNTH_10K", gmhl, "symptom_burden"),
        ("GMHL_SYNTH_10K", gmhl, "sleep_hours_harmonized"),
        ("GMHL_SYNTH_10K", gmhl, "stress_norm"),
        ("SHL_OCC_374", shl, "sleep_hours_harmonized"),
        ("SHL_OCC_374", shl, "sleep_impairment_norm"),
        ("SHL_OCC_374", shl, "stress_norm"),
    ]:
        s = df_c[col].dropna()
        stat_n, p_n = stats.shapiro(s.sample(min(5000, len(s)), random_state=42)) if len(s) <= 5000 else stats.normaltest(s)
        test_nm = "Shapiro-Wilk" if len(s) <= 5000 else "D'Agostino-Pearson"
        assumptions.append({
            "cohort": cohort_name,
            "variable": col,
            "n": int(len(s)),
            "skewness": round(float(stats.skew(s)), 3),
            "kurtosis": round(float(stats.kurtosis(s)), 3),
            "normality_test": test_nm,
            "normality_stat": round(float(stat_n), 4),
            "normality_p": float(p_n),
            "normal_at_alpha_0_05": bool(p_n >= 0.05),
        })

    # Levene variance checks across groups
    shl_groups_sleep = [g["sleep_hours_harmonized"].dropna().values for _, g in shl.groupby("condition_label")]
    lev_stat, lev_p = stats.levene(*shl_groups_sleep)
    assumptions.append({
        "cohort": "SHL_OCC_374",
        "variable": "sleep_hours_harmonized ~ condition_label",
        "n": int(len(shl)),
        "skewness": None,
        "kurtosis": None,
        "normality_test": "Levene Variance Test",
        "normality_stat": round(float(lev_stat), 4),
        "normality_p": float(lev_p),
        "normal_at_alpha_0_05": bool(lev_p >= 0.05),
    })

    # 2. Hypothesis Tests (Non-parametric Kruskal-Wallis / Spearman / Chi-Square)
    tests_rows = []

    # SHL tests across Sleep Disorder
    for outcome in ["sleep_hours_harmonized", "sleep_impairment_norm", "stress_norm", "systolic_bp", "heart_rate"]:
        groups = [g[outcome].dropna().values for _, g in shl.groupby("condition_label")]
        h_stat, p_val = stats.kruskal(*groups)
        k = len(groups)
        n_tot = sum(len(g) for g in groups)
        eps_sq = max(0.0, (h_stat - k + 1) / (n_tot - k))
        tests_rows.append({
            "cohort": "SHL_OCC_374",
            "hypothesis": f"{outcome} differs across Sleep Disorder groups",
            "test_type": "Kruskal-Wallis H",
            "n": int(n_tot),
            "statistic": round(float(h_stat), 4),
            "p_value": float(p_val),
            "effect_size_name": "epsilon_squared",
            "effect_size": round(float(eps_sq), 4),
        })

    # SHL age_bracket test
    shl_age_groups = [g["sleep_hours_harmonized"].dropna().values for _, g in shl.groupby("age_bracket")]
    h_age, p_age_shl = stats.kruskal(*shl_age_groups)
    tests_rows.append({
        "cohort": "SHL_OCC_374",
        "hypothesis": "sleep_hours_harmonized differs across age_bracket",
        "test_type": "Kruskal-Wallis H",
        "n": int(len(shl)),
        "statistic": round(float(h_age), 4),
        "p_value": float(p_age_shl),
        "effect_size_name": "epsilon_squared",
        "effect_size": round(float(max(0.0, (h_age - len(shl_age_groups) + 1) / (len(shl) - len(shl_age_groups)))), 4),
    })

    # SHL Spearman correlation: sleep_hours vs stress_norm
    rho_sl, p_rho_sl = stats.spearmanr(shl["sleep_hours_harmonized"], shl["stress_norm"])
    tests_rows.append({
        "cohort": "SHL_OCC_374",
        "hypothesis": "sleep_hours_harmonized correlates with stress_norm",
        "test_type": "Spearman rho",
        "n": int(len(shl)),
        "statistic": round(float(rho_sl), 4),
        "p_value": float(p_rho_sl),
        "effect_size_name": "spearman_rho",
        "effect_size": round(float(rho_sl), 4),
    })

    # GMHL tests (confirming synthetic independence structure empirically)
    for factor in ["sleep_category", "screen_time_category", "diagnosis_evidence_type"]:
        groups = [g["symptom_burden"].dropna().values for _, g in gmhl.groupby(factor)]
        h_g, p_g = stats.kruskal(*groups)
        eps_g = max(0.0, (h_g - len(groups) + 1) / (len(gmhl) - len(groups)))
        tests_rows.append({
            "cohort": "GMHL_SYNTH_10K",
            "hypothesis": f"symptom_burden differs across {factor}",
            "test_type": "Kruskal-Wallis H",
            "n": int(len(gmhl)),
            "statistic": round(float(h_g), 4),
            "p_value": float(p_g),
            "effect_size_name": "epsilon_squared",
            "effect_size": round(float(eps_g), 6),
        })

    for cat_factor in ["age_bracket", "country", "income_level", "company_mental_health_support"]:
        ct = pd.crosstab(gmhl[cat_factor], gmhl["ever_sought_treatment"])
        chi2, p_c, _, _ = stats.chi2_contingency(ct)
        cramers_v = np.sqrt(chi2 / (len(gmhl) * (min(ct.shape) - 1)))
        tests_rows.append({
            "cohort": "GMHL_SYNTH_10K",
            "hypothesis": f"ever_sought_treatment differs across {cat_factor}",
            "test_type": "Chi-Square",
            "n": int(len(gmhl)),
            "statistic": round(float(chi2), 4),
            "p_value": float(p_c),
            "effect_size_name": "cramers_v",
            "effect_size": round(float(cramers_v), 4),
        })

    tests_df = pd.DataFrame(tests_rows)
    tests_df["fdr_q_value"] = _bh_fdr(tests_df["p_value"].tolist())
    tests_df["significant_fdr_0_05"] = tests_df["fdr_q_value"] < 0.05
    tests_df["p_value"] = tests_df["p_value"].apply(lambda x: float(f"{x:.6g}"))

    assump_df = pd.DataFrame(assumptions)
    tests_df.to_csv(summary_dir / "statistical_tests_summary.csv", index=False)
    assump_df.to_csv(summary_dir / "statistical_assumptions_checks.csv", index=False)

    payload = {
        "assumptions": assumptions,
        "tests_count": len(tests_df),
        "significant_fdr_count": int(tests_df["significant_fdr_0_05"].sum()),
    }
    (meta_dir / "statistical_assumptions_report.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return {"assumptions": assump_df, "tests": tests_df}


if __name__ == "__main__":
    res = run_statistical_suite(Path("."))
    print("=== ASSUMPTIONS ===")
    print(res["assumptions"].to_string(index=False))
    print("\n=== STATISTICAL TESTS ===")
    print(res["tests"].to_string(index=False))
