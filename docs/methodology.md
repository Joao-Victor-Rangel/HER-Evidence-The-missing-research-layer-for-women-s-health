# Methodology

## Mission
Answer: how much sex-specific and hormone-context evidence exists for a
medicine or condition, what was actually reported, and what remains unknown.

**This is a research-completeness score only.** It is never a safety,
efficacy, diagnostic, treatment, or prescribing signal.

## The five evidence states

Every extracted field is classified into exactly one of:

| Status | Meaning |
|---|---|
| `PRESENT` | Explicitly and affirmatively reported in the source. |
| `ABSENT` | The source explicitly states this does not apply / was excluded. |
| `NOT_REPORTED` | The available source text was checked and is silent on this. |
| `UNAVAILABLE` | The relevant source (results section, full text) was not retrieved or accessible. **Never scored or treated the same as `NOT_REPORTED`.** |
| `UNCERTAIN` | Evidence found but ambiguous or conflicting; needs human review. |

Conflating `UNAVAILABLE` with `NOT_REPORTED` would silently convert "we
don't know" into "no evidence" — a scientific-integrity bug this schema is
built to prevent (enforced in Pydantic validation and covered by unit
tests in `apps/api/tests/test_scoring.py`).

## Score formula (v1.0.0)

| Dimension | Max points |
|---|---|
| Female representation measurable | 20 |
| Sex-disaggregated outcomes | 25 |
| Sex-disaggregated adverse events | 15 |
| Hormonal context | 20 |
| Pregnancy / lactation / menopause context | 10 |
| Traceability and recency | 10 |
| **Total** | **100** |

Implementation: `apps/api/app/scoring.py::score_study`, a pure function of
one `StudyEvidence` record. It is deterministic (same input -> same
output), versioned (`score_version`), and returns:

- `total_score` (0-100) **or** `None` with `insufficient_coverage: true`
  when `document_coverage` is below a minimum threshold — the engine
  refuses to produce a falsely precise number when too little of the
  source was actually retrieved.
- A per-dimension breakdown with `explanation` text for the UI.
- `document_coverage` and `extraction_confidence`, returned separately from
  the score itself.

`UNAVAILABLE` and `NOT_REPORTED` both currently earn 0 points on
"was this reported" dimensions (neither is an affirmative `PRESENT`), but
they remain distinguishable everywhere upstream: `UNAVAILABLE` always
carries a mandatory note, is never silently relabeled, and is what should
change first as more sources (e.g. results sections, PubMed) are ingested.

## Extraction pipeline

1. **Pass A — deterministic** (`app/extraction/deterministic.py`): parses
   enrollment, sex eligibility, phase, conditions, and interventions
   directly from ClinicalTrials.gov structured fields, and applies explicit
   regex rules for hormone-context terms over freely retrievable registry
   text (brief summary, detailed description, eligibility criteria). Never
   sends a field to the LLM if it can be parsed reliably here. The two
   sex-disaggregated fields require results/publication text this pass
   does not fetch, so they are `UNAVAILABLE` by default.
2. **Pass B — structured LLM extraction** (`app/extraction/llm.py`): OpenAI
   Responses API with Structured Outputs (strict Pydantic schema), model
   from `OPENAI_MODEL`, `store=False`. Only requests fields that require
   interpretation. Forces a verbatim quote for every `PRESENT`/`ABSENT`
   claim. Idempotent, cached by `sha256(prompt_version + model + source
   text)`. Returns `None` (no fabricated output) when `OPENAI_API_KEY` is
   unset.
3. **Pass C — verification** (`app/extraction/verifier.py`): checks that
   every Pass B quote exists verbatim in the supplied source text;
   unverifiable claims are downgraded to `UNCERTAIN`. Disagreements between
   Pass A and Pass B are preserved in `conflict_flags`, never silently
   resolved.

## Sources
- ClinicalTrials.gov API v2 (primary, used in this snapshot).
- PubMed E-utilities (planned, not implemented in this hackathon build).
- openFDA (planned, not implemented).

## Known limitations
- Deterministic keyword rules can miss synonyms or non-English terminology;
  `NOT_REPORTED` reflects the limits of the search performed, not proof
  the concept was never discussed anywhere.
- Registry-reported "Sex" eligibility (Male/Female/All) is not the same as
  a measured female enrollment share; `ALL`-sex studies show
  `female_share = null` unless results explicitly report it.
- Missing evidence is never interpreted as evidence of no effect, and no
  causal claims are made from any adverse-event data.
