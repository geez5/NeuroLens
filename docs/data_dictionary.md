# NeuroLens Data Dictionary

Generated from [data_dictionary.csv](../data/metadata/data_dictionary.csv) (64 columns across collected datasets).

## `global_mental_health_and_lifestyle` (51 columns)

| Column | Dtype | Domain | Measurement Type | Nulls | Literal `'None'` | Unique | Range / Sample Values | Harmonization Notes |
| --- | --- | --- | --- | ---: | ---: | ---: | --- | --- |
| `Age` | `int64` | Demographic | Demographic | 0 | 0 | 57 | 18 to 75 (mean=34.95) | Integer years (18-75); harmonizable directly with Sleep dataset Age |
| `Gender` | `str` | Demographic | Demographic | 0 | 0 | 4 | Male, Female, Non-binary, Prefer not to say | 4 categories (Female, Male, Non-binary, Prefer not to say) |
| `Country` | `str` | Demographic | Demographic | 0 | 0 | 6 | USA, India, Other, Germany, UK | 6 buckets (USA, India, Other, UK, Brazil, Germany) |
| `Education` | `str` | Demographic | Socioeconomic | 0 | 0 | 5 | Some College, Bachelor, High School, Master, PhD | Ordinal 5 levels (High School to PhD) |
| `Marital_Status` | `str` | Demographic | Demographic | 0 | 0 | 4 | Single, Married, Divorced, Widowed | 4 categories |
| `Income_Level` | `str` | Socioeconomic | Socioeconomic | 0 | 0 | 3 | Middle, Low, High | 3-tier ordinal (Low, Middle, High) |
| `Employment_Status` | `str` | Socioeconomic | Socioeconomic | 0 | 0 | 5 | Full-time, Unemployed, Student, Part-time, Self-employed | 5 categories |
| `Work_Hours_Per_Week` | `int64` | Work & Stress | Lifestyle / Exposure | 0 | 0 | 68 | 0 to 74 (mean=39.66) | Numeric 0-74 hrs/week |
| `Remote_Work` | `str` | Work & Stress | Lifestyle / Exposure | 0 | 0 | 3 | No, Hybrid, Yes | No / Hybrid / Yes |
| `Job_Satisfaction` | `int64` | Work & Stress | Self-Reported Rating | 0 | 0 | 10 | 1 to 10 (mean=5.50) | 1-10 ordinal scale |
| `Work_Stress_Level` | `int64` | Work & Stress | Self-Reported Rating | 0 | 0 | 10 | 1 to 10 (mean=5.49) | 1-10 ordinal; harmonizable to 0-1 normalized stress |
| `Work_Life_Balance` | `int64` | Work & Stress | Self-Reported Rating | 0 | 0 | 10 | 1 to 10 (mean=5.49) | 1-10 ordinal scale |
| `Ever_Bullied_At_Work` | `int64` | Work & Stress | Self-Reported Exposure | 0 | 0 | 2 | 0 to 1 (mean=0.25) | Binary 0/1 flag |
| `Company_Mental_Health_Support` | `str` | Healthcare Access | Structural Access Indicator | 0 | 0 | 3 | No, Not sure, Yes | No / Not sure / Yes |
| `Exercise_Per_Week` | `str` | Lifestyle & Digital | Lifestyle / Exposure | 0 | 0 | 4 | 1-2 times, 3-4 times, Never, 5+ times | Ordinal frequency bucket (Never, 1-2, 3-4, 5+ times) |
| `Sleep_Hours_Night` | `float64` | Sleep | Lifestyle / Exposure | 0 | 0 | 81 | 3 to 11 (mean=6.82) | Continuous hours (3.0-11.0); harmonizable with Sleep Duration |
| `Caffeine_Drinks_Day` | `int64` | Lifestyle & Digital | Lifestyle / Exposure | 0 | 0 | 9 | 0 to 8 (mean=2.02) | Integer count 0-8 |
| `Alcohol_Frequency` | `str` | Lifestyle & Digital | Lifestyle / Exposure | 0 | 0 | 4 | Never, Weekly, Rarely, Daily | 4-level frequency (Never to Daily) |
| `Smoking` | `str` | Lifestyle & Digital | Lifestyle / Exposure | 0 | 0 | 3 | Former, Current, Never | Never / Former / Current |
| `Screen_Time_Hours_Day` | `float64` | Lifestyle & Digital | Digital Exposure | 0 | 0 | 151 | 1 to 16 (mean=7.06) | Continuous hours/day (1.0-16.0) |
| `Social_Media_Hours_Day` | `float64` | Lifestyle & Digital | Digital Exposure | 0 | 0 | 114 | 0 to 12 (mean=3.14) | Continuous hours/day (0.0-12.0) |
| `Hobby_Time_Hours_Week` | `int64` | Lifestyle & Digital | Lifestyle / Exposure | 0 | 0 | 20 | 0 to 19 (mean=4.78) | Integer hours/week (0-19) |
| `Diet_Quality` | `str` | Lifestyle & Digital | Lifestyle / Exposure | 0 | 0 | 4 | Average, Good, Excellent, Poor | 4-tier ordinal (Poor to Excellent) |
| `Financial_Stress` | `int64` | Socioeconomic | Self-Reported Rating | 0 | 0 | 10 | 1 to 10 (mean=5.48) | 1-10 ordinal scale |
| `Feeling_Sad_Down` | `int64` | Symptoms (Affective) | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=4.99) | 0-10 ad-hoc severity rating |
| `Loss_Of_Interest` | `int64` | Symptoms (Affective) | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=5.02) | 0-10 ad-hoc severity rating |
| `Sleep_Trouble` | `int64` | Sleep | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=5.00) | 0-10 severity; inverse-related to Quality of Sleep |
| `Fatigue` | `int64` | Symptoms (Somatic) | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=5.00) | 0-10 ad-hoc severity rating |
| `Poor_Appetite_Or_Overeating` | `int64` | Symptoms (Somatic) | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=4.97) | 0-10 ad-hoc severity rating |
| `Feeling_Worthless` | `int64` | Symptoms (Cognitive/Affective) | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=4.98) | 0-10 ad-hoc severity rating |
| `Concentration_Difficulty` | `int64` | Symptoms (Cognitive) | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=4.95) | 0-10 ad-hoc severity rating |
| `Anxious_Nervous` | `int64` | Symptoms (Anxiety) | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=4.99) | 0-10 ad-hoc severity rating |
| `Panic_Attacks` | `int64` | Symptoms (Anxiety) | Self-Reported Symptom | 0 | 0 | 5 | 0 to 4 (mean=0.55) | 0-4 frequency count |
| `Mood_Swings` | `int64` | Symptoms (Affective) | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=5.04) | 0-10 ad-hoc severity rating |
| `Irritability` | `int64` | Symptoms (Affective) | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=5.03) | 0-10 ad-hoc severity rating |
| `Obsessive_Thoughts` | `int64` | Symptoms (OC-Spectrum) | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=4.94) | 0-10 ad-hoc severity rating |
| `Compulsive_Behavior` | `int64` | Symptoms (OC-Spectrum) | Self-Reported Symptom | 0 | 0 | 11 | 0 to 10 (mean=4.96) | 0-10 ad-hoc severity rating |
| `Self_Harm_Thoughts` | `int64` | Symptoms (High-Risk) | Self-Reported Symptom | 0 | 0 | 2 | 0 to 1 (mean=0.08) | Binary 0/1 flag (7.8% positive) |
| `Suicidal_Thoughts` | `int64` | Symptoms (High-Risk) | Self-Reported Symptom | 0 | 0 | 2 | 0 to 1 (mean=0.10) | Binary 0/1 flag (9.5% positive) |
| `Family_History_Mental_Illness` | `int64` | Clinical History | Self-Reported History | 0 | 0 | 2 | 0 to 1 (mean=0.30) | Binary 0/1 flag (30.4% positive) |
| `Previously_Diagnosed` | `int64` | Clinical History | Self-Reported Prior Diagnosis | 0 | 0 | 2 | 0 to 1 (mean=0.25) | Binary 0/1 flag (24.8% positive); self-reported diagnosis history |
| `Ever_Sought_Treatment` | `int64` | Healthcare Access | Care Utilization Flag | 0 | 0 | 2 | 0 to 1 (mean=0.36) | Binary 0/1 flag (36.2% positive) |
| `On_Therapy_Now` | `int64` | Healthcare Access | Care Utilization Flag | 0 | 0 | 2 | 0 to 1 (mean=0.19) | Binary 0/1 flag (19.1% positive) |
| `On_Medication` | `int64` | Healthcare Access | Care Utilization Flag | 0 | 0 | 2 | 0 to 1 (mean=0.18) | Binary 0/1 flag (18.4% positive) |
| `Trauma_History` | `int64` | Clinical History | Self-Reported History | 0 | 0 | 2 | 0 to 1 (mean=0.25) | Binary 0/1 flag (25.1% positive) |
| `Social_Support` | `int64` | Social Context | Self-Reported Rating | 0 | 0 | 10 | 1 to 10 (mean=5.46) | 1-10 ordinal scale |
| `Close_Friends_Count` | `int64` | Social Context | Self-Reported Count | 0 | 0 | 14 | 0 to 13 (mean=4.02) | Integer count 0-13 |
| `Feel_Understood` | `int64` | Social Context | Self-Reported Rating | 0 | 0 | 10 | 1 to 10 (mean=5.47) | 1-10 ordinal scale |
| `Loneliness` | `int64` | Social Context | Self-Reported Rating | 0 | 0 | 10 | 1 to 10 (mean=5.45) | 1-10 ordinal scale |
| `Discuss_Mental_Health` | `str` | Healthcare Access | Stigma / Help-Seeking | 0 | 0 | 4 | Sometimes, Never, Yes easily, Rarely | 4-level frequency (Never to Yes easily) |
| `Has_Mental_Health_Issue` | `int64` | Outcome / Screening | Composite Symptom/Issue Flag | 0 | 0 | 2 | 0 to 1 (mean=0.92) | Binary 0/1 flag (92.2% positive vs 24.8% Previously_Diagnosed) |

