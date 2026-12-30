"""Build the interactive 4-sheet Clinic Capacity & Referral Simulator Excel workbook."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import openpyxl
import pandas as pd
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

HEADER_FILL = PatternFill("solid", fgColor="1F4E78")
SUBHEADER_FILL = PatternFill("solid", fgColor="D9E1F2")
INPUT_FILL = PatternFill("solid", fgColor="EDF2F7")
WARN_FILL = PatternFill("solid", fgColor="FCE4D6")
OK_FILL = PatternFill("solid", fgColor="E2EFDA")

HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="1F4E78")
SECTION_FONT = Font(name="Calibri", size=11, bold=True, color="1F4E78")
INPUT_FONT = Font(name="Calibri", size=10, bold=False, color="0000FF")
FORMULA_FONT = Font(name="Calibri", size=10, bold=False, color="000000")
BOLD_FONT = Font(name="Calibri", size=10, bold=True, color="000000")

THIN_BORDER = Border(
    left=Side(style="thin", color="D0D7DE"),
    right=Side(style="thin", color="D0D7DE"),
    top=Side(style="thin", color="D0D7DE"),
    bottom=Side(style="thin", color="D0D7DE"),
)


def _style_table_header(ws, row_idx: int, col_start: int, col_end: int) -> None:
    for c in range(col_start, col_end + 1):
        cell = ws.cell(row=row_idx, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[row_idx].height = 28


def _auto_fit_columns(ws, min_width: int = 12, max_width: int = 62) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            if cell.row <= 2:
                continue
            val = str(cell.value or "")
            if val.startswith("="):
                val = "1234567890"
            max_len = max(max_len, len(val))
        ws.column_dimensions[col_letter].width = max(min_width, min(max_width, max_len + 4))


def _load_patient_strata(db_path: Path) -> pd.DataFrame:
    conn = sqlite3.connect(db_path)
    try:
        df = pd.read_sql_query(
            """
            SELECT
                p.cohort_id,
                c.condition_label,
                p.age_bracket,
                CASE
                    WHEN COALESCE(t.self_harm_thoughts, 0) = 1 OR COALESCE(t.suicidal_thoughts, 0) = 1
                    THEN 'High-Risk (SH/SI)'
                    ELSE 'Standard'
                END AS risk_flag,
                CASE
                    WHEN t.ever_sought_treatment IS NULL THEN 'Not Collected'
                    WHEN t.ever_sought_treatment = 1 THEN 'Prior Care Seeking'
                    ELSE 'Untreated'
                END AS care_status,
                COUNT(*) AS n_records,
                ROUND(COALESCE(AVG(dq.symptom_burden), 0.0), 2) AS mean_symptom_burden
            FROM patients p
            INNER JOIN conditions c ON p.record_id = c.record_id
            INNER JOIN treatment t ON p.record_id = t.record_id
            INNER JOIN data_quality dq ON p.record_id = dq.record_id
            GROUP BY p.cohort_id, c.condition_label, p.age_bracket, risk_flag, care_status
            ORDER BY p.cohort_id, c.condition_label, p.age_bracket, risk_flag, care_status
            """,
            conn,
        )
    finally:
        conn.close()

    # Append explicit ADNI pending row (0 observed records)
    adni_row = pd.DataFrame([{
        "cohort_id": "ADNI_PENDING_DUA",
        "condition_label": "Cognitive Impairment / ADRD (Pending ADNI)",
        "age_bracket": "65+",
        "risk_flag": "Standard",
        "care_status": "Pending DUA",
        "n_records": 0,
        "mean_symptom_burden": 0.0,
    }])
    df = pd.concat([df, adni_row], ignore_index=True)

    # Create explicit Referral_Profile key for XLOOKUP allocation rules
    def _profile(row) -> str:
        if row["condition_label"] == "No Reported Condition":
            return "No Reported Condition"
        if row["condition_label"] == "Cognitive Impairment / ADRD (Pending ADNI)":
            return "Cognitive Impairment / ADRD (Pending ADNI)"
        if row["risk_flag"] == "High-Risk (SH/SI)" and row["care_status"] == "Untreated":
            return "High-Risk Untreated (SH/SI)"
        if row["condition_label"] == "Self-Reported Prior Diagnosis" and row["care_status"] == "Untreated":
            return "Prior Diagnosis (Untreated)"
        if row["condition_label"] == "Self-Reported Mental Health Issue (No Prior Dx)" and row["care_status"] == "Untreated":
            return "Self-Reported Issue (Untreated)"
        if row["condition_label"] in ("Insomnia", "Sleep Apnea"):
            return row["condition_label"]
        return "Prior Care Seeking / Follow-up"

    df["referral_profile"] = df.apply(_profile, axis=1)
    df.insert(0, "stratum_id", [f"STR_{i + 1:03d}" for i in range(len(df))])
    return df


def build_clinic_capacity_workbook(db_path: Path, out_xlsx: Path) -> dict[str, int]:
    """Generate clinic_capacity_model.xlsx with 4 interactive sheets."""
    strata_df = _load_patient_strata(db_path)
    out_xlsx.parent.mkdir(parents=True, exist_ok=True)

    wb = openpyxl.Workbook()
    ws_in = wb.active
    ws_in.title = "Input_Assumptions"
    ws_pat = wb.create_sheet("Patient_Summary")
    ws_tri = wb.create_sheet("Triage_Model")
    ws_scn = wb.create_sheet("Scenario_Analysis")

    for ws in (ws_in, ws_pat, ws_tri, ws_scn):
        ws.views.sheetView[0].showGridLines = True

    # =========================================================================
    # SHEET 1: Input_Assumptions
    # =========================================================================
    ws_in["A1"] = "NeuroLens Operational Clinic Capacity & Referral Simulator - Input Assumptions"
    ws_in["A1"].font = TITLE_FONT
    ws_in["A2"] = "Note: Observed cohort counts come from neurolens.db (n=10,374); staffing, appointment durations, and referral uptake rates are hypothetical planning parameters (blue cells)."
    ws_in["A2"].font = Font(name="Calibri", size=9, italic=True, color="4B5563")

    ws_in["A4"] = "Global Operating Parameters"
    ws_in["A4"].font = SECTION_FONT
    global_headers = ["Parameter", "Value", "Units / Notes"]
    for idx, h in enumerate(global_headers, start=1):
        ws_in.cell(row=5, column=idx, value=h)
    _style_table_header(ws_in, 5, 1, 3)

    global_params = [
        ("Working Weeks per Month", 4.33, "weeks/month", "0.00"),
        ("Clinical Hours per FTE per Week", 32.0, "hours/week", "0.0"),
        ("Maximum Wait-Time Target", 4.0, "weeks", "0.0"),
        ("Global Referral Multiplier", 1.0, "1.0 = baseline monthly presentation rate", "0.00"),
        ("Global FTE Staffing Multiplier", 1.0, "1.0 = baseline specialist FTEs", "0.00"),
    ]
    for r_off, (pname, pval, pnote, nfmt) in enumerate(global_params, start=6):
        ws_in.cell(row=r_off, column=1, value=pname).border = THIN_BORDER
        c_val = ws_in.cell(row=r_off, column=2, value=pval)
        c_val.font = INPUT_FONT
        c_val.fill = INPUT_FILL
        c_val.number_format = nfmt
        c_val.border = THIN_BORDER
        ws_in.cell(row=r_off, column=3, value=pnote).border = THIN_BORDER

    # Specialist Capacity Lookup Table (Rows 13-18)
    ws_in["A12"] = "Hypothetical Specialist Capacity Assumptions (Lookup Target for XLOOKUP)"
    ws_in["A12"].font = SECTION_FONT
    spec_headers = [
        "Specialist_Type",
        "Baseline_FTE",
        "Clinical_Hrs_Wk",
        "Avg_Appt_Mins",
        "Baseline_Monthly_Slots",
        "Effective_Monthly_Slots",
    ]
    for idx, h in enumerate(spec_headers, start=1):
        ws_in.cell(row=13, column=idx, value=h)
    _style_table_header(ws_in, 13, 1, 6)

    specialists = [
        ("Psychiatry", 1.5, 45),
        ("Clinical Psychology", 2.5, 50),
        ("Behavioral / Primary Care Integration", 2.5, 30),
        ("Sleep Medicine", 0.5, 40),
        ("Memory / Cognitive Clinic (ADNI-Ready)", 1.0, 60),
    ]
    for i, (sname, fte, mins) in enumerate(specialists, start=14):
        ws_in.cell(row=i, column=1, value=sname).border = THIN_BORDER
        c_fte = ws_in.cell(row=i, column=2, value=fte)
        c_fte.font = INPUT_FONT
        c_fte.fill = INPUT_FILL
        c_fte.number_format = "0.00"
        c_fte.border = THIN_BORDER

        c_hrs = ws_in.cell(row=i, column=3, value="=$B$7")
        c_hrs.font = FORMULA_FONT
        c_hrs.number_format = "0.0"
        c_hrs.border = THIN_BORDER

        c_min = ws_in.cell(row=i, column=4, value=mins)
        c_min.font = INPUT_FONT
        c_min.fill = INPUT_FILL
        c_min.number_format = "#,##0"
        c_min.border = THIN_BORDER

        c_base = ws_in.cell(row=i, column=5, value=f"=ROUND((B{i}*C{i}*$B$6*60)/D{i}, 0)")
        c_base.font = FORMULA_FONT
        c_base.number_format = "#,##0"
        c_base.border = THIN_BORDER

        c_eff = ws_in.cell(row=i, column=6, value=f"=ROUND(E{i}*$B$10, 0)")
        c_eff.font = BOLD_FONT
        c_eff.number_format = "#,##0"
        c_eff.border = THIN_BORDER

    # Referral Allocation Rules Table (Rows 21-29)
    ws_in["A20"] = "Condition / Pathway Referral Allocation Rules (Lookup Target for XLOOKUP)"
    ws_in["A20"].font = SECTION_FONT
    rule_headers = [
        "Referral_Profile",
        "Assigned_Specialist",
        "Priority_Tier",
        "Monthly_Referral_Rate",
        "Avg_Visits_Per_Case_Mo",
        "Allocation_Rule_Rationale",
    ]
    for idx, h in enumerate(rule_headers, start=1):
        ws_in.cell(row=21, column=idx, value=h)
    _style_table_header(ws_in, 21, 1, 6)

    rules = [
        ("High-Risk Untreated (SH/SI)", "Psychiatry", "Urgent / Tier 1", 0.25, 2.0, "Untreated self-harm or suicidal ideation routed urgently to Psychiatry"),
        ("Prior Diagnosis (Untreated)", "Psychiatry", "Priority / Tier 2", 0.12, 1.5, "Previously diagnosed untreated cases routed for psychiatric re-engagement"),
        ("Self-Reported Issue (Untreated)", "Clinical Psychology", "Priority / Tier 2", 0.08, 1.4, "Untreated elevated symptom burden routed to psychotherapy/assessment"),
        ("Prior Care Seeking / Follow-up", "Behavioral / Primary Care Integration", "Routine / Tier 3", 0.05, 1.0, "Maintenance / stepped-care check-ins in integrated primary care"),
        ("Insomnia", "Sleep Medicine", "Priority / Tier 2", 0.30, 1.5, "Insomnia referrals routed to Sleep Medicine / CBT-I"),
        ("Sleep Apnea", "Sleep Medicine", "Priority / Tier 2", 0.35, 1.5, "Sleep Apnea evaluations routed to Sleep Medicine"),
        ("Cognitive Impairment / ADRD (Pending ADNI)", "Memory / Cognitive Clinic (ADNI-Ready)", "Priority / Tier 2", 0.20, 1.5, "Placeholder pathway ready when DUA-approved ADNI cohort is loaded"),
        ("No Reported Condition", "Behavioral / Primary Care Integration", "Preventive / Monitor", 0.00, 0.0, "Zero specialty referral demand assigned to asymptomatic baseline"),
    ]
    for i, (prof, spec, prio, rate, visits, rat) in enumerate(rules, start=22):
        ws_in.cell(row=i, column=1, value=prof).border = THIN_BORDER
        ws_in.cell(row=i, column=2, value=spec).border = THIN_BORDER
        ws_in.cell(row=i, column=3, value=prio).border = THIN_BORDER
        c_r = ws_in.cell(row=i, column=4, value=rate)
        c_r.font = INPUT_FONT
        c_r.fill = INPUT_FILL
        c_r.number_format = "0.0%"
        c_r.border = THIN_BORDER

        c_v = ws_in.cell(row=i, column=5, value=visits)
        c_v.font = INPUT_FONT
        c_v.fill = INPUT_FILL
        c_v.number_format = "0.0"
        c_v.border = THIN_BORDER
        ws_in.cell(row=i, column=6, value=rat).border = THIN_BORDER

    ws_in.freeze_panes = "A6"

    # =========================================================================
    # SHEET 2: Patient_Summary (Observed Strata + XLOOKUP + COUNTIFS/SUMIFS KPIs)
    # =========================================================================
    ws_pat["A1"] = "NeuroLens Observed Cohort Summary & Dynamic Referral Allocation"
    ws_pat["A1"].font = TITLE_FONT
    ws_pat["A2"] = "Strata extracted from neurolens.db; specialist routing, priority, and monthly referral counts dynamically linked via XLOOKUP and IF."
    ws_pat["A2"].font = Font(name="Calibri", size=9, italic=True, color="4B5563")

    last_pat_row = 8 + len(strata_df)
    kpi_headers = ["Summary KPI (COUNTIFS / SUMIFS)", "Value", "Notes"]
    for idx, h in enumerate(kpi_headers, start=1):
        ws_pat.cell(row=4, column=idx, value=h)
    _style_table_header(ws_pat, 4, 1, 3)

    kpis = [
        ("Total Observed Cohort Records", f"=SUM(H9:H{last_pat_row})", "GMHL (10,000) + SHL (374) + ADNI Pending (0)", "#,##0"),
        ("Untreated Strata Count (COUNTIFS)", f'=COUNTIFS(F9:F{last_pat_row},"Untreated",H9:H{last_pat_row},">0")', "Strata with untreated records > 0", "#,##0"),
        ("Untreated Cohort Records (SUMIFS)", f'=SUMIFS(H9:H{last_pat_row},F9:F{last_pat_row},"Untreated")', "Observed untreated respondents in GMHL", "#,##0"),
        ("High-Risk Untreated Records (SUMIFS)", f'=SUMIFS(H9:H{last_pat_row},E9:E{last_pat_row},"High-Risk (SH/SI)",F9:F{last_pat_row},"Untreated")', "Untreated with self-harm or suicidal thoughts", "#,##0"),
        ("Total Estimated Monthly Referrals", f"=SUM(M9:M{last_pat_row})", "Allocated monthly referrals across all strata", "#,##0.0"),
    ]
    # Note: Let's place KPIs in rows 5..6? Wait: keep headers at row 8 and data starting row 9?
    # Wait: 5 KPIs take rows 5..9, so let's put the Patient Strata table header at row 11 and data starting row 12!
    for r_off, (kname, kform, knote, nfmt) in enumerate(kpis, start=5):
        ws_pat.cell(row=r_off, column=1, value=kname).border = THIN_BORDER
        c_k = ws_pat.cell(row=r_off, column=2, value=kform)
        c_k.font = BOLD_FONT
        c_k.number_format = nfmt
        c_k.border = THIN_BORDER
        ws_pat.cell(row=r_off, column=3, value=knote).border = THIN_BORDER

    pat_start_header = 11
    pat_start_data = 12
    last_pat_row = pat_start_data + len(strata_df) - 1
    # Fix KPI formulas to point to row 12..last_pat_row
    ws_pat["B5"].value = f"=SUM(H{pat_start_data}:H{last_pat_row})"
    ws_pat["B6"].value = f'=COUNTIFS(F{pat_start_data}:F{last_pat_row},"Untreated",H{pat_start_data}:H{last_pat_row},">0")'
    ws_pat["B7"].value = f'=SUMIFS(H{pat_start_data}:H{last_pat_row},F{pat_start_data}:F{last_pat_row},"Untreated")'
    ws_pat["B8"].value = f'=SUMIFS(H{pat_start_data}:H{last_pat_row},E{pat_start_data}:E{last_pat_row},"High-Risk (SH/SI)",F{pat_start_data}:F{last_pat_row},"Untreated")'
    ws_pat["B9"].value = f"=SUM(M{pat_start_data}:M{last_pat_row})"

    pat_headers = [
        "Stratum_ID",
        "Cohort_ID",
        "Condition_Label",
        "Age_Bracket",
        "Risk_Flag",
        "Care_Status",
        "Referral_Profile",
        "Observed_Records",
        "Mean_Symptom_Burden",
        "Assigned_Specialist",
        "Priority_Tier",
        "Referral_Rate",
        "Est_Monthly_Referrals",
    ]
    for idx, h in enumerate(pat_headers, start=1):
        ws_pat.cell(row=pat_start_header, column=idx, value=h)
    _style_table_header(ws_pat, pat_start_header, 1, len(pat_headers))

    for idx, row in strata_df.iterrows():
        r = pat_start_data + idx
        vals = [
            row["stratum_id"],
            row["cohort_id"],
            row["condition_label"],
            row["age_bracket"],
            row["risk_flag"],
            row["care_status"],
            row["referral_profile"],
            int(row["n_records"]),
            float(row["mean_symptom_burden"]),
        ]
        for c_idx, val in enumerate(vals, start=1):
            cell = ws_pat.cell(row=r, column=c_idx, value=val)
            cell.border = THIN_BORDER
            if c_idx == 8:
                cell.number_format = "#,##0"
            elif c_idx == 9:
                cell.number_format = "0.00"

        c_spec = ws_pat.cell(row=r, column=10, value=f"=_xlfn.XLOOKUP(G{r},Input_Assumptions!$A$22:$A$29,Input_Assumptions!$B$22:$B$29,\"Unmapped\")")
        c_prio = ws_pat.cell(row=r, column=11, value=f"=_xlfn.XLOOKUP(G{r},Input_Assumptions!$A$22:$A$29,Input_Assumptions!$C$22:$C$29,\"Unmapped\")")
        c_rate = ws_pat.cell(row=r, column=12, value=f"=_xlfn.XLOOKUP(G{r},Input_Assumptions!$A$22:$A$29,Input_Assumptions!$D$22:$D$29,0)*Input_Assumptions!$B$9")
        c_refs = ws_pat.cell(row=r, column=13, value=f"=IF(H{r}>0,ROUND(H{r}*L{r},2),0)")
        for cell in (c_spec, c_prio, c_rate, c_refs):
            cell.font = FORMULA_FONT
            cell.border = THIN_BORDER
        c_rate.number_format = "0.0%"
        c_refs.number_format = "#,##0.0"

    ws_pat.freeze_panes = f"A{pat_start_data}"

    # =========================================================================
    # SHEET 3: Triage_Model (Condition Demand + Specialist Capacity & Wait Lists)
    # =========================================================================
    ws_tri["A1"] = "NeuroLens Triage Model - Demand, Capacity Constraints & Waiting-List Estimates"
    ws_tri["A1"].font = TITLE_FONT
    ws_tri["A2"] = "Aggregates Patient_Summary via SUMIFS, COUNTIFS, XLOOKUP, and IF to identify specialist bottlenecks and wait-time breaches."
    ws_tri["A2"].font = Font(name="Calibri", size=9, italic=True, color="4B5563")

    # Section 1: Condition / Profile-wise Referral Demand (Rows 5..13)
    ws_tri["A4"] = "1. Condition / Referral-Profile Monthly Demand"
    ws_tri["A4"].font = SECTION_FONT
    cond_headers = [
        "Referral_Profile",
        "Strata_Count",
        "Observed_Records",
        "Assigned_Specialist",
        "Priority_Tier",
        "Monthly_Referrals",
        "Visits_Per_Case_Mo",
        "Monthly_Appt_Demand",
    ]
    for idx, h in enumerate(cond_headers, start=1):
        ws_tri.cell(row=5, column=idx, value=h)
    _style_table_header(ws_tri, 5, 1, len(cond_headers))

    for i, (prof, _, _, _, _, _) in enumerate(rules, start=6):
        ws_tri.cell(row=i, column=1, value=f"=Input_Assumptions!A{16 + i}").border = THIN_BORDER
        c_cnt = ws_tri.cell(row=i, column=2, value=f"=COUNTIFS(Patient_Summary!$G${pat_start_data}:$G${last_pat_row},A{i})")
        c_obs = ws_tri.cell(row=i, column=3, value=f"=SUMIFS(Patient_Summary!$H${pat_start_data}:$H${last_pat_row},Patient_Summary!$G${pat_start_data}:$G${last_pat_row},A{i})")
        c_sp = ws_tri.cell(row=i, column=4, value=f"=_xlfn.XLOOKUP(A{i},Input_Assumptions!$A$22:$A$29,Input_Assumptions!$B$22:$B$29,\"Unmapped\")")
        c_pr = ws_tri.cell(row=i, column=5, value=f"=_xlfn.XLOOKUP(A{i},Input_Assumptions!$A$22:$A$29,Input_Assumptions!$C$22:$C$29,\"Unmapped\")")
        c_ref = ws_tri.cell(row=i, column=6, value=f"=SUMIFS(Patient_Summary!$M${pat_start_data}:$M${last_pat_row},Patient_Summary!$G${pat_start_data}:$G${last_pat_row},A{i})")
        c_vis = ws_tri.cell(row=i, column=7, value=f"=_xlfn.XLOOKUP(A{i},Input_Assumptions!$A$22:$A$29,Input_Assumptions!$E$22:$E$29,0)")
        c_dem = ws_tri.cell(row=i, column=8, value=f"=ROUND(F{i}*G{i},1)")
        for cell in (c_cnt, c_obs, c_sp, c_pr, c_ref, c_vis, c_dem):
            cell.font = FORMULA_FONT
            cell.border = THIN_BORDER
        c_cnt.number_format = "#,##0"
        c_obs.number_format = "#,##0"
        c_ref.number_format = "#,##0.0"
        c_vis.number_format = "0.0"
        c_dem.number_format = "#,##0.0"

    # Total row at row 14
    ws_tri.cell(row=14, column=1, value="TOTAL").font = BOLD_FONT
    ws_tri.cell(row=14, column=1).border = THIN_BORDER
    for col_idx, nfmt in [(2, "#,##0"), (3, "#,##0"), (6, "#,##0.0"), (8, "#,##0.0")]:
        col_let = get_column_letter(col_idx)
        c = ws_tri.cell(row=14, column=col_idx, value=f"=SUM({col_let}6:{col_let}13)")
        c.font = BOLD_FONT
        c.number_format = nfmt
        c.border = THIN_BORDER
    for col_idx in (4, 5, 7):
        ws_tri.cell(row=14, column=col_idx, value="").border = THIN_BORDER

    # Section 2: Specialist Capacity, Constraints & Waiting-List Estimates (Rows 17..23)
    ws_tri["A16"] = "2. Specialist Capacity Constraints & Waiting-List Estimates"
    ws_tri["A16"].font = SECTION_FONT
    cap_headers = [
        "Specialist_Type",
        "Effective_FTE",
        "Monthly_Slot_Capacity",
        "Monthly_Referrals",
        "Monthly_Appt_Demand",
        "Utilization_Pct",
        "Capacity_Status",
        "Unmet_Monthly_Appts",
        "Est_Waiting_List_Patients",
        "Est_Wait_Time_Weeks",
        "Wait_Target_Status",
    ]
    for idx, h in enumerate(cap_headers, start=1):
        ws_tri.cell(row=17, column=idx, value=h)
    _style_table_header(ws_tri, 17, 1, len(cap_headers))

    for i, (sname, _, _) in enumerate(specialists, start=18):
        in_row = 14 + (i - 18)
        ws_tri.cell(row=i, column=1, value=f"=Input_Assumptions!A{in_row}").border = THIN_BORDER
        c_fte = ws_tri.cell(row=i, column=2, value=f"=_xlfn.XLOOKUP(A{i},Input_Assumptions!$A$14:$A$18,Input_Assumptions!$B$14:$B$18,0)*Input_Assumptions!$B$10")
        c_cap = ws_tri.cell(row=i, column=3, value=f"=_xlfn.XLOOKUP(A{i},Input_Assumptions!$A$14:$A$18,Input_Assumptions!$F$14:$F$18,0)")
        c_ref = ws_tri.cell(row=i, column=4, value=f"=SUMIFS($F$6:$F$13,$D$6:$D$13,A{i})")
        c_dem = ws_tri.cell(row=i, column=5, value=f"=SUMIFS($H$6:$H$13,$D$6:$D$13,A{i})")
        c_ut = ws_tri.cell(row=i, column=6, value=f"=IF(C{i}>0,E{i}/C{i},0)")
        c_st = ws_tri.cell(row=i, column=7, value=f'=IF(F{i}>1,"OVER CAPACITY",IF(F{i}>=0.85,"NEAR CAPACITY","WITHIN CAPACITY"))')
        c_un = ws_tri.cell(row=i, column=8, value=f"=MAX(0,E{i}-C{i})")
        c_wl = ws_tri.cell(row=i, column=9, value=f"=IF(D{i}>0,ROUND(H{i}/(E{i}/D{i}),1),0)")
        c_wt = ws_tri.cell(row=i, column=10, value=f"=IF(C{i}>0,ROUND((H{i}/C{i})*Input_Assumptions!$B$6,2),0)")
        c_tg = ws_tri.cell(row=i, column=11, value=f'=IF(J{i}>Input_Assumptions!$B$8,"BREACH (>Target)","OK")')

        for cell in (c_fte, c_cap, c_ref, c_dem, c_ut, c_st, c_un, c_wl, c_wt, c_tg):
            cell.font = FORMULA_FONT
            cell.border = THIN_BORDER
        c_fte.number_format = "0.00"
        c_cap.number_format = "#,##0"
        c_ref.number_format = "#,##0.0"
        c_dem.number_format = "#,##0.0"
        c_ut.number_format = "0.0%"
        c_un.number_format = "#,##0.0"
        c_wl.number_format = "#,##0.0"
        c_wt.number_format = "0.00"

    # System Total row 23
    ws_tri.cell(row=23, column=1, value="SYSTEM TOTAL").font = BOLD_FONT
    ws_tri.cell(row=23, column=1).border = THIN_BORDER
    for col_idx, nfmt in [(2, "0.00"), (3, "#,##0"), (4, "#,##0.0"), (5, "#,##0.0"), (8, "#,##0.0"), (9, "#,##0.0")]:
        col_let = get_column_letter(col_idx)
        c = ws_tri.cell(row=23, column=col_idx, value=f"=SUM({col_let}18:{col_let}22)")
        c.font = BOLD_FONT
        c.number_format = nfmt
        c.border = THIN_BORDER
    c_tot_ut = ws_tri.cell(row=23, column=6, value="=IF(C23>0,E23/C23,0)")
    c_tot_ut.font = BOLD_FONT
    c_tot_ut.number_format = "0.0%"
    c_tot_ut.border = THIN_BORDER
    c_tot_st = ws_tri.cell(row=23, column=7, value='=IF(H23>0,"BOTTLENECK PRESENT","ALL WITHIN CAPACITY")')
    c_tot_st.font = BOLD_FONT
    c_tot_st.border = THIN_BORDER
    c_tot_wt = ws_tri.cell(row=23, column=10, value="=IF(C23>0,ROUND((H23/C23)*Input_Assumptions!$B$6,2),0)")
    c_tot_wt.font = BOLD_FONT
    c_tot_wt.number_format = "0.00"
    c_tot_wt.border = THIN_BORDER
    c_tot_tg = ws_tri.cell(row=23, column=11, value='=IF(J23>Input_Assumptions!$B$8,"BREACH (>Target)","OK")')
    c_tot_tg.font = BOLD_FONT
    c_tot_tg.border = THIN_BORDER

    # Chart on Triage_Model
    chart1 = BarChart()
    chart1.type = "col"
    chart1.grouping = "clustered"
    chart1.title = "Monthly Capacity vs. Appointment Demand by Specialist"
    chart1.y_axis.title = "Appointments / Slots per Month"
    data_ref1 = Reference(ws_tri, min_col=3, max_col=3, min_row=17, max_row=22)
    data_ref2 = Reference(ws_tri, min_col=5, max_col=5, min_row=17, max_row=22)
    cats_ref = Reference(ws_tri, min_col=1, min_row=18, max_row=22)
    chart1.add_data(data_ref1, titles_from_data=True)
    chart1.add_data(data_ref2, titles_from_data=True)
    chart1.set_categories(cats_ref)
    chart1.width = 18
    chart1.height = 9
    ws_tri.add_chart(chart1, "A25")

    ws_tri.freeze_panes = "A6"

    # =========================================================================
    # SHEET 4: Scenario_Analysis (Baseline vs Alternatives + 2-Way Sensitivity)
    # =========================================================================
    ws_scn["A1"] = "NeuroLens Operational Scenario & Two-Way Sensitivity Analysis"
    ws_scn["A1"].font = TITLE_FONT
    ws_scn["A2"] = "Compares Baseline staffing against expansion, stepped-care telehealth diversion, and high-demand surge scenarios plus 2-way sensitivity grids."
    ws_scn["A2"].font = Font(name="Calibri", size=9, italic=True, color="4B5563")

    ws_scn["A4"] = "1. Baseline vs. Alternative Capacity Scenarios"
    ws_scn["A4"].font = SECTION_FONT
    scn_headers = [
        "Scenario_Name",
        "Demand_Multiplier",
        "Capacity_Multiplier",
        "ADNI_Surge_Appts",
        "Monthly_Appt_Demand",
        "Monthly_Slot_Capacity",
        "System_Utilization_Pct",
        "Est_Unmet_Appts",
        "Est_Avg_Wait_Weeks",
        "Operational_Status",
    ]
    for idx, h in enumerate(scn_headers, start=1):
        ws_scn.cell(row=5, column=idx, value=h)
    _style_table_header(ws_scn, 5, 1, len(scn_headers))

    scenarios = [
        ("Baseline (Current Assumptions)", 1.00, 1.00, 0),
        ("Scenario A: +25% Specialist FTE Expansion", 1.00, 1.25, 0),
        ("Scenario B: Stepped-Care Telehealth (-15% Appt Time / +15% Eff. Cap)", 0.90, 1.15, 0),
        ("Scenario C: +35% Demand Surge + ADNI Launch (+120 Appts)", 1.35, 1.00, 120),
        ("Scenario D: Combined Expansion + Stepped-Care (+25% Cap, -10% Demand)", 0.90, 1.25, 60),
    ]
    for i, (sname, d_mult, c_mult, surge) in enumerate(scenarios, start=6):
        ws_scn.cell(row=i, column=1, value=sname).border = THIN_BORDER
        c_dm = ws_scn.cell(row=i, column=2, value=d_mult)
        c_cm = ws_scn.cell(row=i, column=3, value=c_mult)
        c_sg = ws_scn.cell(row=i, column=4, value=surge)
        for cell, nfmt in [(c_dm, "0.00"), (c_cm, "0.00"), (c_sg, "#,##0")]:
            cell.font = INPUT_FONT
            cell.fill = INPUT_FILL
            cell.number_format = nfmt
            cell.border = THIN_BORDER

        c_dem = ws_scn.cell(row=i, column=5, value=f"=ROUND(Triage_Model!$E$23*B{i}+D{i},1)")
        c_cap = ws_scn.cell(row=i, column=6, value=f"=ROUND(Triage_Model!$C$23*C{i},0)")
        c_ut = ws_scn.cell(row=i, column=7, value=f"=IF(F{i}>0,E{i}/F{i},0)")
        c_un = ws_scn.cell(
            row=i,
            column=8,
            value=(
                f"=ROUND(MAX(0,Triage_Model!$E$18*B{i}-Triage_Model!$C$18*C{i})"
                f"+MAX(0,Triage_Model!$E$19*B{i}-Triage_Model!$C$19*C{i})"
                f"+MAX(0,Triage_Model!$E$20*B{i}-Triage_Model!$C$20*C{i})"
                f"+MAX(0,Triage_Model!$E$21*B{i}-Triage_Model!$C$21*C{i})"
                f"+MAX(0,Triage_Model!$E$22*B{i}+D{i}-Triage_Model!$C$22*C{i}),1)"
            ),
        )
        c_wt = ws_scn.cell(row=i, column=9, value=f"=IF(F{i}>0,ROUND((H{i}/F{i})*Input_Assumptions!$B$6,2),0)")
        c_st = ws_scn.cell(row=i, column=10, value=f'=IF(I{i}>Input_Assumptions!$B$8,"CAPACITY BREACH",IF(H{i}>0,"BOTTLENECK PRESENT",IF(G{i}>=0.85,"TIGHT CAPACITY","SUSTAINABLE")))')
        for cell in (c_dem, c_cap, c_ut, c_un, c_wt, c_st):
            cell.font = FORMULA_FONT
            cell.border = THIN_BORDER
        c_dem.number_format = "#,##0.0"
        c_cap.number_format = "#,##0"
        c_ut.number_format = "0.0%"
        c_un.number_format = "#,##0.0"
        c_wt.number_format = "0.00"

    # Section 2: Two-Way Sensitivity Table (Unmet Appointments)
    ws_scn["A13"] = "2a. Two-Way Sensitivity Table: Unmet Monthly Appointments (Demand Multiplier x Capacity Multiplier)"
    ws_scn["A13"].font = SECTION_FONT
    cap_mults = [0.75, 1.00, 1.25, 1.50, 1.75]
    dem_mults = [0.75, 0.90, 1.00, 1.25, 1.50]

    ws_scn.cell(row=14, column=1, value="Demand Mult \\ Cap Mult")
    for j, cm in enumerate(cap_mults, start=2):
        c = ws_scn.cell(row=14, column=j, value=cm)
        c.number_format = "0.00x"
    _style_table_header(ws_scn, 14, 1, 6)

    for r_off, dm in enumerate(dem_mults, start=15):
        c_row_hdr = ws_scn.cell(row=r_off, column=1, value=dm)
        c_row_hdr.font = BOLD_FONT
        c_row_hdr.fill = SUBHEADER_FILL
        c_row_hdr.number_format = "0.00x"
        c_row_hdr.border = THIN_BORDER
        for j in range(2, 7):
            col_let = get_column_letter(j)
            cell = ws_scn.cell(
                row=r_off,
                column=j,
                value=f"=MAX(0,ROUND(Triage_Model!$E$23*$A{r_off}-Triage_Model!$C$23*{col_let}$14,1))",
            )
            cell.font = FORMULA_FONT
            cell.number_format = "#,##0.0"
            cell.border = THIN_BORDER

    # Section 2b: Two-Way Sensitivity Table (System Utilization %)
    ws_scn["A22"] = "2b. Two-Way Sensitivity Table: System Utilization % (Demand Multiplier x Capacity Multiplier)"
    ws_scn["A22"].font = SECTION_FONT
    ws_scn.cell(row=23, column=1, value="Demand Mult \\ Cap Mult")
    for j, cm in enumerate(cap_mults, start=2):
        c = ws_scn.cell(row=23, column=j, value=cm)
        c.number_format = "0.00x"
    _style_table_header(ws_scn, 23, 1, 6)

    for r_off, dm in enumerate(dem_mults, start=24):
        c_row_hdr = ws_scn.cell(row=r_off, column=1, value=dm)
        c_row_hdr.font = BOLD_FONT
        c_row_hdr.fill = SUBHEADER_FILL
        c_row_hdr.number_format = "0.00x"
        c_row_hdr.border = THIN_BORDER
        for j in range(2, 7):
            col_let = get_column_letter(j)
            cell = ws_scn.cell(
                row=r_off,
                column=j,
                value=f"=IF(Triage_Model!$C$23*{col_let}$23>0,(Triage_Model!$E$23*$A{r_off})/(Triage_Model!$C$23*{col_let}$23),0)",
            )
            cell.font = FORMULA_FONT
            cell.number_format = "0.0%"
            cell.border = THIN_BORDER

    # Scenario chart
    chart2 = BarChart()
    chart2.type = "col"
    chart2.grouping = "clustered"
    chart2.title = "Scenario Comparison: Monthly Demand vs. Capacity"
    chart2.y_axis.title = "Appointments / Slots"
    c2_d = Reference(ws_scn, min_col=5, max_col=6, min_row=5, max_row=10)
    c2_cats = Reference(ws_scn, min_col=1, min_row=6, max_row=10)
    chart2.add_data(c2_d, titles_from_data=True)
    chart2.set_categories(c2_cats)
    chart2.width = 18
    chart2.height = 9
    ws_scn.add_chart(chart2, "H13")

    for ws in (ws_in, ws_pat, ws_tri, ws_scn):
        _auto_fit_columns(ws)
    ws_in.column_dimensions["F"].width = 68
    ws_pat.column_dimensions["J"].width = 38
    ws_tri.column_dimensions["D"].width = 38
    ws_scn.column_dimensions["A"].width = 62

    wb.save(out_xlsx)
    return {
        "strata_rows": len(strata_df),
        "total_observed_records": int(strata_df["n_records"].sum()),
    }
