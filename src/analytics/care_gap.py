"""Treatment accessibility, barrier proxy, and demographic fairness analytics for NeuroLens."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats


def _wilson_ci(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Return 95% Wilson score interval (percentages 0-100)."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    denom = 1.0 + z * z / n
    center = (p + z * z / (2.0 * n)) / denom
    half = (z * np.sqrt((p * (1.0 - p) + z * z / (4.0 * n)) / n)) / denom
    return (round(max(0.0, (center - half) * 100.0), 2), round(min(100.0, (center + half) * 100.0), 2))


def run_care_gap_and_fairness_analysis(
    db_path: Path,
    outputs_dir: Path,
    metadata_dir: Path,
) -> dict[str, Any]:
    """Execute all 7 Step-14 care-gap and fairness analyses against neurolens.db."""
    summary_dir = outputs_dir / "summary_tables"
    charts_dir = outputs_dir / "charts"
    summary_dir.mkdir(parents=True, exist_ok=True)
    charts_dir.mkdir(parents=True, exist_ok=True)
    metadata_dir.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(db_path)
    try:
        df = pd.read_sql_query(
            """
            SELECT
                p.record_id,
                p.cohort_id,
                co.source_dataset,
                p.age,
                p.age_bracket,
                p.gender,
                p.country,
                p.education,
                p.marital_status,
                p.income_level,
                p.employment_status,
                p.occupation,
                c.condition_label,
                c.diagnosis_evidence_type,
                t.previously_diagnosed,
                t.ever_sought_treatment,
                t.on_therapy_now,
                t.on_medication,
                t.company_mental_health_support,
                t.discuss_mental_health,
                t.financial_stress,
                t.has_mental_health_issue,
                t.self_harm_thoughts,
                t.suicidal_thoughts,
                dq.data_completeness_score,
                dq.symptom_burden,
                l.sleep_category,
                l.screen_time_category
            FROM patients p
            INNER JOIN cohorts co ON p.cohort_id = co.cohort_id
            INNER JOIN conditions c ON p.record_id = c.record_id
            INNER JOIN treatment t ON p.record_id = t.record_id
            INNER JOIN data_quality dq ON p.record_id = dq.record_id
            INNER JOIN lifestyle l ON p.record_id = l.record_id
            """,
            conn,
        )
    finally:
        conn.close()

    gmhl = df[df["cohort_id"] == "GMHL_SYNTH_10K"].copy()
    shl = df[df["cohort_id"] == "SHL_OCC_374"].copy()

    gmhl["any_active_care"] = ((gmhl["on_therapy_now"] == 1) | (gmhl["on_medication"] == 1)).astype(int)
    gmhl["untreated_flag"] = (gmhl["ever_sought_treatment"] == 0).astype(int)

    # 1. Treatment access by condition (+ high-risk safety subsets)
    cond_rows = []
    for label, grp in gmhl.groupby("condition_label", sort=True):
        n = len(grp)
        sought = int(grp["ever_sought_treatment"].sum())
        active = int(grp["any_active_care"].sum())
        therapy = int(grp["on_therapy_now"].sum())
        meds = int(grp["on_medication"].sum())
        ci_lo, ci_hi = _wilson_ci(sought, n)
        cond_rows.append({
            "cohort_id": "GMHL_SYNTH_10K",
            "group_name": label,
            "n": n,
            "sought_treatment_n": sought,
            "sought_treatment_pct": round(sought / n * 100.0, 2),
            "sought_ci95_low": ci_lo,
            "sought_ci95_high": ci_hi,
            "active_care_pct": round(active / n * 100.0, 2),
            "on_therapy_pct": round(therapy / n * 100.0, 2),
            "on_medication_pct": round(meds / n * 100.0, 2),
            "treatment_gap_pct": round((n - sought) / n * 100.0, 2),
        })

    for risk_col, label in [
        ("self_harm_thoughts", "High-Risk Subset: Self-Harm Thoughts"),
        ("suicidal_thoughts", "High-Risk Subset: Suicidal Thoughts"),
    ]:
        grp = gmhl[gmhl[risk_col] == 1]
        n = len(grp)
        sought = int(grp["ever_sought_treatment"].sum())
        active = int(grp["any_active_care"].sum())
        ci_lo, ci_hi = _wilson_ci(sought, n)
        cond_rows.append({
            "cohort_id": "GMHL_SYNTH_10K",
            "group_name": label,
            "n": n,
            "sought_treatment_n": sought,
            "sought_treatment_pct": round(sought / n * 100.0, 2),
            "sought_ci95_low": ci_lo,
            "sought_ci95_high": ci_hi,
            "active_care_pct": round(active / n * 100.0, 2),
            "on_therapy_pct": round(float(grp["on_therapy_now"].mean() * 100.0), 2),
            "on_medication_pct": round(float(grp["on_medication"].mean() * 100.0), 2),
            "treatment_gap_pct": round((n - sought) / n * 100.0, 2),
        })

    for label, grp in shl.groupby("condition_label", sort=True):
        cond_rows.append({
            "cohort_id": "SHL_OCC_374",
            "group_name": f"{label} (Treatment Not Collected)",
            "n": len(grp),
            "sought_treatment_n": None,
            "sought_treatment_pct": None,
            "sought_ci95_low": None,
            "sought_ci95_high": None,
            "active_care_pct": None,
            "on_therapy_pct": None,
            "on_medication_pct": None,
            "treatment_gap_pct": None,
        })

    cond_access_df = pd.DataFrame(cond_rows)
    cond_access_df.to_csv(summary_dir / "care_gap_by_condition.csv", index=False)

    # 2. Treatment rates across age groups (GMHL)
    age_order = ["18-24", "25-34", "35-44", "45-54", "55-64", "65+"]
    age_rows = []
    for bracket in age_order:
        grp = gmhl[gmhl["age_bracket"] == bracket]
        n = len(grp)
        sought = int(grp["ever_sought_treatment"].sum())
        flagged = grp[grp["has_mental_health_issue"] == 1]
        untreated_flagged = int((flagged["ever_sought_treatment"] == 0).sum())
        ci_lo, ci_hi = _wilson_ci(sought, n)
        age_rows.append({
            "age_bracket": bracket,
            "n": n,
            "cohort_share_pct": round(n / len(gmhl) * 100.0, 2),
            "previously_diagnosed_pct": round(float(grp["previously_diagnosed"].mean() * 100.0), 2),
            "sought_treatment_pct": round(sought / n * 100.0, 2),
            "sought_ci95_low": ci_lo,
            "sought_ci95_high": ci_hi,
            "active_care_pct": round(float(grp["any_active_care"].mean() * 100.0), 2),
            "untreated_among_flagged_pct": round(untreated_flagged / len(flagged) * 100.0, 2),
        })
    age_access_df = pd.DataFrame(age_rows)
    age_access_df.to_csv(summary_dir / "care_gap_by_age.csv", index=False)

    age_ct = pd.crosstab(gmhl["age_bracket"], gmhl["ever_sought_treatment"])
    chi2_age, p_age, _, _ = stats.chi2_contingency(age_ct)

    # 3. Reported barrier proxies (financial stress, income, workplace support, discuss stigma, country)
    gmhl["financial_stress_tier"] = pd.cut(
        gmhl["financial_stress"],
        bins=[0, 3, 6, 10],
        labels=["Low (1-3)", "Moderate (4-6)", "High (7-10)"],
    )
    barrier_rows = []
    for factor_col in ["income_level", "financial_stress_tier", "company_mental_health_support", "discuss_mental_health", "country", "gender"]:
        for val, grp in gmhl.groupby(factor_col, observed=False):
            n = len(grp)
            sought = int(grp["ever_sought_treatment"].sum())
            flagged = grp[grp["has_mental_health_issue"] == 1]
            untreated_flagged = int((flagged["ever_sought_treatment"] == 0).sum())
            ci_lo, ci_hi = _wilson_ci(sought, n)
            barrier_rows.append({
                "barrier_dimension": factor_col,
                "subgroup": str(val),
                "n": n,
                "sought_treatment_pct": round(sought / n * 100.0, 2),
                "sought_ci95_low": ci_lo,
                "sought_ci95_high": ci_hi,
                "active_care_pct": round(float(grp["any_active_care"].mean() * 100.0), 2),
                "untreated_among_flagged_pct": round(untreated_flagged / len(flagged) * 100.0, 2) if len(flagged) else None,
                "mean_symptom_burden": round(float(grp["symptom_burden"].mean()), 2),
            })
    barriers_df = pd.DataFrame(barrier_rows)
    barriers_df.to_csv(summary_dir / "care_gap_barriers.csv", index=False)

    # 4 & 6. Demographic representation & underrepresented populations (<5% or n<50 or absent)
    rep_rows = []
    demo_specs = [
        ("GMHL_SYNTH_10K", gmhl, ["age_bracket", "gender", "country", "income_level", "education", "employment_status"]),
        ("SHL_OCC_374", shl, ["age_bracket", "gender", "occupation"]),
    ]
    for cid, sub_df, cols in demo_specs:
        total_n = len(sub_df)
        for col in cols:
            vc = sub_df[col].fillna("Missing").value_counts()
            for val, cnt in vc.items():
                pct = round(cnt / total_n * 100.0, 2)
                rep_rows.append({
                    "cohort_id": cid,
                    "dimension": col,
                    "subgroup": str(val),
                    "n": int(cnt),
                    "cohort_total_n": total_n,
                    "cohort_share_pct": pct,
                    "is_underrepresented_lt5pct": int(pct < 5.0 or cnt < 50),
                })

    # Explicitly document zero-coverage populations
    zero_cov_rows = [
        {"cohort_id": "BOTH_COHORTS", "dimension": "age_bracket", "subgroup": "<18 (Adolescents/Children)", "n": 0, "cohort_total_n": len(df), "cohort_share_pct": 0.0, "is_underrepresented_lt5pct": 1},
        {"cohort_id": "SHL_OCC_374", "dimension": "age_bracket", "subgroup": "18-24 & 65+", "n": 0, "cohort_total_n": len(shl), "cohort_total_pct": 0.0 if False else 0.0, "cohort_share_pct": 0.0, "is_underrepresented_lt5pct": 1},
        {"cohort_id": "BOTH_COHORTS", "dimension": "race_ethnicity", "subgroup": "Not Collected Anywhere", "n": 0, "cohort_total_n": len(df), "cohort_share_pct": 0.0, "is_underrepresented_lt5pct": 1},
        {"cohort_id": "SHL_OCC_374", "dimension": "gender", "subgroup": "Non-binary / Gender Diverse", "n": 0, "cohort_total_n": len(shl), "cohort_share_pct": 0.0, "is_underrepresented_lt5pct": 1},
        {"cohort_id": "ADNI_PENDING_DUA", "dimension": "clinical_cognitive", "subgroup": "Older Adults with MCI / ADRD", "n": 0, "cohort_total_n": 0, "cohort_share_pct": 0.0, "is_underrepresented_lt5pct": 1},
    ]
    for zr in zero_cov_rows:
        zr.pop("cohort_total_pct", None)
    rep_df = pd.concat([pd.DataFrame(rep_rows), pd.DataFrame(zero_cov_rows)], ignore_index=True)
    rep_df.to_csv(summary_dir / "fairness_demographic_representation.csv", index=False)

    # 5. Compare subgroup missingness across pooled cohorts
    pooled_missing_cols = [
        "country",
        "income_level",
        "education",
        "occupation",
        "ever_sought_treatment",
        "symptom_burden",
        "self_harm_thoughts",
    ]
    sub_miss_rows = []
    for cid, grp in df.groupby("cohort_id"):
        for col in pooled_missing_cols:
            miss_n = int(grp[col].isna().sum())
            sub_miss_rows.append({
                "cohort_id": cid,
                "field": col,
                "n_records": int(len(grp)),
                "missing_count": miss_n,
                "missing_pct": round(miss_n / len(grp) * 100.0, 2),
            })
    for bracket, grp in df.groupby("age_bracket"):
        for col in ["country", "ever_sought_treatment", "symptom_burden", "occupation"]:
            miss_n = int(grp[col].isna().sum())
            sub_miss_rows.append({
                "cohort_id": f"POOLED_AGE_{bracket}",
                "field": col,
                "n_records": int(len(grp)),
                "missing_count": miss_n,
                "missing_pct": round(miss_n / len(grp) * 100.0, 2),
            })
    sub_miss_df = pd.DataFrame(sub_miss_rows)
    sub_miss_df.to_csv(summary_dir / "fairness_subgroup_missingness.csv", index=False)

    # 7. Highlight unsupported comparisons
    unsupported_comparisons = [
        {
            "comparison": "Treatment access across Mental Health vs. Sleep Health cohorts",
            "reason": "Sleep Health & Lifestyle (SHL_OCC_374) has 100% missingness (structural non-collection) on treatment, medication, therapy, and support fields.",
        },
        {
            "comparison": "Causal socioeconomic or policy effects on treatment utilization",
            "reason": "GMHL_SYNTH_10K is a synthetic survey dataset; associations reflect data-generator structure rather than real-world clinical causal pathways.",
        },
        {
            "comparison": "Racial, ethnic, language, or rural/urban healthcare disparities",
            "reason": "Race/ethnicity, primary language (LEP), insurance status, and urban/rural residence are uncollected across all active datasets.",
        },
        {
            "comparison": "Deep intersectional strata (e.g., 65+ or Prefer-not-to-say gender x Country x Income)",
            "reason": "Small subgroup denominators (65+ n=68; Prefer not to say n=116; Non-binary n=316) yield sparse cell counts (<5) and wide confidence intervals.",
        },
        {
            "comparison": "Cognitive impairment / dementia care-pathway gaps",
            "reason": "ADNI longitudinal records (n=0) are pending DUA download; neither Kaggle dataset includes clinical cognitive assessments or visit dates.",
        },
    ]
    pd.DataFrame(unsupported_comparisons).to_csv(summary_dir / "fairness_unsupported_comparisons.csv", index=False)

    # Visualizations
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    gmhl_cond = cond_access_df[cond_access_df["cohort_id"] == "GMHL_SYNTH_10K"]
    y_pos = np.arange(len(gmhl_cond))
    bar_h = 0.38
    axes[0].barh(y_pos - bar_h / 2, gmhl_cond["sought_treatment_pct"], height=bar_h, color="#2b6cb0", label="Ever Sought Treatment (%)")
    axes[0].barh(y_pos + bar_h / 2, gmhl_cond["active_care_pct"], height=bar_h, color="#48bb78", label="On Therapy or Meds (%)")
    axes[0].set_yticks(y_pos)
    axes[0].set_yticklabels(gmhl_cond["group_name"], fontsize=8.5)
    axes[0].invert_yaxis()
    axes[0].set_xlabel("Percentage (%)")
    axes[0].set_title("Treatment Access by Condition & Risk Subset (GMHL)")
    axes[0].legend(fontsize=8)
    axes[0].grid(axis="x", alpha=0.25)

    axes[1].plot(age_access_df["age_bracket"], age_access_df["sought_treatment_pct"], marker="o", label="Sought Treatment (%)")
    axes[1].plot(age_access_df["age_bracket"], age_access_df["active_care_pct"], marker="s", label="Active Care (%)")
    axes[1].plot(age_access_df["age_bracket"], age_access_df["untreated_among_flagged_pct"], marker="^", color="#c53030", label="Untreated Among Flagged (%)")
    axes[1].set_title(f"Treatment Access Across Age Brackets (chi2 p={p_age:.3f})")
    axes[1].set_xlabel("Age Bracket")
    axes[1].set_ylabel("Percentage (%)")
    axes[1].set_ylim(0, 85)
    axes[1].legend(fontsize=8)
    axes[1].grid(alpha=0.25)
    fig.tight_layout()
    chart1_path = charts_dir / "care_gap_by_condition_and_age.png"
    fig.savefig(chart1_path, dpi=150)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    country_bar = barriers_df[barriers_df["barrier_dimension"] == "country"].sort_values("untreated_among_flagged_pct", ascending=True)
    axes[0].barh(country_bar["subgroup"], country_bar["untreated_among_flagged_pct"], color="#dd6b20")
    axes[0].set_xlabel("Untreated Among Issue-Flagged (%)")
    axes[0].set_title("Treatment Gap Among Issue-Flagged by Country (GMHL)")
    axes[0].set_xlim(0, 80)
    axes[0].grid(axis="x", alpha=0.25)

    underrep = rep_df[(rep_df["cohort_share_pct"] < 5.0) & (rep_df["n"] > 0)].sort_values("cohort_share_pct", ascending=True).head(12)
    labels_u = [f"{r['cohort_id'].split('_')[0]}: {r['dimension']}={r['subgroup']}" for _, r in underrep.iterrows()]
    axes[1].barh(labels_u, underrep["cohort_share_pct"], color="#805ad5")
    axes[1].axvline(5.0, color="#e53e3e", linestyle="--", linewidth=1, label="5% threshold")
    axes[1].set_xlabel("Cohort Share (%)")
    axes[1].set_title("Underrepresented Subgroups (<5% of Cohort)")
    axes[1].legend(fontsize=8)
    axes[1].grid(axis="x", alpha=0.25)
    fig.tight_layout()
    chart2_path = charts_dir / "care_gap_barriers_and_representation.png"
    fig.savefig(chart2_path, dpi=150)
    plt.close(fig)

    summary_payload = {
        "gmhl_n": int(len(gmhl)),
        "shl_n": int(len(shl)),
        "age_treatment_chi2": round(float(chi2_age), 3),
        "age_treatment_p": round(float(p_age), 4),
        "underrepresented_subgroups_count": int(rep_df["is_underrepresented_lt5pct"].sum()),
        "unsupported_comparisons_count": len(unsupported_comparisons),
        "charts": [str(chart1_path), str(chart2_path)],
    }
    (metadata_dir / "care_gap_summary.json").write_text(json.dumps(summary_payload, indent=2), encoding="utf-8")
    return {
        "summary": summary_payload,
        "cond_access": cond_access_df,
        "age_access": age_access_df,
        "barriers": barriers_df,
        "representation": rep_df,
        "subgroup_missingness": sub_miss_df,
        "unsupported": pd.DataFrame(unsupported_comparisons),
    }
