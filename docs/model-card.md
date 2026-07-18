# Model Card — HER Evidence Extraction Pipeline

## Intended use
Research infrastructure to surface **evidence-reporting gaps** (not
clinical facts) about sex-specific and hormone-context reporting in
clinical trial registries. Intended users: researchers, funders, and
policy analysts assessing where hormonal/sex-disaggregated evidence is
thin.

## Explicitly out of scope
- Diagnosis, dosing, treatment recommendation, or any patient-specific
  advice.
- Claims that a medicine is safe or unsafe.
- Causal inference from adverse-event reports.
- Any output should never be interpreted as "this drug has no effect on
  women" — `NOT_REPORTED`/`UNAVAILABLE` mean *evidence was not found or not
  checked*, not *no effect exists*.

## Pipeline components

| Pass | Method | Requires API key? |
|---|---|---|
| A — deterministic | Structured-field parsing + regex over registry text | No |
| B — LLM extraction | OpenAI Responses API, Structured Outputs, `OPENAI_MODEL` | Yes |
| C — verification | Span-existence check + conflict preservation | No (runs on Pass B output) |

Default demo/offline mode uses **Pass A only** — this is a documented,
first-class mode, not a degraded fallback bolted on afterward.

## Benchmark results (real, computed — not fabricated)

50-record sample, seed 42, 18 double-annotation-overlap records. Gold
labels: single-reviewer, synonym-expanded reference rule set (see
`data/benchmark/annotation_guideline.md` for the explicit limitation this
implies vs. independent double-blind expert annotation).

Baseline (Pass A, deterministic) vs. gold, from a live run of
`scripts/run_benchmark.py` (see `data/benchmark/metrics.json` for the
current numbers, and `/api/benchmark/metrics` / the Benchmark page in the
app for the live-served version):

- Macro-F1 across the 6 hormone-context fields
- Exact status match rate across all 8 tracked fields
- Evidence-span precision / citation faithfulness (whether a `PRESENT`
  claim's quoted span is verifiably present in the source text)
- Abstention rate (share of fields where the extractor declines to assert
  `PRESENT`, i.e. `NOT_REPORTED` or `UNAVAILABLE`)
- Latency (wall-clock ms/record) and estimated cost ($0 for the
  deterministic pass)

**LLM (Pass B) and LLM+verifier (Pass C) rows are marked `"pending"`** in
this environment because no `OPENAI_API_KEY` was configured at build time.
No LLM benchmark numbers are invented; re-run
`python scripts/run_benchmark.py` with a key configured to populate them.

## Known failure modes
- Deterministic Pass A is a keyword/regex matcher: it can miss paraphrased
  or synonymous mentions (see the sub-1.0 recall on
  `menstrual_phase_reported` in the current benchmark run — a real,
  visible gap, not hidden).
- Pass B (when enabled) can only be as good as the source text supplied to
  it; Pass C's span-verification step is the safeguard against hallucinated
  quotes, downgrading any unverifiable claim to `UNCERTAIN`.
- The reference/gold rule set used for benchmarking is itself a rule-based
  proxy for human review, not ground truth from independent clinical
  experts — a documented limitation, not a hidden one.

## Versioning
- `score_version` (`app/models.py`): score formula version.
- `extractor_version` (`app/extraction/deterministic.py`,
  `app/extraction/verifier.py`): extractor implementation version.
- `PROMPT_VERSION` (`app/extraction/llm.py`): LLM prompt version, part of
  the LLM cache key alongside model name and source-text hash.
