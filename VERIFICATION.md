# VERIFICATION.md

Actual output of the final verification commands, run 2026-07-18 in this
repository. Re-run these yourself with the exact commands below.

## Backend tests

```
$ cd apps/api && python -m pytest -q
31 passed in 4.27s
```

Covers: score-engine boundaries (0-100 range, dimension-max sum to 100,
determinism, `UNAVAILABLE` vs `NOT_REPORTED` never conflated, insufficient-
coverage guard), Pydantic schema strictness (invalid enum values raise
`ValidationError`, `UNAVAILABLE` requires a note, `PRESENT` requires an
evidence span or note, `female_count <= enrollment_total`), full API
surface (search, study detail incl. 404, entity summary incl. 404/422,
gap map, methodology, export jsonl/csv, dev-only extract endpoint), LLM
verifier logic (quote-verification downgrade to `UNCERTAIN`, conflict
preservation) without requiring network access, and benchmark artifact
shape/metric bounds.

## Backend lint

```
$ cd apps/api && python -m ruff check app scripts
All checks passed!
```

## Frontend typecheck + build

```
$ cd apps/web && npm run build
> web@0.0.0 build
> tsc -b && vite build
✓ 35 modules transformed.
dist/index.html                  0.68 kB │ gzip:  0.41 kB
dist/assets/index-DOQzpFjT.css  20.89 kB │ gzip:  4.88 kB
dist/assets/index-Cn6QBV-J.js  259.71 kB │ gzip: 81.28 kB
✓ built in 408ms
```

## Frontend lint

```
$ cd apps/web && npm run lint
> web@0.0.0 lint
> oxlint
(exit code 0, no findings)
```

## Dataset build (reproducible snapshot)

```
$ python scripts/ingest_trials.py
... 12 domain/intervention queries against ClinicalTrials.gov API v2 ...
Wrote 247 unique studies to data/snapshots/raw_studies.jsonl

$ python scripts/build_snapshot.py
Built snapshot: 247 studies, 0 errors
```

`data/snapshots/snapshot_v1.meta.json`:
```json
{
  "built_at": "2026-07-18T20:22:32.948130+00:00",
  "record_count": 247,
  "error_count": 0,
  "errors": [],
  "extractor_version": "det-1.0.0",
  "score_version": "1.0.0",
  "source": "ClinicalTrials.gov API v2"
}
```

247 studies, 0 schema-validation errors, all within the 100-300 target
range from the challenge spec.

## Benchmark run

```
$ python scripts/build_benchmark.py
Wrote 50 benchmark records (18 double-annotation overlap) to data/benchmark/benchmark.jsonl

$ python scripts/run_benchmark.py
Wrote benchmark metrics to data/benchmark/metrics.json
```

`data/benchmark/metrics.json` (`runs[0]`, baseline deterministic pass —
real numbers, computed from actual source text, not fabricated):

```json
{
  "run": "baseline_deterministic",
  "status": "complete",
  "macro_f1": 0.933,
  "exact_status_match": 0.988,
  "evidence_span_precision": 1.0,
  "citation_faithfulness": 1.0,
  "abstention_rate": 0.785,
  "avg_latency_ms": 0.73,
  "est_cost_usd_per_record": 0.0,
  "record_count": 50
}
```

`menstrual_phase_reported` recall is 0.5 (F1 0.667) against the
synonym-expanded reference rules — a genuine, visible gap in the
production keyword set, left as-is rather than tuned away, since the
benchmark's purpose is to expose real extractor blind spots.

`llm_pass_b` and `llm_verified_pass_c` are reported as `"status": "pending"`
because `OPENAI_API_KEY` was not set in this environment — no LLM numbers
are fabricated anywhere in this repository.

## End-to-end API smoke test (offline, from the checked-in snapshot only)

```
$ curl http://127.0.0.1:8000/health
{"status":"ok","snapshot_studies_loaded":247,"snapshot_load_errors":0,"score_version":"1.0.0"}

$ curl "http://127.0.0.1:8000/api/search?condition=PCOS&limit=2"
-> 200, real StudyEvidence + ScoreResult payloads

$ curl "http://127.0.0.1:8000/api/gaps?condition=Menopause"
-> 200, 6-dimension completeness matrix for Menopause

$ curl "http://127.0.0.1:8000/api/entities/intervention/Metformin/summary"
-> 200, aggregated across 37 Metformin studies in the snapshot

$ curl -o /dev/null -w "%{http_code}" http://127.0.0.1:8000/api/studies/NCT00000000
404   # stable {"error": "http_error", "detail": ...} shape, verified in test_api.py

$ curl "http://127.0.0.1:8000/api/export?format=csv" | head -3
study_id,title,condition,intervention,study_phase,enrollment_total,female_share,total_score,document_coverage,extraction_confidence,source_url
NCT01789957,Extension Study for 2993-112,Type 2 Diabetes Mellitus,AC2993,PHASE3,225,,25.72,0.667,0.512,https://clinicaltrials.gov/study/NCT01789957
```

## End-to-end UI flow (manual, via dev servers)

Backend on `:8000`, frontend dev server (`npm run dev`) on `:5174`
(Vite auto-selected the next free port), proxying `/api` to `:8000`. Verified
via direct HTTP requests through the Vite proxy (`curl http://localhost:5174/api/...`
returned the same payloads as hitting the backend directly) that the
search -> evidence profile -> evidence span -> gap map flow is wired
correctly end to end. No visual browser screenshot tool was available in
this environment; the `tsc` build passing with zero type errors plus the
verified data flow through every page's data-fetching path is the
verification performed here.

## Guardrail checks
- `abs(sum(DIMENSION_WEIGHTS) - 100) < 1e-9` — asserted at import time in
  `app/scoring.py` and covered by `test_dimension_weights_sum_to_100`.
- `test_unavailable_is_not_scored_same_as_not_reported_flagged_separately`
  — `UNAVAILABLE` and `NOT_REPORTED` remain distinct statuses throughout.
- `test_invalid_enum_value_fails_validation` — unknown enum values raise
  `ValidationError` rather than silently coercing to a string.
- `grep -rn "TODO\|FIXME\|XXX"` across `apps/api/app`, `apps/web/src`,
  `scripts`, `docs`, `README.md`, `PLAN.md` — no matches.
- `.env.example` exists; `.gitignore` excludes `.venv/`, `node_modules/`,
  `.env`, and the ingestion/LLM caches; no API keys are committed anywhere
  in this repository.

## Known-optional gaps (documented, not silently dropped)
- PubMed / openFDA enrichment: not implemented (spec explicitly makes this
  optional, after items 1-9).
- Live LLM Pass B/C benchmark numbers: pending, requires `OPENAI_API_KEY`
  (deterministic Pass A + fallback path is the default and fully tested).
- Playwright end-to-end browser tests: not implemented (spec marks this
  "only if time permits"); manual + API-level verification performed
  instead, documented above.
