# HER Evidence

**Challenge 5 — Women's Hormonal Health, SG Global AI Hackathon**

> Most medical evidence says "human." HER Evidence asks whether it actually
> says "woman," and whether hormonal context was reported.

HER Evidence is an open research-infrastructure platform that scores how
much sex-specific and hormone-context evidence exists for a medicine or
condition, what was actually reported, and what remains unknown — the
**Female Evidence Completeness Score**.

**This is a research-completeness score only.** It is never a safety,
efficacy, diagnostic, treatment, or prescribing signal, and must not be
used for clinical decisions. See [docs/methodology.md](docs/methodology.md).

## What's in this repo

- A reproducible, checked-in dataset of 247 ClinicalTrials.gov studies
  across three demonstration domains (Type 2 Diabetes, PCOS, Menopause) —
  the app runs fully offline from this snapshot.
- A 50-record benchmark (18 double-annotation overlap) with a documented
  annotation guideline and real, computed baseline metrics.
- A hybrid deterministic + LLM extraction pipeline (Pass A/B/C), with a
  no-API-key deterministic fallback used everywhere by default.
- A pure, versioned, unit-tested score engine.
- A typed FastAPI backend and a React/TypeScript web app.

## Architecture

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

## Repository layout

```text
apps/
  api/    FastAPI backend (Python 3.11, Pydantic v2, SQLite query index)
  web/    React + TypeScript + Tailwind SPA (Vite)
data/
  snapshots/  ClinicalTrials.gov raw + processed StudyEvidence snapshot (checked in)
  benchmark/  Benchmark records, guideline, and computed metrics
scripts/      ingest_trials.py, build_snapshot.py, build_benchmark.py, run_benchmark.py
docs/         methodology, data card, model card, demo script, architecture
```

## Setup

### Backend

```bash
cd apps/api
python -m venv .venv
./.venv/Scripts/activate       # Windows; use `source .venv/bin/activate` on macOS/Linux
pip install -r requirements.txt
python -m pytest -q            # 31 tests
python -m uvicorn app.main:app --port 8000
```

The API loads `data/snapshots/snapshot_v1.jsonl` at startup into an
in-memory SQLite index — no network or API key required.

### Frontend

```bash
cd apps/web
npm install
npm run build     # tsc typecheck + vite build
npm run dev        # http://localhost:5173 (or next free port), proxies /api to :8000
```

### Rebuilding the dataset (optional — a snapshot is already checked in)

```bash
python scripts/ingest_trials.py     # fetch from ClinicalTrials.gov API v2 (cached)
python scripts/build_snapshot.py    # run Pass A -> data/snapshots/snapshot_v1.jsonl
python scripts/build_benchmark.py   # sample 50 + gold-label -> data/benchmark/benchmark.jsonl
python scripts/run_benchmark.py     # baseline vs gold -> data/benchmark/metrics.json
```

### Enabling LLM extraction (Pass B/C, optional)

```bash
cp .env.example .env
# set OPENAI_API_KEY and (optionally) OPENAI_MODEL in .env
```

Without a key, `POST /api/extract` and the benchmark's LLM rows report
`llm_available: false` / `status: "pending"` — nothing is faked.

## Demo steps

See [docs/demo-script.md](docs/demo-script.md) for the full 60-second
narrative. Fast path:

1. `GET /` (landing) → search "PCOS"
2. Explore page → click a Metformin/PCOS study card
3. Evidence Profile → score breakdown, document coverage, click "View
   evidence" on a hormone-context field to see the cited span
4. Gap Map → compare conditions x dimensions
5. Benchmark page → baseline metrics (real), LLM rows marked pending

## Methodology, data, and model documentation

- [docs/methodology.md](docs/methodology.md) — score formula, evidence
  states, pipeline
- [docs/data-card.md](docs/data-card.md) — sources, scope, license,
  known limitations
- [docs/model-card.md](docs/model-card.md) — extraction pipeline,
  benchmark results, intended/unintended use
- [docs/architecture.md](docs/architecture.md) — system diagram and
  component responsibilities
- [VERIFICATION.md](VERIFICATION.md) — actual output of the final
  verification commands

## Data license and provenance

Source: ClinicalTrials.gov API v2 (public domain, U.S. government work).
This repository stores only study IDs, public registry metadata, and short
(<=400 char) evidence spans derived from freely retrievable registry text
(brief summary, detailed description, eligibility criteria) — never full
copyrighted publication text. No PHI or personal data is collected or
stored anywhere in this system.

## Non-negotiable guardrails

- No diagnosis, dosing, treatment recommendations, or patient-specific
  advice, anywhere in this app.
- No claim that a medicine is safe or unsafe.
- No causal inference from spontaneous adverse-event reports.
- `UNAVAILABLE` is never scored or displayed as `NOT_REPORTED` — these are
  distinct states throughout the schema, score engine, and UI.
- Every displayed extraction links to an evidence span and source URL, or
  explicitly states the source was unavailable.
