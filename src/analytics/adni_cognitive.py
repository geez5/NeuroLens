"""Longitudinal cognitive trajectory analytics for permitted ADNI datasets."""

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

COGNITIVE_CANDIDATE_COLS: tuple[str, ...] = (
    "MMSE",
    "CDRSB",
    "ADAS11",
    "ADAS13",
    "ADASQ4",
    "MOCA",
    "RAVLT_immediate",
    "RAVLT_learning",
    "RAVLT_forgetting",
    "TRABSCOR",
    "FAQ",
    "EcogPtTotal",
    "EcogSPTotal",
    "LDELTOTAL",
)

VISIT_MONTH_ORDER: dict[str, int] = {
    "bl": 0,
    "sc": -1,
    "m03": 3,
    "m06": 6,
    "m12": 12,
    "m18": 18,
    "m24": 24,
    "m36": 36,
    "m48": 48,
    "m60": 60,
    "m72": 72,
    "m84": 84,
    "m96": 96,
    "m108": 108,
    "m120": 120,
}


def discover_adni_files(adni_dir: Path) -> list[Path]:
    """Return sorted CSV files found under the permitted ADNI raw folder."""
    if not adni_dir.exists():
        return []
    return sorted(p for p in adni_dir.rglob("*.csv") if p.is_file())


def _resolve_participant_col(df: pd.DataFrame) -> str:
    for cand in ("PTID", "RID", "Subject", "participant_id"):
        if cand in df.columns:
            return cand
    raise ValueError("No ADNI participant identifier column (PTID/RID) found.")


def _resolve_date_col(df: pd.DataFrame) -> str | None:
    for cand in ("EXAMDATE", "USERDATE", "SCANDATE", "assessment_date"):
        if cand in df.columns:
            return cand
    return None


def _resolve_dx_col(df: pd.DataFrame) -> str | None:
    for cand in ("DX", "DX_bl", "DIAGNOSIS", "dx_consensus"):
        if cand in df.columns:
            return cand
    return None


def parse_visit_months(df: pd.DataFrame, date_col: str | None, pid_col: str) -> pd.Series:
    """Compute elapsed months from each participant's baseline exam date (or VISCODE fallback)."""
    if date_col and df[date_col].notna().any():
        parsed = pd.to_datetime(df[date_col], errors="coerce")
        baseline = parsed.groupby(df[pid_col]).transform("min")
        months = ((parsed - baseline).dt.days / 30.4375).round(2)
        return months
    if "VISCODE" in df.columns:
        return df["VISCODE"].astype(str).str.lower().map(VISIT_MONTH_ORDER)
    return pd.Series(np.nan, index=df.index)


