# Data Card — HER Evidence Snapshot v1

## Summary
A checked-in, reproducible snapshot of 247 ClinicalTrials.gov study records
across three demonstration domains, deterministically extracted into the
`StudyEvidence` schema. This is what the app runs against offline.

## Source
- **Provider:** ClinicalTrials.gov API v2 (`https://clinicaltrials.gov/api/v2/studies`)
- **License:** U.S. government work / public domain registry metadata.
- **Retrieved:** see `data/snapshots/snapshot_v1.meta.json` (`built_at`) and
  per-record `retrieved_at` timestamps.
- **What is stored:** study IDs, public registry metadata (title,
  conditions, interventions, phase, enrollment), and short (<=400 char)
  evidence-span quotes drawn only from freely retrievable registry text
  (brief summary, detailed description, eligibility criteria). **No full
  copyrighted publication text is stored or redistributed.**
- **PHI:** none. ClinicalTrials.gov registry data is aggregate/study-level,
  not participant-level.

## Scope
Three demonstration domains, chosen to span cardiometabolic, PCOS, and
menopause evidence gaps:

| Condition | Interventions queried |
|---|---|
| Type 2 Diabetes | Metformin, Semaglutide, Atorvastatin, Losartan |
| Polycystic Ovary Syndrome | Metformin, Spironolactone, Letrozole, Combined Oral Contraceptive |
| Menopause | Estrogen, Venlafaxine, Paroxetine |

247 unique studies after de-duplication (query results in
`scripts/ingest_trials.py`, snapshot build in `scripts/build_snapshot.py`).

## Known biases and limitations
- **Registry-only:** results sections and linked publications are not
  fetched, so `sex_disaggregated_outcomes` and
  `sex_disaggregated_adverse_events` are `UNAVAILABLE` for every record in
  this snapshot by construction — this reflects a real, common gap in
  public trial registries, not a pipeline bug.
- **Query coverage:** the intervention/condition query terms are a curated
  sample (8-12 interventions), not exhaustive literature coverage; some
  registered studies for these conditions/drugs are not included.
- **Sex eligibility != measured female share:** `female_share` is only
  populated when ClinicalTrials.gov's `Sex` eligibility field is `FEMALE`
  or `MALE`; `ALL`-sex studies show `female_share = null` because true
  enrollment sex breakdown is not in the structured fields this snapshot
  parses.
- **English-language keyword rules:** hormone-context detection uses
  English regex patterns; non-English study text (rare in this API's
  fields) would be under-detected.

## Reproducing
```
python scripts/ingest_trials.py     # cached; deletes data/snapshots/_cache/ to force refetch
python scripts/build_snapshot.py
```
Cache and raw fetch are gitignored; `snapshot_v1.jsonl` and
`snapshot_v1.meta.json` are checked in so the app works with zero network
access.
