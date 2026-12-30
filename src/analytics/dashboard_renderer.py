"""Render executive dashboard screenshots (PNG) and interactive HTML preview from validated outputs."""

from __future__ import annotations

import html
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd


def _read_outputs(repo_root: Path) -> dict:
    sdir = repo_root / "outputs" / "summary_tables"
    mdir = repo_root / "data" / "metadata"
    return {
        "dax": pd.read_csv(sdir / "powerbi_dax_validation.csv"),
        "sql01": pd.read_csv(sdir / "sql_01_cross_condition_symptom_overlap.csv"),
        "sql02": pd.read_csv(sdir / "sql_02_comorbidity_patterns.csv"),
        "sql03": pd.read_csv(sdir / "sql_03_age_group_comparisons.csv"),
        "sql04": pd.read_csv(sdir / "sql_04_lifestyle_associations.csv"),
        "sql05": pd.read_csv(sdir / "sql_05_treatment_accessibility.csv"),
        "sql06": pd.read_csv(sdir / "sql_06_missing_data_patterns.csv"),
        "care_cond": pd.read_csv(sdir / "care_gap_by_condition.csv"),
        "care_age": pd.read_csv(sdir / "care_gap_by_age.csv"),
        "care_bar": pd.read_csv(sdir / "care_gap_barriers.csv"),
        "rep": pd.read_csv(sdir / "fairness_demographic_representation.csv"),
        "cond_map": pd.read_csv(mdir / "symptom_condition_mapping.csv", keep_default_na=False),
        "adni": json.loads((mdir / "adni_longitudinal_readiness.json").read_text(encoding="utf-8")),
    }


def _draw_card(fig, x: float, y: float, w: float, h: float, title: str, tag: str = "", top_bar: bool = False):
    ax = fig.add_axes([x, y, w, h])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    box = FancyBboxPatch(
        (0.01, 0.02), 0.98, 0.96,
        boxstyle="round,pad=0.01,rounding_size=0.03",
        facecolor="#ffffff", edgecolor="#d5e0e0", linewidth=1.1,
    )
    ax.add_patch(box)
    if top_bar:
        ax.plot([0.03, 0.97], [0.96, 0.96], color="#136f63", linewidth=3.2)
    if title:
        ax.text(0.04, 0.89, title, fontsize=10.5, fontweight="bold", color="#0f3d38", va="top")
    if tag:
        ax.text(
            0.95, 0.89, tag, fontsize=8, fontweight="bold", color="#136f63", va="top", ha="right",
            bbox=dict(boxstyle="round,pad=0.25", facecolor="#e6f4f1", edgecolor="none"),
        )
    return ax


def _draw_kpi_strip(fig, kpis: list[tuple[str, str, str]]) -> None:
    n = len(kpis)
    gap = 0.010
    start_x = 0.145
    total_w = 0.835
    w = (total_w - gap * (n - 1)) / n
    for i, (lbl, val, sub) in enumerate(kpis):
        x = start_x + i * (w + gap)
        ax = _draw_card(fig, x, 0.77, w, 0.135, "", top_bar=True)
        ax.text(0.07, 0.83, lbl.upper(), fontsize=7.8, fontweight="bold", color="#64748b", va="top")
        ax.text(0.07, 0.50, val, fontsize=16.5, fontweight="bold", color="#0f3d38", va="center")
        ax.text(0.07, 0.15, sub, fontsize=7.5, color="#52606d", va="bottom")