## `sleep_health_and_lifestyle` (13 columns)

| Column | Dtype | Domain | Measurement Type | Nulls | Literal `'None'` | Unique | Range / Sample Values | Harmonization Notes |
| --- | --- | --- | --- | ---: | ---: | ---: | --- | --- |
| `Person ID` | `int64` | Identifier | Identifier | 0 | 0 | 374 | 1 to 374 (mean=187.50) | Unique integer 1-374; no duplicates |
| `Gender` | `str` | Demographic | Demographic | 0 | 0 | 2 | Male, Female | Binary Male / Female |
| `Age` | `int64` | Demographic | Demographic | 0 | 0 | 31 | 27 to 59 (mean=42.18) | Integer years (27-59); harmonizable with Mental Health Age |
| `Occupation` | `str` | Socioeconomic | Socioeconomic | 0 | 0 | 11 | Software Engineer, Doctor, Sales Representative, Teacher, Nurse | 11 professions; merge 'Salesperson' & 'Sales Representative' carefully |
| `Sleep Duration` | `float64` | Sleep | Lifestyle / Exposure | 0 | 0 | 27 | 5.8 to 8.5 (mean=7.13) | Continuous hours (5.8-8.5); harmonizable with Sleep_Hours_Night |
| `Quality of Sleep` | `int64` | Sleep | Self-Reported Rating | 0 | 0 | 6 | 4 to 9 (mean=7.31) | Ordinal 4-9; harmonizable on 0-1 scale with inverted Sleep_Trouble |
| `Physical Activity Level` | `int64` | Lifestyle & Digital | Lifestyle / Exposure | 0 | 0 | 16 | 30 to 90 (mean=59.17) | Numeric 30-90 (likely mins/day); harmonize with Exercise_Per_Week |
| `Stress Level` | `int64` | Work & Stress | Self-Reported Rating | 0 | 0 | 6 | 3 to 8 (mean=5.39) | Ordinal 3-8; harmonize on 0-1 scale with Work_Stress_Level |
| `BMI Category` | `str` | Physiological | Clinical / Anthropometric | 0 | 0 | 4 | Overweight, Normal, Obese, Normal Weight | Consolidate 'Normal Weight' (21) into 'Normal' (195) |
| `Blood Pressure` | `str` | Physiological | Physiological Measurement | 0 | 0 | 25 | 126/83, 125/80, 140/90, 120/80, 132/87 | Split 'systolic/diastolic' string into 2 integer columns |
| `Heart Rate` | `int64` | Physiological | Physiological Measurement | 0 | 0 | 19 | 65 to 86 (mean=70.17) | Integer bpm (65-86) |
| `Daily Steps` | `int64` | Lifestyle & Digital | Lifestyle / Activity | 0 | 0 | 20 | 3000 to 10000 (mean=6816.84) | Integer steps/day (3000-10000) |
| `Sleep Disorder` | `str` | Clinical / Outcome | Condition Label (Unverified Provenance) | 219 | 219 | 2 | Sleep Apnea, Insomnia | 219 literal 'None' strings (not NaN!), 78 Sleep Apnea, 77 Insomnia |
