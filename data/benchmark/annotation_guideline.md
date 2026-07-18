# HER Evidence — Annotation Guideline

## Purpose
Defines how each `EvidenceField` in the benchmark is labeled, so results are
reproducible and comparable across extractors (deterministic baseline, LLM,
LLM+verifier).

## Unit of annotation
One ClinicalTrials.gov study record. For each of the six hormone-context
fields (`menstrual_phase_reported`, `contraceptive_use_reported`,
`menopause_reported`, `pregnancy_reported`, `lactation_reported`,
`hormone_therapy_reported`), assign exactly one status:

- **PRESENT** — the brief summary, detailed description, or eligibility
  criteria explicitly mentions this concept. Quote the exact supporting
  substring verbatim.
- **ABSENT** — the source explicitly states the concept does not apply
  (e.g. "postmenopausal status was not an eligibility criterion").
- **NOT_REPORTED** — the available text was read and does not mention the
  concept at all.
- **UNAVAILABLE** — no descriptive text could be retrieved for this study
  (used only when brief summary, detailed description, and eligibility
  criteria are all empty).
- **UNCERTAIN** — mentioned, but ambiguous, contradictory, or only inferable
  indirectly. Do not guess; prefer UNCERTAIN over a confident wrong label.

`sex_disaggregated_outcomes` and `sex_disaggregated_adverse_events` require
checking results sections or linked publications, which this benchmark's
inputs (registry summary/description/eligibility text only) do not include.
Both fields are therefore UNAVAILABLE by construction for every record in
this benchmark — this is a scope limitation of the input corpus, not a claim
that the underlying evidence never exists.

## Reference (gold) labels in this hackathon build
Given the two-person, 24-hour team constraint, gold labels were produced by
a single reviewer (project author) using a **broader, synonym-expanded rule
set** (`apps/api/app/extraction/reference_rules.py`) applied to the same
source text as the production baseline extractor
(`apps/api/app/extraction/deterministic.py`), rather than by two independent
clinical-domain experts labeling from scratch.

**This is a real limitation, not hidden:** it measures the production
extractor's recall gap against a more thorough synonym-aware reviewer, but
it is not equivalent to independent double-blind expert annotation. A true
inter-annotator-agreement benchmark (two independent humans, agreement
statistics like Cohen's kappa) is listed as future work in
`docs/model-card.md`.

## Sampling and splits
- Seed: `42` (frozen in `scripts/build_benchmark.py`).
- Sample size: 50 studies drawn from the full ingestion snapshot
  (`data/snapshots/raw_studies.jsonl`).
- Overlap set: the first 18 sampled studies are flagged
  `overlap_record: true`, intended for double-annotation /
  inter-annotator-agreement analysis when a second independent reviewer is
  available.

## File format
`data/benchmark/benchmark.jsonl`, one JSON object per line:

```json
{
  "study_id": "NCT01234567",
  "split": "benchmark",
  "overlap_record": true,
  "gold_labels": {
    "menstrual_phase_reported": {"status": "PRESENT", "quote": "..."},
    "...": "..."
  }
}
```

## Reproducing
```
python scripts/ingest_trials.py     # fetch raw studies (uses on-disk cache)
python scripts/build_benchmark.py   # sample + gold-label -> benchmark.jsonl
python scripts/run_benchmark.py     # baseline vs gold -> metrics.json
```