def _draw_sidebar_and_header(fig, active_page: int, page_title: str, subtitle: str, badge: str) -> None:
    # Sidebar
    s_ax = fig.add_axes([0.01, 0.02, 0.125, 0.95])
    s_ax.set_xlim(0, 1)
    s_ax.set_ylim(0, 1)
    s_ax.axis("off")
    s_ax.add_patch(FancyBboxPatch((0.02, 0.01), 0.96, 0.98, boxstyle="round,pad=0.01,rounding_size=0.03", facecolor="#ffffff", edgecolor="#d5e0e0", linewidth=1.1))
    s_ax.text(0.10, 0.94, "NeuroLens BI", fontsize=14, fontweight="bold", color="#136f63")
    s_ax.text(0.10, 0.905, "Analytics Suite", fontsize=8.5, color="#64748b")

    p1_bg = "#136f63" if active_page == 1 else "#f1f5f9"
    p1_fg = "#ffffff" if active_page == 1 else "#334155"
    p2_bg = "#136f63" if active_page == 2 else "#f1f5f9"
    p2_fg = "#ffffff" if active_page == 2 else "#334155"

    s_ax.add_patch(FancyBboxPatch((0.08, 0.79), 0.84, 0.065, boxstyle="round,pad=0.01,rounding_size=0.02", facecolor=p1_bg, edgecolor="none"))
    s_ax.text(0.13, 0.822, "Page 1: Evidence\nLandscape", fontsize=8.5, fontweight="bold", color=p1_fg, va="center")

    s_ax.add_patch(FancyBboxPatch((0.08, 0.70), 0.84, 0.065, boxstyle="round,pad=0.01,rounding_size=0.02", facecolor=p2_bg, edgecolor="none"))
    s_ax.text(0.13, 0.732, "Page 2: Population\n& Care Gaps", fontsize=8.5, fontweight="bold", color=p2_fg, va="center")

    s_ax.add_patch(FancyBboxPatch((0.08, 0.05), 0.84, 0.24, boxstyle="round,pad=0.01,rounding_size=0.02", facecolor="#f8fafc", edgecolor="#e2e8f0"))
    s_ax.text(
        0.13, 0.26,
        "Active Cohorts\n• GMHL_SYNTH (10k)\n• SHL_OCC (374)\n• ADNI_DUA (0)\n\nValidation\nSQL ↔ Python ↔ DAX\n10/10 Matched",
        fontsize=7.8, color="#475569", va="top",
    )

    # Header
    h_ax = fig.add_axes([0.145, 0.915, 0.835, 0.065])
    h_ax.set_xlim(0, 1)
    h_ax.set_ylim(0, 1)
    h_ax.axis("off")
    h_ax.text(0.0, 0.70, page_title, fontsize=16, fontweight="bold", color="#0f3d38", va="center")
    h_ax.text(0.0, 0.18, subtitle, fontsize=9.5, color="#52606d", va="center")
    h_ax.text(
        0.99, 0.55, badge, fontsize=9, fontweight="bold", color="#136f63", ha="right", va="center",
        bbox=dict(boxstyle="round,pad=0.4", facecolor="#e6f4f1", edgecolor="#b7e1d8"),
    )