def analyze_adni_table(
    csv_path: Path,
    charts_dir: Path,
    summary_dir: Path,
) -> dict[str, Any]:
    """Run all 9 longitudinal cognitive audit & trajectory steps on a permitted ADNI CSV."""
    df = pd.read_csv(csv_path, low_memory=False)
    pid_col = _resolve_participant_col(df)
    date_col = _resolve_date_col(df)
    dx_col = _resolve_dx_col(df)

    # 1. Participant IDs & 2. Organize by date
    if date_col:
        df["_parsed_date"] = pd.to_datetime(df[date_col], errors="coerce")
        sort_cols = [pid_col, "_parsed_date"] + (["VISCODE"] if "VISCODE" in df.columns else [])
        df = df.sort_values(sort_cols, kind="mergesort").reset_index(drop=True)
    else:
        df["_parsed_date"] = pd.NaT
        df = df.sort_values([pid_col]).reset_index(drop=True)

    df["months_from_baseline"] = parse_visit_months(df, "_parsed_date" if date_col else None, pid_col)
    df["visit_order"] = df.groupby(pid_col).cumcount() + 1

    # 3. Identify cognitive assessment variables
    cog_cols = [c for c in COGNITIVE_CANDIDATE_COLS if c in df.columns]
    for col in cog_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # 4. Examine missing follow-ups
    visits_per_pid = df.groupby(pid_col).size()
    single_visit_only = int((visits_per_pid == 1).sum())
    multi_visit_pids = int((visits_per_pid >= 2).sum())

    followup_missing_rows = []
    if "VISCODE" in df.columns:
        for viscode, grp in df.groupby("VISCODE"):
            row_m = {"viscode": str(viscode), "visit_rows": int(len(grp))}
            for col in cog_cols[:6]:
                row_m[f"{col}_missing_pct"] = round(float(grp[col].isna().mean() * 100.0), 2)
            followup_missing_rows.append(row_m)
    followup_missing_df = pd.DataFrame(followup_missing_rows)
    if not followup_missing_df.empty:
        summary_dir.mkdir(parents=True, exist_ok=True)
        followup_missing_df.to_csv(summary_dir / "adni_missing_followups.csv", index=False)

    # 5. Within-participant score changes (delta from baseline & annualized rate)
    change_summary_rows = []
    for col in cog_cols:
        base_vals = df.groupby(pid_col)[col].transform("first")
        df[f"{col}_delta_bl"] = df[col] - base_vals
        years = df["months_from_baseline"] / 12.0
        df[f"{col}_annual_rate"] = np.where(years > 0, df[f"{col}_delta_bl"] / years, np.nan)

        followup_deltas = df[df["visit_order"] > 1][f"{col}_delta_bl"].dropna()
        annual_rates = df[df["visit_order"] > 1][f"{col}_annual_rate"].replace([np.inf, -np.inf], np.nan).dropna()
        change_summary_rows.append({
            "cognitive_measure": col,
            "non_null_visits": int(df[col].notna().sum()),
            "missing_pct": round(float(df[col].isna().mean() * 100.0), 2),
            "followup_delta_n": int(len(followup_deltas)),
            "mean_change_from_baseline": round(float(followup_deltas.mean()), 3) if len(followup_deltas) else None,
            "mean_annualized_rate": round(float(annual_rates.mean()), 3) if len(annual_rates) else None,
        })
    change_summary_df = pd.DataFrame(change_summary_rows)
    summary_dir.mkdir(parents=True, exist_ok=True)
    change_summary_df.to_csv(summary_dir / "adni_within_participant_changes.csv", index=False)

    # 6. Plot cognitive trajectories (primary available cognitive measures)
    plot_cols = [c for c in ("MMSE", "CDRSB", "ADAS13", "MOCA") if c in cog_cols] or cog_cols[:2]
    chart_path = None
    if plot_cols and df["months_from_baseline"].notna().any():
        charts_dir.mkdir(parents=True, exist_ok=True)
        fig, axes = plt.subplots(1, len(plot_cols), figsize=(5 * len(plot_cols), 4.2), squeeze=False)
        for idx, col in enumerate(plot_cols):
            ax = axes[0, idx]
            sub = df[[pid_col, "months_from_baseline", col] + ([dx_col] if dx_col else [])].dropna(subset=["months_from_baseline", col])
            if dx_col:
                for dx_val, grp in sub.groupby(dx_col):
                    binned = grp.assign(month_bin=(grp["months_from_baseline"] / 6).round() * 6).groupby("month_bin")[col].agg(["mean", "count"])
                    binned = binned[binned["count"] >= 1]
                    ax.plot(binned.index, binned["mean"], marker="o", label=str(dx_val))
                ax.legend(fontsize=8)
            else:
                binned = sub.assign(month_bin=(sub["months_from_baseline"] / 6).round() * 6).groupby("month_bin")[col].mean()
                ax.plot(binned.index, binned.values, marker="o")
            ax.set_title(f"{col} Mean Trajectory")
            ax.set_xlabel("Months from Baseline")
            ax.set_ylabel(col)
            ax.grid(alpha=0.25)
        fig.suptitle("ADNI Longitudinal Cognitive Trajectories (Descriptive Only)", fontsize=12)
        fig.tight_layout()
        chart_path = charts_dir / "adni_cognitive_trajectories.png"
        fig.savefig(chart_path, dpi=150)
        plt.close(fig)

    # 7. Compare available diagnostic groups
    dx_summary_df = pd.DataFrame()
    if dx_col and cog_cols:
        agg_dict: dict[str, Any] = {pid_col: "nunique"}
        for c in cog_cols[:5]:
            agg_dict[c] = "mean"
        dx_summary_df = df.groupby(dx_col, dropna=False).agg(agg_dict).rename(columns={pid_col: "unique_participants"}).round(3).reset_index()
        dx_summary_df.to_csv(summary_dir / "adni_diagnostic_group_summary.csv", index=False)

    # 8. Examine follow-up intervals
    intervals_days = df.groupby(pid_col)["_parsed_date"].diff().dt.days.dropna()
    total_followup_months = df.groupby(pid_col)["months_from_baseline"].max().dropna()
    interval_stats = {
        "inter_visit_days_count": int(len(intervals_days)),
        "inter_visit_days_median": round(float(intervals_days.median()), 1) if len(intervals_days) else None,
        "inter_visit_days_iqr": round(float(intervals_days.quantile(0.75) - intervals_days.quantile(0.25)), 1) if len(intervals_days) else None,
        "participant_followup_months_median": round(float(total_followup_months.median()), 2) if len(total_followup_months) else None,
        "participant_followup_months_max": round(float(total_followup_months.max()), 2) if len(total_followup_months) else None,
    }

    return {
        "status": "analyzed",
        "source_file": str(csv_path),
        "total_visits": int(len(df)),
        "unique_participants": int(df[pid_col].nunique()),
        "single_visit_participants": single_visit_only,
        "multi_visit_participants": multi_visit_pids,
        "participant_id_col": pid_col,
        "date_col": date_col,
        "diagnosis_col": dx_col,
        "cognitive_variables_found": cog_cols,
        "interval_stats": interval_stats,
        "chart_path": str(chart_path) if chart_path else None,
        "limitations": [
            "Informative attrition/dropout (MNAR risk): faster-declining participants disproportionately drop out of later ADNI visits.",
            "Practice/retest effects on repeated MMSE/ADAS-Cog administrations can mask early decline.",
            "Self- vs. study-partner cognitive report discordance (Aaronson et al., 2025, PMID 40249614).",
            "Descriptive trajectory analysis only: no longitudinal progression-prediction model was trained or independently evaluated.",
        ],
    }


