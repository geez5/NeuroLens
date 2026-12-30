// NeuroLens Power Query M Import Scripts (Step 16)
// Update RepoRoot parameter to point to local clone or synced Google Drive folder.

// 1. harmonized_symptoms
let
    Source = Csv.Document(File.Contents("C:\Users\SHARM\NeuroLens\data\processed\harmonized\csv\harmonized_symptoms.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"age", Int64.Type},
        {"data_completeness_score", type number},
        {"sleep_hours_harmonized", type number},
        {"sleep_impairment_norm", type number},
        {"stress_norm", type number},
        {"symptom_burden_0_100", type number},
        {"comorbidity_count", Int64.Type}
    })
in
    TypedTable

// 2. gmhl_cleaned
let
    Source = Csv.Document(File.Contents("C:\Users\SHARM\NeuroLens\data\processed\global_mental_health_and_lifestyle\csv\global_mental_health_and_lifestyle.csv"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(PromotedHeaders, {
        {"age", Int64.Type},
        {"previously_diagnosed", Int64.Type},
        {"ever_sought_treatment", Int64.Type},
        {"on_therapy_now", Int64.Type},
        {"on_medication", Int64.Type},
        {"has_mental_health_issue", Int64.Type},
        {"symptom_burden", type number}
    })
in
    TypedTable
