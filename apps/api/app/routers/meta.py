from __future__ import annotations

import json
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.db import get_store
from app.models import SCORE_VERSION
from app.scoring import DIMENSION_WEIGHTS

router = APIRouter(tags=["meta"])

REPO_ROOT = Path(__file__).resolve().parents[4]
BENCHMARK_METRICS_PATH = REPO_ROOT / "data" / "benchmark" / "metrics.json"


@router.get("/health")
def health():
    store = get_store()
    return {
        "status": "ok",
        "snapshot_studies_loaded": store.load_count,
        "snapshot_load_errors": store.error_count,
        "score_version": SCORE_VERSION,
    }


@router.get("/api/methodology")
def methodology():
    return {
        "mission": (
            "HER Evidence measures how much sex-specific and hormone-context evidence exists "
            "for a medicine or condition, what was actually reported, and what remains unknown."
        ),
        "disclaimer": (
            "This is a research-completeness score only. It is never a safety, efficacy, "
            "diagnostic, treatment, or prescribing signal, and must not be used for clinical decisions."
        ),
        "score_version": SCORE_VERSION,
        "dimensions": [
            {"key": k, "label": v[0], "max_points": v[1]} for k, v in DIMENSION_WEIGHTS.items()
        ],
        "dimension_max_total": sum(v[1] for v in DIMENSION_WEIGHTS.values()),
        "evidence_states": {
            "PRESENT": "The field was explicitly and affirmatively reported in the source.",
            "ABSENT": "The source explicitly reports the absence of this characteristic/finding.",
            "NOT_REPORTED": "The available source text was checked and did not mention this field.",
            "UNAVAILABLE": "The relevant source (e.g. results section, full text) was not retrieved/accessible; this is NOT the same as NOT_REPORTED and is never scored as such.",
            "UNCERTAIN": "Evidence was found but is ambiguous or conflicting; a human reviewer should adjudicate.",
        },
        "pipeline": [
            "Pass A - deterministic parsing of structured ClinicalTrials.gov fields and keyword rules over freely retrievable registry text.",
            "Pass B - structured LLM extraction (OpenAI Responses API, strict schema) for fields requiring interpretation, only run when OPENAI_API_KEY is configured.",
            "Pass C - verification: cited spans are checked against source text; unsupported claims are downgraded; conflicts between registry fields and extracted text are preserved, not silently resolved.",
        ],
        "sources": ["ClinicalTrials.gov API v2 (primary, used in this snapshot)", "PubMed E-utilities (planned)", "openFDA (planned)"],
        "limitations": [
            "Deterministic keyword rules can miss synonyms or non-English terminology; NOT_REPORTED reflects the limits of the search, not certainty of non-reporting.",
            "Sex-disaggregated outcome/adverse-event fields require results or publication text this snapshot does not fetch, so they are UNAVAILABLE by default in Pass A.",
            "Registry-reported 'Sex' eligibility is not the same as measured female enrollment share; ALL-sex studies show female_share=null unless results report it.",
            "Missing evidence is never interpreted as evidence of no effect or as a safety signal.",
        ],
    }


@router.get("/api/benchmark/metrics")
def benchmark_metrics():
    if not BENCHMARK_METRICS_PATH.exists():
        raise HTTPException(
            status_code=404,
            detail="Benchmark has not been run yet in this environment. Run scripts/run_benchmark.py.",
        )
    return json.loads(BENCHMARK_METRICS_PATH.read_text(encoding="utf-8"))