def run_cognitive_analytics(data_root: Path, outputs_dir: Path, db_path: Path | None = None) -> dict[str, Any]:
    """Check for permitted ADNI files and run longitudinal analytics or emit readiness report."""
    adni_dir = data_root / "raw" / "adni"
    files = discover_adni_files(adni_dir)
    charts_dir = outputs_dir / "charts"
    summary_dir = outputs_dir / "summary_tables"

    if not files:
        cog_db_rows = 0
        if db_path and db_path.exists():
            conn = sqlite3.connect(db_path)
            try:
                cog_db_rows = int(conn.execute("SELECT COUNT(*) FROM cognitive_assessments").fetchone()[0])
            finally:
                conn.close()

        readiness = {
            "status": "PENDING_PERMITTED_ADNI_DATA",
            "adni_raw_dir": str(adni_dir),
            "adni_files_found": 0,
            "sqlite_cognitive_assessments_rows": cog_db_rows,
            "expected_adni_tables": ["ADNIMERGE.csv", "MMSE.csv", "CDR.csv", "ADAS.csv", "DXSUM.csv"],
            "expected_key_columns": {
                "participant_id": ["PTID", "RID"],
                "date_and_visit": ["EXAMDATE", "VISCODE"],
                "cognitive_variables": list(COGNITIVE_CANDIDATE_COLS),
                "diagnostic_group": ["DX", "DX_bl"],
            },
            "limitations_and_guardrails": [
                "ADNI requires an approved LONI IDA account and signed Data Use Agreement (https://ida.loni.usc.edu/).",
                "No synthetic ADNI data was fabricated; all longitudinal trajectory metrics remain uncomputed until permitted CSVs are supplied.",
                "Cross-sectional Kaggle datasets (Mental Health & Sleep Health) lack visit dates and clinical cognitive batteries and cannot substitute for ADNI.",
                "No progression prediction is claimed; once ADNI tables are added, trajectory summaries remain descriptive unless an independently validated longitudinal model is built.",
            ],
        }
        meta_dir = data_root / "metadata"
        meta_dir.mkdir(parents=True, exist_ok=True)
        (meta_dir / "adni_longitudinal_readiness.json").write_text(json.dumps(readiness, indent=2), encoding="utf-8")
        return readiness

    # Prefer ADNIMERGE if present, else analyze the first discovered ADNI table
    primary = next((f for f in files if "adnimerge" in f.name.lower()), files[0])
    result = analyze_adni_table(primary, charts_dir=charts_dir, summary_dir=summary_dir)
    result["all_discovered_files"] = [str(f) for f in files]
    (data_root / "metadata" / "adni_longitudinal_readiness.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result
