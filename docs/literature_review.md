# NeuroLens Literature Review

**Scope:** Targeted synthesis of peer-reviewed literature indexed in **PubMed** (NCBI E-utilities) and **OpenAlex** (scholarly citation index) across the seven methodological and clinical domains underpinning NeuroLens.

---

## 1. Transdiagnostic Mental Health Assessment

### Key Literature Findings
- **Shift from categorical nosology to dimensional hierarchies:** Traditional DSM/ICD categories exhibit high diagnostic heterogeneity and arbitrary thresholds. Kotov et al. (2017) introduced the **Hierarchical Taxonomy of Psychopathology (HiTOP)**, organizing symptoms empirically from narrow symptom components up through spectra (e.g., internalizing, externalizing, thought disorder) to a general psychopathology dimension ([DOI: 10.1037/abn0000258](https://doi.org/10.1037/abn0000258)).
- **The $p$ factor and shared vulnerability:** Caspi & Moffitt (2018) synthesized evidence for a general $p$ factor capturing shared liability across psychiatric conditions ([DOI: 10.1176/appi.ajp.2018.17121383](https://doi.org/10.1176/appi.ajp.2018.17121383)), while Dalgleish et al. (2020) reviewed transdiagnostic clinical mechanisms and interventions across mood, anxiety, and related disorders ([DOI: 10.1037/ccp0000482](https://doi.org/10.1037/ccp0000482)).
- **Bridging clinical dimensions and neurobiology:** Michelini et al. (2021) mapped HiTOP's psychometrically derived symptom dimensions onto NIMH's **Research Domain Criteria (RDoC)** biobehavioral systems ([PMID: 33798996](https://pubmed.ncbi.nlm.nih.gov/33798996/)).
- **Sleep as a core transdiagnostic mechanism:** Hyndych et al. (2025) reviewed bidirectional interactions between sleep disturbances (insomnia, hypersomnia, circadian misalignment) and psychiatric disorders across depression, bipolar disorder, anxiety, PTSD, schizophrenia, ADHD, and substance use, linking circadian, monoaminergic/GABAergic, and prefrontal-amygdala circuitry ([PMID: 41662130](https://pubmed.ncbi.nlm.nih.gov/41662130/)).

### Implications for NeuroLens
- Rather than modeling single disorders in isolation, `src/analytics/` should extract shared symptom dimensions (affective distress, sleep disruption, cognitive difficulty, somatic fatigue) across `mental_health.csv` and `Sleep_health_and_lifestyle_dataset.csv`.

---

## 2. Symptom Overlap and Comorbidity

### Key Literature Findings
- **Network conceptualization of comorbidity:** Borsboom et al. (2011) demonstrated that DSM-IV symptom overlap forms a small-world network in which inter-disorder symptom distances predict empirical comorbidity rates ([PMID: 22114671](https://pubmed.ncbi.nlm.nih.gov/22114671/)).
- **Network estimation and stability:** Epskamp, Borsboom & Fried (2017) established bootstrap stability and edge-weight accuracy standards for psychological symptom networks ([DOI: 10.3758/s13428-017-0862-1](https://doi.org/10.3758/s13428-017-0862-1)).
- **Bridge symptoms:** Jones, Ma & McNally (2021) formalized *bridge centrality* metrics (bridge strength, bridge betweenness, bridge closeness, bridge expected influence) to identify symptoms that transmit activation between disorder clusters ([PMID: 31179765](https://pubmed.ncbi.nlm.nih.gov/31179765/)).
- **Empirical sleep–mood–anxiety bridges:** In a network analysis of 7,113 nurses, Chen et al. (2025) found that *insomnia* and *sleep disturbance* served as the primary bridge symptoms linking poor sleep quality, anxiety, and depression ([PMID: 40499830](https://pubmed.ncbi.nlm.nih.gov/40499830/)).

### Implications for NeuroLens
- `sql/comorbidity.sql`, `notebooks/04_sql_analysis.ipynb`, and `notebooks/05_statistical_testing.ipynb` should quantify symptom co-occurrence matrices across `Feeling_Sad_Down`, `Anxious_Nervous`, `Sleep_Trouble`, `Fatigue`, `Concentration_Difficulty`, and `Sleep Disorder`, highlighting sleep disturbance and fatigue as bridge candidates.

---

## 3. Clinical Measurement Harmonization

### Key Literature Findings
- **IRT-based scale construction and crosswalks:** Kessler et al. (2002) used Item Response Theory (IRT) to calibrate short psychological distress screening scales (K10/K6) for population surveillance ([PMID: 12214795](https://pubmed.ncbi.nlm.nih.gov/12214795/)). Cheng et al. (2021) combined IRT calibration and equipercentile linking on anchor items to build a DSM-IV to DSM-5 PTSD score crosswalk ([PMID: 34091976](https://pubmed.ncbi.nlm.nih.gov/34091976/)).
- **Limits of naive semantic matching:** Gatz et al. (2015) showed that rational/semantic item matching across aging cohorts can underperform empirical IRT linking when instruments differ in item difficulty or response scales ([PMID: 26524232](https://pubmed.ncbi.nlm.nih.gov/26524232/)).
- **Integrative Data Analysis (IDA) and MNLFA:** Zhao et al. (2023) provided a tutorial using Moderated Nonlinear Factor Analysis (MNLFA) to harmonize heterogeneous depression items (SCL-90-R, PHQ-9, WHOQOL) across longitudinal studies ([PMID: 35798992](https://pubmed.ncbi.nlm.nih.gov/35798992/)).
- **Cross-population and cross-national invariance:** Tang et al. (2022) showed that published BSI-to-PROMIS crosswalks require independent validation in demographically distinct samples ([PMID: 36441806](https://pubmed.ncbi.nlm.nih.gov/36441806/)). Yu et al. (2025) demonstrated cross-national Differential Item Functioning (DIF) testing across six HCAP countries (China, England, India, Mexico, South Africa, United States) before pooling CES-D scores ([PMID: 39642944](https://pubmed.ncbi.nlm.nih.gov/39642944/)).

### Implications for NeuroLens
- `src/harmonization/` should implement explicit schema crosswalks and documented normalization rules (e.g., standardizing sleep duration, stress scales, physical activity, and categorical disorder flags across datasets), plus subgroup invariance/distribution checks by country, age, and gender before pooling.

---

## 4. Missing Data in Mental Health Research

### Key Literature Findings
- **Bias from deletion and single imputation:** Croy & Novins (2005) demonstrated that complete-case deletion biases psychiatric estimates and single mean imputation artificially narrows standard errors, inflating Type I error ([PMID: 16292114](https://pubmed.ncbi.nlm.nih.gov/16292114/)).
- **Auxiliary variables and real-world MAR/MNAR diagnostics:** Graham (2009) emphasized including auxiliary variables correlated with missingness and outcomes in Multiple Imputation (MI) and Maximum Likelihood models, alongside attrition diagnostics ([PMID: 18652544](https://pubmed.ncbi.nlm.nih.gov/18652544/)).
- **MICE best practices:** Azur et al. (2011) ([PMID: 21499542](https://pubmed.ncbi.nlm.nih.gov/21499542/)) and White, Royston & Wood (2011) ([PMID: 21225900](https://pubmed.ncbi.nlm.nih.gov/21225900/)) detailed Multivariate Imputation by Chained Equations (MICE) specifications for mixed categorical/skewed psychiatric variables, imputation count selection, and pooling diagnostics.
- **Longitudinal attrition and sensitivity checks:** Biering, Hjollund & Frydenberg (2015) outlined MI strategies for repeated patient-reported mental health outcomes under heavy attrition and $\delta$-sensitivity checks for departures from Missing at Random (MAR) ([PMID: 25653557](https://pubmed.ncbi.nlm.nih.gov/25653557/)). Jabir et al. (2024) meta-analyzed high differential attrition in digital mental health trials ([PMID: 38412023](https://pubmed.ncbi.nlm.nih.gov/38412023/)).

### Implications for NeuroLens
- `notebooks/01_dataset_audit.ipynb` and `src/validation/` must profile missingness mechanisms (including structural `"None"` vs. true missing labels such as `Sleep Disorder` in `Sleep_health_and_lifestyle_dataset.csv`), preserve missingness indicators, and prefer MICE + sensitivity analyses over naive listwise deletion in modeling steps.

---

## 5. Longitudinal Cognitive Decline

### Key Literature Findings
- **Biological staging frameworks:** Jack et al. (2018, 2024) established and updated the NIA-AA / Alzheimer's Association biological research criteria distinguishing amyloid ($\text{A}$), tau ($\text{T}$), and neurodegeneration ($\text{N}$) biomarkers alongside clinical staging ([DOI: 10.1016/j.jalz.2018.02.018](https://doi.org/10.1016/j.jalz.2018.02.018); [DOI: 10.1002/alz.13859](https://doi.org/10.1002/alz.13859)).
- **Nonlinear biomarker-atrophy trajectories in ADNI:** Insel et al. (2015) applied mixed-effects piecewise-linear splines to longitudinal ADNI MRI and CSF $\text{A}\beta$ data, identifying nonlinear acceleration points during the transition to amyloid positivity ([PMID: 25499535](https://pubmed.ncbi.nlm.nih.gov/25499535/)).
- **Fluid biomarkers and individualized MCI prognosis:** Mattsson et al. (2016) linked plasma tau to longitudinal cognitive decline and brain atrophy in ADNI ([PMID: 27694257](https://pubmed.ncbi.nlm.nih.gov/27694257/)). Cullen et al. (2021) combined plasma P-tau181 and neurofilament light (NfL) in BioFINDER and ADNI MCI cohorts to predict 4-year conversion to AD dementia ($\text{AUC} = 0.88$), outperforming baseline demographic and cognitive models ([PMID: 37117993](https://pubmed.ncbi.nlm.nih.gov/37117993/)).
- **Accelerated brain aging and informant discordance:** Ly et al. (2024) demonstrated faster longitudinal MRI-derived brain-age slopes in MCI and AD compared with healthy controls in ADNI ([PMID: 39503045](https://pubmed.ncbi.nlm.nih.gov/39503045/)). Aaronson et al. (2025) analyzed 921 ADNI participant-study partner dyads and showed that discordance between self- and informant-reported Everyday Cognition (ECog) scores relates to MCI diagnosis ([PMID: 40249614](https://pubmed.ncbi.nlm.nih.gov/40249614/)).

### Implications for NeuroLens
- When ADNI tables are added under `datasets/raw/adni/`, `sql/age_analysis.sql` and longitudinal notebooks should model visit-level trajectories using mixed-effects / spline approaches and account for self- vs. informant-report discordance rather than relying solely on baseline cross-sections.

---

## 6. Healthcare Access Disparities

### Key Literature Findings
- **Global socioeconomic treatment gap:** Using WHO World Mental Health (WMH) survey data ($N = 16{,}753$ with 12-month DSM-IV disorders across 25 countries), Evans-Lacko et al. (2018) found that only 13.7% of cases in lower-middle-income, 22.0% in upper-middle-income, and 36.8% in high-income countries received treatment, with higher SES and education strongly predicting specialty mental health care ([PMID: 29173244](https://pubmed.ncbi.nlm.nih.gov/29173244/)).
- **Workforce shortages and rural/structural barriers:** Ndetei & Nyamai (2020) documented severe psychiatric workforce deficits in LMICs relative to common mental disorder prevalence ([PMID: 31512937](https://pubmed.ncbi.nlm.nih.gov/31512937/)). Myers (2019) reviewed telehealth as a lever for rural mental health disparities alongside broadband, reimbursement, and licensure barriers ([PMID: 30508400](https://pubmed.ncbi.nlm.nih.gov/30508400/)).
- **Minority, language, and compounded inequities:** Taylor (2022) examined historical and pandemic-era structural stressors driving mental health disparities among Black Americans ([PMID: 37424624](https://pubmed.ncbi.nlm.nih.gov/37424624/)). Twersky et al. (2024) synthesized 137 quantitative studies showing consistently poorer healthcare access and outcomes for adults with Limited English Proficiency (LEP) ([PMID: 38338249](https://pubmed.ncbi.nlm.nih.gov/38338249/)).

### Implications for NeuroLens
- `mental_health.csv` contains `Country`, `Income_Level`, `Employment_Status`, `Company_Mental_Health_Support`, `Previously_Diagnosed`, `Ever_Sought_Treatment`, `On_Therapy_Now`, `On_Medication`, and `Has_Mental_Health_Issue`. `sql/treatment_gaps.sql` should directly stratify unmet need (`Has_Mental_Health_Issue` without `Ever_Sought_Treatment` / `On_Therapy_Now` / `On_Medication`) by country and income level.

---

## 7. Digital Phenotyping and Fairness

### Key Literature Findings
- **Clinical potential vs. implementation gaps:** Huckvale, Venkatesh & Christensen (2019) outlined quality, safety, and clinical-purpose requirements for passive smartphone digital phenotyping in psychiatry ([PMID: 31508498](https://pubmed.ncbi.nlm.nih.gov/31508498/)). Torous et al. (2025) reviewed evolving digital mental health tools (apps, passive sensing, VR, generative AI) and emphasized rigorous evaluation and implementation science ([PMID: 40371757](https://pubmed.ncbi.nlm.nih.gov/40371757/)).
- **Noisy/missing passive sensing streams:** Sükei et al. (2021) highlighted high missingness and noise in passively sensed mobile/wearable behavioral streams when predicting emotional states ([PMID: 33749612](https://pubmed.ncbi.nlm.nih.gov/33749612/)).
- **Ethics, equity, and bias mitigation:** In a Delphi consensus study, Martinez-Martin, Greely & Cho (2021) identified equity, consent, privacy, and disparate impact across marginalized groups as central governance risks in digital phenotyping ([PMID: 34319252](https://pubmed.ncbi.nlm.nih.gov/34319252/)). Shen et al. (2022) proposed an explicit Ethics Checklist requiring researchers to justify sampling representativeness, subgroup fairness, and ELSI choices ([PMID: 35138261](https://pubmed.ncbi.nlm.nih.gov/35138261/)).

### Implications for NeuroLens
- Any predictive models built on lifestyle, digital-use (`Screen_Time_Hours_Day`, `Social_Media_Hours_Day`), or sleep/activity features should audit subgroup error rates and calibration across `Age`, `Gender`, `Country`, and `Income_Level` in `src/validation/` and `notebooks/05_statistical_testing.ipynb` rather than reporting aggregate metrics alone.

---

## Summary Matrix: Literature to NeuroLens Modules

| Theme | Key Methodological Takeaway | NeuroLens Target Modules |
| --- | --- | --- |
| Transdiagnostic assessment | Model dimensional spectra & sleep/stress mechanisms | `src/analytics/`, `notebooks/04_exploratory_analysis.ipynb` |
| Symptom overlap & comorbidity | Quantify co-occurrence & bridge symptoms (e.g., sleep) | `sql/comorbidity.sql`, `notebooks/03_sql_analysis.ipynb` |
| Measurement harmonization | Crosswalk scales & check demographic/cross-country invariance | `src/harmonization/`, `notebooks/02_pyspark_etl.ipynb` |
| Missing data | Audit missingness; avoid naive deletion/mean fill; use MI + sensitivity | `notebooks/01_dataset_audit.ipynb`, `src/preprocessing/`, `src/validation/` |
| Longitudinal cognitive decline | Model nonlinear/mixed-effects trajectories & dyad discordance | `sql/age_analysis.sql`, ADNI notebooks |
| Healthcare access disparities | Stratify treatment gaps by country, income, and support access | `sql/treatment_gaps.sql`, `excel/clinic_capacity_model.xlsx` |
| Digital phenotyping & fairness | Audit subgroup performance & digital-access bias explicitly | `src/validation/`, `notebooks/05_statistical_testing.ipynb` |