def render_dashboard_screenshots(repo_root: Path) -> list[Path]:
    """Render high-resolution Page 1 and Page 2 Power BI dashboard PNG screenshots."""
    data = _read_outputs(repo_root)
    dax_map = data["dax"].set_index("measure_name")["sql_value"].to_dict()
    charts_dir = repo_root / "outputs" / "charts"
    charts_dir.mkdir(parents=True, exist_ok=True)

    flagged_total = int(data["sql05"]["issue_flagged_count"].sum())
    untreated_flagged_total = int(data["sql05"]["untreated_among_flagged"].sum())
    untreated_flagged_pct = round(untreated_flagged_total / flagged_total * 100.0, 2)
    gmhl_co_elev = data["sql02"][
        (data["sql02"]["cohort_id"] == "GMHL_SYNTH_10K")
        & (data["sql02"]["symptom_co_elevation_tier"].isin(["2-3 Elevated Domains", "4+ Elevated Domains"]))
    ]["record_count"].sum()
    gmhl_co_elev_pct = round(float(gmhl_co_elev) / 10000.0 * 100.0, 2)
    care_65 = data["care_age"][data["care_age"]["age_bracket"] == "65+"].iloc[0]

    # =========================================================================
    # PAGE 1: Cross-Disorder Evidence Landscape
    # =========================================================================
    fig1 = plt.figure(figsize=(16, 9), facecolor="#f2f6f6")
    _draw_sidebar_and_header(
        fig1, 1,
        "Page 1 — Cross-Disorder Evidence Landscape",
        "Harmonized symptom overlap, multi-domain co-elevation, completeness & treatment access across active NeuroLens cohorts",
        "SQL + Python + DAX Validated",
    )
    _draw_kpi_strip(fig1, [
        ("Total Participants", f"{int(dax_map['Total Participants']):,}", "GMHL 10k | SHL 374 | ADNI 0"),
        ("Harmonization Cov.", f"{dax_map['Symptom Harmonization Coverage (Concept Overlap %)']:.2f}%", "3/22 concepts | 100% sleep/stress"),
        ("Completeness Rate", f"{dax_map['Data Completeness Rate (%)']:.1f}%", "Core source fields (0% dates)"),
        ("Therapy Access Rate", f"{dax_map['Therapy Access Rate (%)']:.2f}%", "On therapy now (36.22% sought)"),
        ("Comorbidity Rate", "BLANK ()", f"0 multi-dx ({gmhl_co_elev_pct:.2f}% co-elev.)"),
        ("High Burden Rate", f"{dax_map['High Symptom Burden Rate (>=66/100 %)']:.2f}%", ">=66/100 (13.98% at >=60)"),
    ])

    # Mid-left: Symptom Overlap
    _draw_card(fig1, 0.145, 0.415, 0.270, 0.340, "Symptom Overlap (Issue-Flagged)", "sql_01")
    ax1 = fig1.add_axes([0.235, 0.440, 0.165, 0.250])
    top_sym = (
        data["sql01"][
            (data["sql01"]["cohort_id"] == "GMHL_SYNTH_10K")
            & (data["sql01"]["condition_label"] == "Self-Reported Mental Health Issue (No Prior Dx)")
        ]
        .sort_values("elevated_pct", ascending=True)
        .tail(6)
    )
    ax1.barh(top_sym["standardized_symptom"].str.slice(0, 18), top_sym["elevated_pct"], color="#136f63", height=0.6)
    for idx_b, v in enumerate(top_sym["elevated_pct"]):
        ax1.text(v + 1.0, idx_b, f"{v:.1f}%", va="center", fontsize=7.5, fontweight="bold")
    ax1.set_xlim(0, 62)
    ax1.tick_params(labelsize=7.5)
    ax1.spines[["top", "right"]].set_visible(False)

    # Mid-center: Comorbidity / Co-Elevation Matrix (group by cohort_id + condition_label so rows sum to 100%)
    cax2 = _draw_card(fig1, 0.427, 0.415, 0.270, 0.340, "Symptom Co-Elevation Matrix", "sql_02")
    co_piv = data["sql02"].pivot_table(index=["cohort_id", "condition_label"], columns="symptom_co_elevation_tier", values="pct_within_condition", fill_value=0.0)
    co_cols = ["0 Elevated Domains", "1 Elevated Domain", "2-3 Elevated Domains", "4+ Elevated Domains"]
    mat_vals = co_piv.reindex(columns=co_cols, fill_value=0.0).values
    y_lbls = [f"{cid.split('_')[0]}:{lbl[:16]}" for cid, lbl in co_piv.index]
    x_lbls = ["0 Dom", "1 Dom", "2-3 Dom", "4+ Dom"]
    ax2 = fig1.add_axes([0.525, 0.465, 0.160, 0.215])
    im = ax2.imshow(mat_vals, cmap="YlGn", aspect="auto", vmin=0, vmax=100)
    ax2.set_xticks(range(len(x_lbls)))
    ax2.set_xticklabels(x_lbls, fontsize=7.5)
    ax2.set_yticks(range(len(y_lbls)))
    ax2.set_yticklabels(y_lbls, fontsize=7)
    for r_i in range(mat_vals.shape[0]):
        for c_i in range(mat_vals.shape[1]):
            val = mat_vals[r_i, c_i]
            ax2.text(c_i, r_i, f"{val:.1f}%", ha="center", va="center", fontsize=6.8, color="#ffffff" if val > 60 else "#1e293b", fontweight="bold")
    cax2.text(0.04, 0.05, "*comorbidity_evaluable=0; domain co-elevation only.", fontsize=7, color="#64748b")

    # Mid-right: Missingness
    _draw_card(fig1, 0.709, 0.415, 0.271, 0.340, "Missingness & Evidence Gaps", "sql_06")
    ax3 = fig1.add_axes([0.810, 0.440, 0.155, 0.250])
    miss_sub = data["sql06"][data["sql06"]["missing_pct"] > 0].head(6).iloc[::-1]
    lbls3 = [f"{r['cohort_id'].split('_')[0]}:{r['field_name'][:12]}" for _, r in miss_sub.iterrows()]
    ax3.barh(lbls3, miss_sub["missing_pct"], color="#e76f51", height=0.6)
    for idx_b, v in enumerate(miss_sub["missing_pct"]):
        ax3.text(v + 1.5, idx_b, f"{v:.0f}%", va="center", fontsize=7.5, fontweight="bold")
    ax3.set_xlim(0, 122)
    ax3.tick_params(labelsize=7.5)
    ax3.spines[["top", "right"]].set_visible(False)

    # Bottom-left: Symptom-Condition Mapping Table
    cax4 = _draw_card(fig1, 0.145, 0.03, 0.460, 0.365, "Symptom-Condition Conceptual Mapping Matrix", "HiTOP / RDoC")
    cmap = data["cond_map"].head(7)
    headers = ["Symptom", "ADHD", "Anxiety", "Depress.", "Sleep", "OCD", "ADRD", "Conf."]
    xs = [0.03, 0.33, 0.43, 0.54, 0.65, 0.74, 0.83, 0.92]
    for hx, htxt in zip(xs, headers):
        cax4.text(hx, 0.77, htxt, fontsize=8, fontweight="bold", color="#1e293b")
    cax4.plot([0.03, 0.97], [0.74, 0.74], color="#cbd5e1", linewidth=1)
    for row_i, (_, r) in enumerate(cmap.iterrows()):
        yy = 0.66 - row_i * 0.09
        cax4.text(xs[0], yy, str(r["standardized_symptom"])[:26], fontsize=7.5, color="#1e293b")
        vals = [r["ADHD"], r["Anxiety"], r["Depression"], r["Sleep_Disorders"], r["OCD"], r["ADRD_MCI"]]
        for ci, v in enumerate(vals, start=1):
            s = str(v)
            tag_txt, col_bg, col_fg = ("Map", "#dcfce7", "#166534") if s.startswith("Mapped") else (("Sec", "#fef3c7", "#92400e") if ("Secondary" in s or "Comorbid" in s) else ("—", "#f1f5f9", "#64748b"))
            cax4.text(xs[ci], yy, tag_txt, fontsize=7, fontweight="bold", color=col_fg, bbox=dict(boxstyle="round,pad=0.18", facecolor=col_bg, edgecolor="none"))
        cax4.text(xs[7], yy, str(r["mapping_confidence"]), fontsize=7.5, fontweight="bold", color="#136f63")

    # Bottom-right: Treatment Access by Condition
    _draw_card(fig1, 0.618, 0.03, 0.362, 0.365, "Treatment Access by Condition (GMHL)", "care_gap")
    ax5 = fig1.add_axes([0.740, 0.065, 0.220, 0.245])
    cond_gmhl = data["care_cond"][data["care_cond"]["cohort_id"] == "GMHL_SYNTH_10K"].iloc[::-1]
    y5 = np.arange(len(cond_gmhl))
    lbls5 = [s.replace("Self-Reported ", "").replace("High-Risk Subset: ", "Risk: ")[:22] for s in cond_gmhl["group_name"]]
    ax5.barh(y5 + 0.18, cond_gmhl["sought_treatment_pct"], height=0.34, color="#2a9d8f", label="Ever Sought")
    ax5.barh(y5 - 0.18, cond_gmhl["active_care_pct"], height=0.34, color="#264653", label="Active Care")
    ax5.set_yticks(y5)
    ax5.set_yticklabels(lbls5, fontsize=7.2)
    ax5.set_xlim(0, 48)
    ax5.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, 1.14), ncol=2, frameon=False)
    ax5.tick_params(labelsize=7.5)
    ax5.spines[["top", "right"]].set_visible(False)

    p1_out = charts_dir / "powerbi_page1_cross_disorder_landscape.png"
    fig1.savefig(p1_out, dpi=160)
    plt.close(fig1)

    # =========================================================================
    # PAGE 2: Population Health & Care Gaps
    # =========================================================================
    fig2 = plt.figure(figsize=(16, 9), facecolor="#f2f6f6")
    _draw_sidebar_and_header(
        fig2, 2,
        "Page 2 — Population Health & Care Gaps",
        "Age stratification, sleep-stress associations, cognitive data readiness, demographic fairness & referral capacity scenarios",
        "Operational & Equity View",
    )
    _draw_kpi_strip(fig2, [
        ("Untreated Flagged", f"{untreated_flagged_total:,}", f"{untreated_flagged_pct:.2f}% of {flagged_total:,} flagged"),
        ("65+ Treatment Gap", f"{float(care_65['untreated_among_flagged_pct']):.2f}%", f"Highest gap (n={int(care_65['n'])}, 0.68%)"),
        ("Age Chi-Square", "p = 0.622", "No sig. age care-seeking diff"),
        ("Underrepresented", "9 + 5", "9 <5% groups + 5 zero-cov."),
        ("Psychiatry Load", "276.4%", "488.6 unmet | 7.64 wks wait"),
        ("ADNI Cognitive Rows", "0", "PENDING_PERMITTED_ADNI_DATA"),
    ])

    # Mid-left: Age-Group Sleep & Stress
    _draw_card(fig2, 0.145, 0.415, 0.270, 0.340, "Age-Group Sleep & Stress (GMHL vs SHL)", "sql_03")
    ax21 = fig2.add_axes([0.190, 0.455, 0.210, 0.230])
    age_gmhl = data["sql03"][data["sql03"]["cohort_id"] == "GMHL_SYNTH_10K"]
    age_shl = data["sql03"][data["sql03"]["cohort_id"] == "SHL_OCC_374"]
    ax21.plot(age_gmhl["age_bracket"], age_gmhl["mean_sleep_hours"], marker="o", color="#136f63", label="GMHL Sleep (h)")
    ax21.plot(age_shl["age_bracket"], age_shl["mean_sleep_hours"], marker="s", color="#457b9d", label="SHL Sleep (h)")
    ax21.set_ylim(6.0, 8.6)
    ax21.tick_params(labelsize=7.5)
    ax21.legend(fontsize=7, loc="upper left")
    ax21.grid(alpha=0.25)
    ax21.spines[["top", "right"]].set_visible(False)

    # Mid-center: Sleep Category vs Symptom Burden
    _draw_card(fig2, 0.427, 0.415, 0.270, 0.340, "Sleep Category vs. Symptom Burden", "sql_04")
    ax22 = fig2.add_axes([0.520, 0.455, 0.160, 0.230])
    life_sleep = (
        data["sql04"][data["sql04"]["cohort_id"] == "GMHL_SYNTH_10K"]
        .groupby("sleep_category", as_index=False)["mean_symptom_burden_0_100"]
        .mean()
        .sort_values("mean_symptom_burden_0_100", ascending=True)
    )
    ax22.barh(life_sleep["sleep_category"], life_sleep["mean_symptom_burden_0_100"], color="#264653", height=0.55)
    for idx_b, v in enumerate(life_sleep["mean_symptom_burden_0_100"]):
        ax22.text(v + 0.8, idx_b, f"{v:.1f}", va="center", fontsize=7.5, fontweight="bold")
    ax22.set_xlim(0, 62)
    ax22.tick_params(labelsize=7.5)
    ax22.spines[["top", "right"]].set_visible(False)

    # Mid-right: Cognitive Trajectories Guardrail
    cax23 = _draw_card(fig2, 0.709, 0.415, 0.271, 0.340, "Cognitive Trajectories (ADNI)", "Phase 6")
    cax23.add_patch(FancyBboxPatch((0.05, 0.10), 0.90, 0.68, boxstyle="round,pad=0.02,rounding_size=0.03", facecolor="#fffbeb", edgecolor="#fde68a", linewidth=1.2))
    cax23.text(
        0.09, 0.73,
        "STATUS: PENDING_PERMITTED_ADNI_DATA\n\n"
        "• 0 ADNI CSVs found in raw/adni/\n"
        "• No synthetic trajectories fabricated\n"
        "• No progression prediction claimed\n\n"
        "Ready Pipeline:\n"
        "• SQLite cognitive_assessments (13 cols)\n"
        "• Tested 9-step module (MMSE, CDRSB,\n"
        "  ADAS13, MoCA) awaits DUA upload.",
        fontsize=8.2, color="#78350f", va="top",
    )

    # Bottom-left: Treatment Accessibility by Country
    _draw_card(fig2, 0.145, 0.03, 0.270, 0.365, "Untreated Gap by Country (GMHL)", "care_gap")
    ax24 = fig2.add_axes([0.215, 0.065, 0.185, 0.250])
    cg = data["care_bar"][data["care_bar"]["barrier_dimension"] == "country"].sort_values("untreated_among_flagged_pct", ascending=True)
    ax24.barh(cg["subgroup"], cg["untreated_among_flagged_pct"], color="#e76f51", height=0.58)
    for idx_b, v in enumerate(cg["untreated_among_flagged_pct"]):
        ax24.text(v + 1.0, idx_b, f"{v:.1f}%", va="center", fontsize=7.5, fontweight="bold")
    ax24.set_xlim(0, 78)
    ax24.tick_params(labelsize=7.5)
    ax24.spines[["top", "right"]].set_visible(False)

    # Bottom-center: Population Representation (<5%)
    _draw_card(fig2, 0.427, 0.03, 0.270, 0.365, "Underrepresented Subgroups (<5%)", "Fairness")
    ax25 = fig2.add_axes([0.525, 0.065, 0.158, 0.250])
    underrep = data["rep"][(data["rep"]["cohort_share_pct"] < 5.0) & (data["rep"]["n"] > 0)].sort_values("cohort_share_pct", ascending=True).head(7)
    lbls25 = [f"{r['cohort_id'].split('_')[0]}:{r['subgroup'][:11]}" for _, r in underrep.iterrows()]
    ax25.barh(lbls25, underrep["cohort_share_pct"], color="#6b46c1", height=0.58)
    ax25.axvline(5.0, color="#e53e3e", linestyle="--", linewidth=1)
    for idx_b, v in enumerate(underrep["cohort_share_pct"]):
        ax25.text(v + 0.15, idx_b, f"{v:.2f}%", va="center", fontsize=7, fontweight="bold")
    ax25.set_xlim(0, 6.2)
    ax25.tick_params(labelsize=7.2)
    ax25.spines[["top", "right"]].set_visible(False)

    # Bottom-right: Referral Capacity Scenarios
    _draw_card(fig2, 0.709, 0.03, 0.271, 0.365, "Referral Scenarios: Unmet Appts/Mo", "Excel Model")
    ax26 = fig2.add_axes([0.810, 0.065, 0.155, 0.250])
    scens = [
        ("D: Combined", 342.8, "#136f63"),
        ("B: Telehealth", 370.5, "#2b6cb0"),
        ("A: +25% FTE", 419.4, "#dd6b20"),
        ("Baseline", 488.6, "#c53030"),
        ("C: Surge+ADNI", 885.2, "#9b2c2c"),
    ]
    ax26.barh([s[0] for s in scens], [s[1] for s in scens], color=[s[2] for s in scens], height=0.58)
    for idx_b, (_, v, _) in enumerate(scens):
        ax26.text(v + 15, idx_b, f"{v:.1f}", va="center", fontsize=7.5, fontweight="bold")
    ax26.set_xlim(0, 1080)
    ax26.tick_params(labelsize=7.5)
    ax26.spines[["top", "right"]].set_visible(False)

    p2_out = charts_dir / "powerbi_page2_population_care_gaps.png"
    fig2.savefig(p2_out, dpi=160)
    plt.close(fig2)
    return [p1_out, p2_out]


if __name__ == "__main__":
    outs = render_dashboard_screenshots(Path("."))
    print("Rendered dashboard screenshots:", outs)
