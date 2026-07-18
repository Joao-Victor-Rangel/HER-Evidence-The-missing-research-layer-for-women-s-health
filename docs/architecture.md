# Architecture

```mermaid
flowchart LR
    subgraph Ingestion
        CTGOV[ClinicalTrials.gov API v2] -->|search + cache| RAW[data/snapshots/raw_studies.jsonl]
    end

    subgraph Extraction Pipeline
        RAW --> PASSA[Pass A: deterministic\nstructured fields + regex]
        PASSA --> SNAPSHOT[data/snapshots/snapshot_v1.jsonl\nStudyEvidence, checked in]
        RAW -.optional, needs OPENAI_API_KEY.-> PASSB[Pass B: LLM structured\nResponses API]
        PASSB --> PASSC[Pass C: Verifier\nspan check + conflict preservation]
        PASSC -.-> SNAPSHOT
    end

    subgraph Backend [FastAPI backend]
        SNAPSHOT --> DB[(SQLite query index\nrebuilt on startup)]
        DB --> SCORE[Score Engine\npure, versioned, 6 dimensions]
        SCORE --> API[/Typed REST API/]
    end

    subgraph Frontend [React + TypeScript SPA]
        API --> Explore[Explore / Search]
        API --> Profile[Evidence Profile\n+ Evidence Drawer]
        API --> GapMap[Research Gap Map]
        API --> Bench[Benchmark]
        API --> Methodology[Methodology]
    end

    subgraph Benchmark
        RAW --> REF[Reference rules\nsynonym-expanded]
        REF --> GOLD[data/benchmark/benchmark.jsonl]
        GOLD --> METRICS[data/benchmark/metrics.json]
        METRICS --> API
    end
```

## Component responsibilities

- **`apps/api/app/ingestion/clinicaltrials.py`** — ClinicalTrials.gov v2
  client: pagination, exponential-backoff retry, on-disk response cache
  (`data/snapshots/_cache/`).
- **`apps/api/app/extraction/deterministic.py`** — Pass A. Pure function
  `dict -> StudyEvidence`. No network calls.
- **`apps/api/app/extraction/llm.py`** — Pass B. Pure-ish function guarded
  by `llm_available()`; disk-cached by content hash.
- **`apps/api/app/extraction/verifier.py`** — Pass C. Merges Pass A + Pass
  B output, verifies spans, preserves conflicts.
- **`apps/api/app/extraction/reference_rules.py`** — benchmark-only gold
  proxy extractor (broader synonyms), never used in the production
  pipeline.
- **`apps/api/app/scoring.py`** — pure `StudyEvidence -> ScoreResult`
  function. No I/O.
- **`apps/api/app/db.py`** — loads the checked-in JSONL snapshot into an
  in-memory SQLite index at process start; the snapshot file is the source
  of truth, SQLite is a disposable query index.
- **`apps/api/app/routers/*.py`** — typed FastAPI endpoints; stable JSON
  error shape (`{"error": ..., "detail": ...}`) via exception handlers in
  `app/main.py`.
- **`apps/web/src/lib/api.ts`** — typed fetch client mirroring the backend
  response schemas.
- **`apps/web/src/pages/*.tsx`** — one page per required UI surface
  (landing, explore, evidence profile, gap map, benchmark, methodology).

## Data flow guarantee
The app never requires network access or an API key to run end-to-end:
`data/snapshots/snapshot_v1.jsonl` and `data/benchmark/{benchmark,metrics}.json`
are checked into git and loaded directly by the backend at startup.
