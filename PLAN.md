# PLAN.md — HER Evidence (SG Global AI Hackathon, Challenge 5)

## Mission
Answer: how much sex-specific / hormone-context evidence exists for a medicine or
condition, what was actually reported, and what remains unknown — as a research
completeness score, never a safety/efficacy/dosing claim.

## Repo state at start
Empty git repo (no commits, no files). No abandoned ProcureAI prototype found on
disk, so no legacy code to preserve/isolate. Building HER Evidence fresh under the
recommended layout.

## Stack decision
- Backend: FastAPI + Python 3.11 + Pydantic v2 (source of truth for all data/logic).
- Frontend: Vite + React + TypeScript + Tailwind (not full Next.js) — a single
  FastAPI backend + a small polished SPA is faster to ship reliably in this session
  than a Next.js/FastAPI split, while keeping the pipeline real (not UI-only mock).
  This matches the spec's explicit fallback guidance in section 4.
- Data: SQLite (queryable MVP state) + JSONL/CSV export endpoints.
- AI: OpenAI Responses API via `OPENAI_MODEL` env var, Structured Outputs, with a
  deterministic no-OpenAI fallback mode required for offline/dev/tests.
- Sources: ClinicalTrials.gov API v2 connector + cached fixtures/snapshot checked
  into the repo so the whole app works fully offline.

## Time-boxed vertical slice (priority order, per spec section 16)
1. Pydantic schema (StudyEvidence/EvidenceField/EvidenceSpan, strict enums) + fixtures
2. ClinicalTrials.gov ingestion connector + deterministic snapshot builder
3. Deterministic (Pass A) extraction from structured fields + regex hormone-context rules
4. Score engine (pure, versioned, weighted dimensions summing to 100) + unit tests
5. FastAPI endpoints (search, study detail, entity summary, gaps, benchmark, methodology,
   export, extract) with typed responses and stable error shapes
6. Evidence profile UI (score, coverage, confidence, dimension breakdown, evidence drawer)
7. Research Gap Map UI (condition x medicine x dimension matrix)
8. OpenAI structured extraction (Pass B) + verifier (Pass C), with graceful fallback
   when `OPENAI_API_KEY` is absent (documented, not hidden)
9. Benchmark harness: JSONL format, annotation guideline, baseline-rules metrics run
   against fixture benchmark (real numbers); LLM/verifier rows marked PENDING if no
   API key is configured in this environment — never fabricated
10. PubMed enrichment — included only if 1-9 land with time remaining
11. Visual polish, demo script, docs, VERIFICATION.md

## Demo domains
Cardiometabolic: hypertension + metformin/statin-class.
PCOS: metformin, spironolactone, combined oral contraceptives.
Menopause: hormone therapy (estrogen), venlafaxine (non-hormonal comparator).
~10 interventions total, snapshot of ClinicalTrials.gov studies for these, 3 fully
offline-ready demo examples, 50-record benchmark (15+ double-annotated overlap).

## Non-negotiable guardrails (carried through every layer)
- Score = "Evidence completeness — not medical advice", never safety/efficacy/dosing.
- 5-state EvidenceField status enum, strict validation, no silent stringification.
- UNAVAILABLE never scored as NOT_REPORTED.
- Every displayed extraction has an evidence span + source URL, or an explicit
  "source unavailable" state.
- No PHI, no redistributed copyrighted full text — IDs, URLs, short spans, labels only.
- API keys from env only, `.env.example` checked in, never real keys committed.

## Definition of done for this session
- `pytest` green in apps/api.
- `npm run build` (typecheck+build) green in apps/web.
- Deterministic score engine unit tests cover boundaries (0, 100, UNAVAILABLE vs
  NOT_REPORTED, sum-to-100 dimension maxima).
- End-to-end flow works from checked-in snapshot with no network/API key: search →
  evidence profile → evidence span → gap map.
- VERIFICATION.md contains actual command output, not claims.
